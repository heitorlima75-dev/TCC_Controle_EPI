import os
from datetime import date
from pathlib import Path

import psycopg2
from dotenv import load_dotenv
from sqlalchemy import func, or_, select, update


PASTA_PROJETO = Path(__file__).resolve().parents[2]
load_dotenv(PASTA_PROJETO / ".env")


# ============================================================
# CONEXÃO DE COMPATIBILIDADE
# ============================================================

def conectar():
    """Mantém a conexão psycopg2 usada pelos testes e pela limpeza."""

    modo = os.getenv("DB_MODE", "local").strip().lower()

    if modo == "local":
        url = os.getenv("DATABASE_URL_LOCAL")
    elif modo == "neon":
        url = os.getenv("DATABASE_URL_NEON")
    else:
        raise ValueError(
            "DB_MODE inválido. Utilize 'local' ou 'neon'."
        )

    if not url or not url.strip():
        raise ValueError(
            f"A conexão do banco '{modo}' não foi configurada no .env."
        )

    return psycopg2.connect(
        url.strip(),
        connect_timeout=10,
    )


# ============================================================
# FUNÇÕES AUXILIARES
# ============================================================

def _dados_colaborador(colaborador):
    """Mantém o formato de retorno esperado pelo sistema."""

    if colaborador is None:
        return None

    return {
        "id": colaborador.id,
        "nome": colaborador.nome,
        "matricula": colaborador.matricula,
        "setor": colaborador.setor,
        "funcao": colaborador.funcao,
        "ativo": colaborador.ativo,
        "criado_em": colaborador.criado_em,
    }


def _dados_cartao(cartao):
    """Converte o cartão em dicionário."""

    if cartao is None:
        return None

    return {
        "id": cartao.id,
        "colaborador_id": cartao.colaborador_id,
        "codigo_qr": cartao.codigo_qr,
        "status": cartao.status,
        "criado_em": cartao.criado_em,
        "invalidado_em": cartao.invalidado_em,
        "motivo_invalidacao": cartao.motivo_invalidacao,
    }


def _validar_confianca(valor, nome):
    """Aceita confiança entre zero e um, ou None."""

    if valor is None:
        return None

    mensagem = f"A confiança {nome} deve estar entre 0 e 1."

    try:
        valor = float(valor)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(mensagem) from None

    if not 0 <= valor <= 1:
        raise ValueError(mensagem)

    return valor


# ============================================================
# CADASTRAR COLABORADOR
# ============================================================

def cadastrar_colaborador(nome, setor, funcao):
    """Cadastra pela ORM; o PostgreSQL gera a matrícula."""

    if nome is None or not str(nome).strip():
        raise ValueError("O nome não pode estar vazio.")

    if setor is None or not str(setor).strip():
        raise ValueError("O setor não pode estar vazio.")

    if funcao is None or not str(funcao).strip():
        raise ValueError("A função não pode estar vazia.")

    nome = str(nome).strip()
    setor = str(setor).strip()
    funcao = str(funcao).strip()

    if len(nome) > 120:
        raise ValueError(
            "O nome deve ter no máximo 120 caracteres."
        )

    if len(setor) > 80:
        raise ValueError(
            "O setor deve ter no máximo 80 caracteres."
        )

    if len(funcao) > 80:
        raise ValueError(
            "A função deve ter no máximo 80 caracteres."
        )

    from backend.app.modelos import Colaborador
    from backend.app.orm import SessaoLocal

    with SessaoLocal.begin() as sessao:
        colaborador = Colaborador(
            nome=nome,
            setor=setor,
            funcao=funcao,
        )

        sessao.add(colaborador)
        sessao.flush()

        return _dados_colaborador(colaborador)


# ============================================================
# BUSCAR COLABORADOR POR ID
# ============================================================

def buscar_colaborador_por_id(colaborador_id):
    """Retorna os dados do colaborador ou None."""

    if colaborador_id is None:
        return None

    from backend.app.modelos import Colaborador
    from backend.app.orm import SessaoLocal

    with SessaoLocal() as sessao:
        colaborador = sessao.get(
            Colaborador,
            colaborador_id,
        )

        return _dados_colaborador(colaborador)


# ============================================================
# BUSCAR COLABORADOR POR MATRÍCULA
# ============================================================

def buscar_colaborador_por_matricula(matricula):
    """Busca pela matrícula, sem alterar seu conteúdo."""

    if matricula is None:
        return None

    from backend.app.modelos import Colaborador
    from backend.app.orm import SessaoLocal

    with SessaoLocal() as sessao:
        consulta = select(Colaborador).where(
            Colaborador.matricula == matricula
        )

        colaborador = sessao.execute(
            consulta
        ).scalar_one_or_none()

        return _dados_colaborador(colaborador)


# ============================================================
# LISTAR COLABORADORES
# ============================================================

def listar_colaboradores():
    """Lista ativos e inativos, ordenados pelo nome."""

    from backend.app.modelos import Colaborador
    from backend.app.orm import SessaoLocal

    with SessaoLocal() as sessao:
        consulta = select(Colaborador).order_by(
            Colaborador.nome
        )

        colaboradores = sessao.execute(
            consulta
        ).scalars().all()

        return [
            _dados_colaborador(colaborador)
            for colaborador in colaboradores
        ]


# ============================================================
# LISTAR COLABORADORES COM CARTÃO
# ============================================================

def listar_colaboradores_com_cartao(
    pesquisa="",
    status="",
):
    """Lista colaboradores com pesquisa e filtro de status."""

    pesquisa = str(
        pesquisa or ""
    ).strip()

    status = str(
        status or ""
    ).strip().upper()

    if len(pesquisa) > 120:
        raise ValueError(
            "A pesquisa deve ter no máximo 120 caracteres."
        )

    if status not in (
        "",
        "ATIVO",
        "INATIVO",
    ):
        raise ValueError(
            "O status informado é inválido."
        )

    from backend.app.modelos import CartaoAcesso, Colaborador
    from backend.app.orm import SessaoLocal

    with SessaoLocal() as sessao:
        ultimo_cartao_id = (
            select(CartaoAcesso.id)
            .where(
                CartaoAcesso.colaborador_id == Colaborador.id
            )
            .order_by(CartaoAcesso.id.desc())
            .limit(1)
            .correlate(Colaborador)
            .scalar_subquery()
        )

        consulta = (
            select(
                Colaborador.id,
                Colaborador.nome,
                Colaborador.matricula,
                Colaborador.setor,
                Colaborador.funcao,
                Colaborador.ativo,
                Colaborador.criado_em,
                CartaoAcesso.id.label("cartao_id"),
                CartaoAcesso.codigo_qr,
                CartaoAcesso.status.label("status_cartao"),
                CartaoAcesso.criado_em.label(
                    "cartao_criado_em"
                ),
                CartaoAcesso.invalidado_em,
                CartaoAcesso.motivo_invalidacao,
            )
            .select_from(Colaborador)
            .outerjoin(
                CartaoAcesso,
                CartaoAcesso.id == ultimo_cartao_id,
            )
        )

        if pesquisa:
            termo = f"%{pesquisa}%"

            consulta = consulta.where(
                or_(
                    Colaborador.nome.ilike(termo),
                    Colaborador.matricula.ilike(termo),
                )
            )

        if status == "ATIVO":
            consulta = consulta.where(
                Colaborador.ativo.is_(True)
            )

        elif status == "INATIVO":
            consulta = consulta.where(
                Colaborador.ativo.is_(False)
            )

        consulta = consulta.order_by(
            Colaborador.nome
        )

        resultados = sessao.execute(
            consulta
        ).mappings().all()

        return [
            dict(linha)
            for linha in resultados
        ]


# ============================================================
# ALTERAR STATUS DO COLABORADOR
# ============================================================

def definir_status_colaborador(colaborador_id, ativo):
    """Ativa ou desativa sem apagar o colaborador ou seus cartões."""

    if not isinstance(ativo, bool):
        raise ValueError(
            "O status do colaborador deve ser True ou False."
        )

    from backend.app.modelos import Colaborador
    from backend.app.orm import SessaoLocal

    with SessaoLocal.begin() as sessao:
        comando = (
            update(Colaborador)
            .where(Colaborador.id == colaborador_id)
            .values(ativo=ativo)
            .returning(Colaborador)
        )

        colaborador = sessao.execute(
            comando
        ).scalar_one_or_none()

        if colaborador is None:
            raise ValueError(
                "Colaborador não encontrado."
            )

        return _dados_colaborador(colaborador)


# ============================================================
# EMITIR CARTÃO
# ============================================================

def emitir_cartao(colaborador_id, codigo_qr):
    """Emite cartão para colaborador ativo e sem cartão válido."""

    if codigo_qr is None or not str(codigo_qr).strip():
        raise ValueError(
            "O código QR não pode estar vazio."
        )

    codigo_qr = str(codigo_qr).strip()

    if len(codigo_qr) > 100:
        raise ValueError(
            "O código QR deve ter no máximo 100 caracteres."
        )

    from backend.app.modelos import CartaoAcesso, Colaborador
    from backend.app.orm import SessaoLocal

    with SessaoLocal.begin() as sessao:
        # Serializa emissões simultâneas para o mesmo colaborador.
        consulta = (
            select(Colaborador)
            .where(Colaborador.id == colaborador_id)
            .with_for_update()
        )

        colaborador = sessao.execute(
            consulta
        ).scalar_one_or_none()

        if colaborador is None:
            raise ValueError(
                "Colaborador não encontrado."
            )

        if not colaborador.ativo:
            raise ValueError(
                "Não é possível emitir cartão "
                "para um colaborador inativo."
            )

        consulta_cartao = select(CartaoAcesso.id).where(
            CartaoAcesso.colaborador_id == colaborador_id,
            CartaoAcesso.status == "VALIDO",
        )

        cartao_existente = sessao.execute(
            consulta_cartao
        ).scalar_one_or_none()

        if cartao_existente is not None:
            raise ValueError(
                "O colaborador já possui um cartão válido."
            )

        cartao = CartaoAcesso(
            colaborador_id=colaborador.id,
            codigo_qr=codigo_qr,
        )

        sessao.add(cartao)
        sessao.flush()

        return _dados_cartao(cartao)


# ============================================================
# BUSCAR CARTÃO PELO QR
# ============================================================

def buscar_cartao_por_qr(codigo_qr):
    """Inclui cartões cancelados; esta consulta não autoriza acesso."""

    if codigo_qr is None:
        return None

    codigo_qr = str(codigo_qr).strip()

    if not codigo_qr:
        return None

    from backend.app.modelos import CartaoAcesso, Colaborador
    from backend.app.orm import SessaoLocal

    with SessaoLocal() as sessao:
        consulta = (
            select(
                CartaoAcesso.id.label("cartao_id"),
                CartaoAcesso.codigo_qr,
                CartaoAcesso.status.label("status_cartao"),
                CartaoAcesso.criado_em.label(
                    "cartao_criado_em"
                ),
                CartaoAcesso.invalidado_em,
                CartaoAcesso.motivo_invalidacao,
                Colaborador.id.label("colaborador_id"),
                Colaborador.nome,
                Colaborador.matricula,
                Colaborador.setor,
                Colaborador.funcao,
                Colaborador.ativo.label("colaborador_ativo"),
            )
            .select_from(CartaoAcesso)
            .join(
                Colaborador,
                Colaborador.id == CartaoAcesso.colaborador_id,
            )
            .where(CartaoAcesso.codigo_qr == codigo_qr)
        )

        cartao = sessao.execute(
            consulta
        ).mappings().one_or_none()

        return dict(cartao) if cartao is not None else None


# ============================================================
# BUSCAR CARTÃO VÁLIDO DO COLABORADOR
# ============================================================

def buscar_cartao_valido_por_colaborador(colaborador_id):
    """Busca o cartão válido; não verifica se o colaborador está ativo."""

    if colaborador_id is None:
        return None

    from backend.app.modelos import CartaoAcesso
    from backend.app.orm import SessaoLocal

    with SessaoLocal() as sessao:
        consulta = select(CartaoAcesso).where(
            CartaoAcesso.colaborador_id == colaborador_id,
            CartaoAcesso.status == "VALIDO",
        )

        cartao = sessao.execute(
            consulta
        ).scalar_one_or_none()

        return _dados_cartao(cartao)


# ============================================================
# BUSCAR COLABORADOR POR QR VÁLIDO
# ============================================================

def buscar_colaborador_por_qr(codigo_qr):
    """Identifica somente colaboradores ativos com cartão válido."""

    cartao = buscar_cartao_por_qr(codigo_qr)

    if cartao is None:
        return None

    if cartao["status_cartao"] != "VALIDO":
        return None

    if not cartao["colaborador_ativo"]:
        return None

    return {
        "id": cartao["colaborador_id"],
        "nome": cartao["nome"],
        "matricula": cartao["matricula"],
        "setor": cartao["setor"],
        "funcao": cartao["funcao"],
        "ativo": cartao["colaborador_ativo"],
        "codigo_qr": cartao["codigo_qr"],
        "cartao_id": cartao["cartao_id"],
        "status_cartao": cartao["status_cartao"],
    }


# ============================================================
# INVALIDAR CARTÃO
# ============================================================

def invalidar_cartao(cartao_id, motivo):
    """Cancela um cartão válido e preserva seu histórico."""

    if motivo is None or not str(motivo).strip():
        raise ValueError(
            "Informe o motivo da invalidação."
        )

    motivo = str(motivo).strip()

    if len(motivo) > 255:
        raise ValueError(
            "O motivo deve ter no máximo 255 caracteres."
        )

    from backend.app.modelos import CartaoAcesso
    from backend.app.orm import SessaoLocal

    with SessaoLocal.begin() as sessao:
        comando = (
            update(CartaoAcesso)
            .where(
                CartaoAcesso.id == cartao_id,
                CartaoAcesso.status == "VALIDO",
            )
            .values(
                status="CANCELADO",
                invalidado_em=func.current_timestamp(),
                motivo_invalidacao=motivo,
            )
            .returning(CartaoAcesso)
        )

        cartao = sessao.execute(
            comando
        ).scalar_one_or_none()

        if cartao is None:
            raise ValueError(
                "Cartão válido não encontrado."
            )

        return _dados_cartao(cartao)

        # ============================================================
# SUBSTITUIR CARTÃO
# ============================================================

def substituir_cartao(
    colaborador_id,
    novo_codigo_qr,
    motivo,
):
    """
    Cancela o cartão atual e cria outro na mesma transação.

    Se a criação do novo cartão falhar, o cancelamento
    do cartão anterior também será desfeito.
    """

    if colaborador_id is None:
        raise ValueError(
            "O colaborador deve ser informado."
        )

    if novo_codigo_qr is None:
        raise ValueError(
            "O novo código QR deve ser informado."
        )

    novo_codigo_qr = str(
        novo_codigo_qr
    ).strip()

    if not novo_codigo_qr:
        raise ValueError(
            "O novo código QR não pode estar vazio."
        )

    if len(novo_codigo_qr) > 100:
        raise ValueError(
            "O novo código QR deve ter "
            "no máximo 100 caracteres."
        )

    if motivo is None:
        raise ValueError(
            "Informe o motivo da substituição."
        )

    motivo = str(motivo).strip()

    if not motivo:
        raise ValueError(
            "Informe o motivo da substituição."
        )

    if len(motivo) > 255:
        raise ValueError(
            "O motivo deve ter no máximo 255 caracteres."
        )

    from backend.app.modelos import (
        CartaoAcesso,
        Colaborador,
    )
    from backend.app.orm import SessaoLocal

    with SessaoLocal.begin() as sessao:
        consulta_colaborador = (
            select(Colaborador)
            .where(
                Colaborador.id == colaborador_id
            )
            .with_for_update()
        )

        colaborador = sessao.execute(
            consulta_colaborador
        ).scalar_one_or_none()

        if colaborador is None:
            raise ValueError(
                "Colaborador não encontrado."
            )

        if not colaborador.ativo:
            raise ValueError(
                "Não é possível substituir o cartão "
                "de um colaborador inativo."
            )

        consulta_cartao = (
            select(CartaoAcesso)
            .where(
                CartaoAcesso.colaborador_id
                == colaborador_id,
                CartaoAcesso.status == "VALIDO",
            )
            .with_for_update()
        )

        cartao_anterior = sessao.execute(
            consulta_cartao
        ).scalar_one_or_none()

        if cartao_anterior is None:
            raise ValueError(
                "O colaborador não possui "
                "um cartão válido para substituir."
            )

        if (
            cartao_anterior.codigo_qr
            == novo_codigo_qr
        ):
            raise ValueError(
                "O novo código QR deve ser diferente "
                "do código atual."
            )

        cartao_anterior.status = "CANCELADO"
        cartao_anterior.invalidado_em = (
            func.current_timestamp()
        )
        cartao_anterior.motivo_invalidacao = motivo

        # Atualiza primeiro para liberar o índice que permite
        # somente um cartão válido por colaborador.
        sessao.flush()
        sessao.refresh(cartao_anterior)

        cartao_novo = CartaoAcesso(
            colaborador_id=colaborador.id,
            codigo_qr=novo_codigo_qr,
            status="VALIDO",
        )

        sessao.add(cartao_novo)
        sessao.flush()
        sessao.refresh(cartao_novo)

        return {
            "cartao_anterior": _dados_cartao(
                cartao_anterior
            ),
            "cartao_novo": _dados_cartao(
                cartao_novo
            ),
        }


# ============================================================
# REGISTRAR ACESSO
# ============================================================

def registrar_acesso(
    codigo_qr_lido,
    qr_valido,
    resultado,
    motivo=None,
    colaborador_id=None,
    cartao_id=None,
    capacete_detectado=None,
    oculos_detectado=None,
    confianca_capacete=None,
    confianca_oculos=None,
):
    """
    Salva a tentativa de acesso.

    A decisão de liberar ou negar é feita pelo fluxo do sistema.
    """

    if codigo_qr_lido is None or not str(codigo_qr_lido).strip():
        raise ValueError(
            "O código QR lido não pode estar vazio."
        )

    codigo_qr_lido = str(codigo_qr_lido).strip()

    if len(codigo_qr_lido) > 100:
        raise ValueError(
            "O código QR lido deve ter no máximo 100 caracteres."
        )

    if not isinstance(qr_valido, bool):
        raise ValueError(
            "qr_valido deve ser True ou False."
        )

    if resultado is None:
        raise ValueError(
            "O resultado deve ser informado."
        )

    resultado = str(resultado).strip().upper()

    if resultado not in ("LIBERADO", "NEGADO"):
        raise ValueError(
            "O resultado deve ser 'LIBERADO' ou 'NEGADO'."
        )

    for nome, valor in (
        ("capacete_detectado", capacete_detectado),
        ("oculos_detectado", oculos_detectado),
    ):
        if valor is not None and not isinstance(valor, bool):
            raise ValueError(
                f"{nome} deve ser True, False ou None."
            )

    confianca_capacete = _validar_confianca(
        confianca_capacete,
        "do capacete",
    )

    confianca_oculos = _validar_confianca(
        confianca_oculos,
        "dos óculos",
    )

    if motivo is not None:
        motivo = str(motivo).strip() or None

        if motivo is not None and len(motivo) > 255:
            raise ValueError(
                "O motivo deve ter no máximo 255 caracteres."
            )

    from backend.app.modelos import RegistroAcesso
    from backend.app.orm import SessaoLocal

    with SessaoLocal.begin() as sessao:
        registro = RegistroAcesso(
            colaborador_id=colaborador_id,
            cartao_id=cartao_id,
            codigo_qr_lido=codigo_qr_lido,
            qr_valido=qr_valido,
            capacete_detectado=capacete_detectado,
            oculos_detectado=oculos_detectado,
            confianca_capacete=confianca_capacete,
            confianca_oculos=confianca_oculos,
            resultado=resultado,
            motivo=motivo,
        )

        sessao.add(registro)
        sessao.flush()

        # Recupera os valores efetivos gravados no banco.
        # As confianças Numeric retornam como Decimal.
        sessao.refresh(registro)

        return {
            "id": registro.id,
            "colaborador_id": registro.colaborador_id,
            "cartao_id": registro.cartao_id,
            "codigo_qr_lido": registro.codigo_qr_lido,
            "qr_valido": registro.qr_valido,
            "capacete_detectado": registro.capacete_detectado,
            "oculos_detectado": registro.oculos_detectado,
            "confianca_capacete": registro.confianca_capacete,
            "confianca_oculos": registro.confianca_oculos,
            "resultado": registro.resultado,
            "motivo": registro.motivo,
            "data_hora": registro.data_hora,
        }
    # ============================================================
# RESUMO DO DASHBOARD
# ============================================================

def obter_resumo_dashboard():
    """
    Obtém os totais do dashboard usando uma única consulta.
    """

    from backend.app.modelos import (
        Colaborador,
        RegistroAcesso,
    )
    from backend.app.orm import SessaoLocal

    with SessaoLocal() as sessao:
        total_colaboradores = (
            select(
                func.count(Colaborador.id)
            )
            .scalar_subquery()
        )

        consulta = select(
            total_colaboradores.label(
                "total_colaboradores"
            ),
            func.count(
                RegistroAcesso.id
            ).filter(
                RegistroAcesso.resultado
                == "LIBERADO"
            ).label(
                "acessos_liberados"
            ),
            func.count(
                RegistroAcesso.id
            ).filter(
                RegistroAcesso.resultado
                == "NEGADO"
            ).label(
                "acessos_negados"
            ),
        )

        resultado = sessao.execute(
            consulta
        ).mappings().one()

        return {
            "total_colaboradores": (
                resultado["total_colaboradores"]
                or 0
            ),
            "acessos_liberados": (
                resultado["acessos_liberados"]
                or 0
            ),
            "acessos_negados": (
                resultado["acessos_negados"]
                or 0
            ),
        }


# ============================================================
# LISTAR REGISTROS DE ACESSO
# ============================================================

def listar_registros_acesso(limite=None):
    """Lista os acessos mais recentes usando SQLAlchemy."""

    if limite is not None:
        if isinstance(limite, bool) or not isinstance(limite, int):
            raise ValueError(
                "O limite deve ser um número inteiro."
            )

        if limite <= 0:
            raise ValueError(
                "O limite deve ser maior que zero."
            )

    from sqlalchemy import select

    from backend.app.modelos import (
        Colaborador,
        RegistroAcesso,
    )
    from backend.app.orm import SessaoLocal

    with SessaoLocal() as sessao:
        consulta = (
            select(
                RegistroAcesso.id,
                RegistroAcesso.colaborador_id,
                Colaborador.nome.label(
                    "nome_colaborador"
                ),
                Colaborador.matricula.label(
                    "matricula_colaborador"
                ),
                RegistroAcesso.cartao_id,
                RegistroAcesso.codigo_qr_lido,
                RegistroAcesso.qr_valido,
                RegistroAcesso.capacete_detectado,
                RegistroAcesso.oculos_detectado,
                RegistroAcesso.confianca_capacete,
                RegistroAcesso.confianca_oculos,
                RegistroAcesso.resultado,
                RegistroAcesso.motivo,
                RegistroAcesso.data_hora,
            )
            .select_from(RegistroAcesso)
            .outerjoin(
                Colaborador,
                Colaborador.id
                == RegistroAcesso.colaborador_id,
            )
            .order_by(
                RegistroAcesso.data_hora.desc(),
                RegistroAcesso.id.desc(),
            )
        )

        if limite is not None:
            consulta = consulta.limit(limite)

        resultados = sessao.execute(
            consulta
        ).mappings().all()

        return [
            dict(registro)
            for registro in resultados
        ]


# ============================================================
# LISTAR REGISTROS DE ACESSO COM FILTROS E PAGINAÇÃO
# ============================================================

def listar_registros_acesso_paginado(
    pesquisa="",
    resultado="",
    data_inicial="",
    data_final="",
    pagina=1,
    por_pagina=10,
):
    """Lista acessos com pesquisa, filtros e paginação."""

    pesquisa = str(
        pesquisa or ""
    ).strip()

    resultado = str(
        resultado or ""
    ).strip().upper()

    data_inicial = str(
        data_inicial or ""
    ).strip()

    data_final = str(
        data_final or ""
    ).strip()

    if len(pesquisa) > 120:
        raise ValueError(
            "A pesquisa deve ter no máximo 120 caracteres."
        )

    if resultado not in (
        "",
        "LIBERADO",
        "NEGADO",
    ):
        raise ValueError(
            "O resultado informado é inválido."
        )

    if isinstance(pagina, bool):
        raise ValueError(
            "A página informada é inválida."
        )

    if isinstance(por_pagina, bool):
        raise ValueError(
            "A quantidade por página é inválida."
        )

    try:
        pagina = int(pagina)
        por_pagina = int(por_pagina)

    except (TypeError, ValueError, OverflowError):
        raise ValueError(
            "Os dados de paginação são inválidos."
        ) from None

    if pagina <= 0:
        pagina = 1

    if not 1 <= por_pagina <= 100:
        raise ValueError(
            "A quantidade por página deve estar entre 1 e 100."
        )

    data_inicial_convertida = None
    data_final_convertida = None

    if data_inicial:
        try:
            data_inicial_convertida = date.fromisoformat(
                data_inicial
            )

        except ValueError:
            raise ValueError(
                "A data inicial informada é inválida."
            ) from None

    if data_final:
        try:
            data_final_convertida = date.fromisoformat(
                data_final
            )

        except ValueError:
            raise ValueError(
                "A data final informada é inválida."
            ) from None

    if (
        data_inicial_convertida is not None
        and data_final_convertida is not None
        and data_inicial_convertida
        > data_final_convertida
    ):
        raise ValueError(
            "A data inicial não pode ser posterior "
            "à data final."
        )

    from backend.app.modelos import (
        Colaborador,
        RegistroAcesso,
    )
    from backend.app.orm import SessaoLocal

    condicoes = []

    if pesquisa:
        termo = f"%{pesquisa}%"

        condicoes.append(
            or_(
                Colaborador.nome.ilike(termo),
                Colaborador.matricula.ilike(termo),
            )
        )

    if resultado:
        condicoes.append(
            RegistroAcesso.resultado == resultado
        )

    if data_inicial_convertida is not None:
        condicoes.append(
            func.date(RegistroAcesso.data_hora)
            >= data_inicial_convertida
        )

    if data_final_convertida is not None:
        condicoes.append(
            func.date(RegistroAcesso.data_hora)
            <= data_final_convertida
        )

    with SessaoLocal() as sessao:
        consulta_total = (
            select(
                func.count(RegistroAcesso.id)
            )
            .select_from(RegistroAcesso)
            .outerjoin(
                Colaborador,
                Colaborador.id
                == RegistroAcesso.colaborador_id,
            )
        )

        consulta = (
            select(
                RegistroAcesso.id,
                RegistroAcesso.colaborador_id,
                Colaborador.nome.label(
                    "nome_colaborador"
                ),
                Colaborador.matricula.label(
                    "matricula_colaborador"
                ),
                RegistroAcesso.cartao_id,
                RegistroAcesso.codigo_qr_lido,
                RegistroAcesso.qr_valido,
                RegistroAcesso.capacete_detectado,
                RegistroAcesso.oculos_detectado,
                RegistroAcesso.confianca_capacete,
                RegistroAcesso.confianca_oculos,
                RegistroAcesso.resultado,
                RegistroAcesso.motivo,
                RegistroAcesso.data_hora,
            )
            .select_from(RegistroAcesso)
            .outerjoin(
                Colaborador,
                Colaborador.id
                == RegistroAcesso.colaborador_id,
            )
        )

        if condicoes:
            consulta_total = consulta_total.where(
                *condicoes
            )

            consulta = consulta.where(
                *condicoes
            )

        total = sessao.scalar(
            consulta_total
        ) or 0

        total_paginas = max(
            1,
            (total + por_pagina - 1)
            // por_pagina,
        )

        pagina = min(
            pagina,
            total_paginas,
        )

        consulta = (
            consulta
            .order_by(
                RegistroAcesso.data_hora.desc(),
                RegistroAcesso.id.desc(),
            )
            .offset(
                (pagina - 1) * por_pagina
            )
            .limit(por_pagina)
        )

        resultados = sessao.execute(
            consulta
        ).mappings().all()

        return {
            "registros": [
                dict(registro)
                for registro in resultados
            ],
            "total": total,
            "pagina": pagina,
            "por_pagina": por_pagina,
            "total_paginas": total_paginas,
            "paginas": list(
                range(
                    max(1, pagina - 2),
                    min(
                        total_paginas,
                        pagina + 2,
                    ) + 1,
                )
            ),
        }
