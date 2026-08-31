from pathlib import Path

from backend.app.banco import (
    buscar_cartao_por_qr,
    buscar_colaborador_por_qr,
    conectar,
    emitir_cartao,
    invalidar_cartao,
)
from backend.app.cadastro_colaborador import (
    cadastrar_colaborador_com_qrcode,
)
from backend.app.gerador_qrcode import (
    gerar_codigo_qr,
    gerar_imagem_qrcode,
)


def testar_cartao_acesso():
    """
    Testa o ciclo completo de um cartão:

    1. cria colaborador;
    2. cria cartão válido;
    3. valida o QR;
    4. invalida o cartão;
    5. confirma que o QR antigo não autoriza mais;
    6. emite novo cartão;
    7. confirma que o novo QR funciona.
    """

    colaborador_id = None

    caminho_qr_antigo = None
    caminho_qr_novo = None

    try:

        # ====================================================
        # CADASTRA COLABORADOR + PRIMEIRO CARTÃO
        # ====================================================

        resultado = cadastrar_colaborador_com_qrcode(
            nome="Teste Cartão de Acesso",
            setor="Manutenção",
            funcao="Técnico",
        )

        colaborador = resultado["colaborador"]
        cartao_antigo = resultado["cartao"]

        caminho_qr_antigo = Path(
            resultado["caminho_qrcode"]
        )

        colaborador_id = colaborador["id"]

        matricula = colaborador["matricula"]

        codigo_qr_antigo = cartao_antigo["codigo_qr"]

        assert cartao_antigo["status"] == "VALIDO"

        # ====================================================
        # TESTA QR ANTIGO ANTES DO CANCELAMENTO
        # ====================================================

        colaborador_identificado = (
            buscar_colaborador_por_qr(
                codigo_qr_antigo
            )
        )

        assert colaborador_identificado is not None

        assert (
            colaborador_identificado["id"]
            == colaborador_id
        )

        # ====================================================
        # INVALIDA CARTÃO
        # ====================================================

        cartao_cancelado = invalidar_cartao(
            cartao_id=cartao_antigo["id"],
            motivo="Cartão perdido.",
        )

        assert (
            cartao_cancelado["status"]
            == "CANCELADO"
        )

        assert (
            cartao_cancelado["invalidado_em"]
            is not None
        )

        assert (
            cartao_cancelado["motivo_invalidacao"]
            == "Cartão perdido."
        )

        # ====================================================
        # CONFIRMA CARTÃO CANCELADO NO BANCO
        # ====================================================

        cartao_consulta = buscar_cartao_por_qr(
            codigo_qr_antigo
        )

        assert cartao_consulta is not None

        assert (
            cartao_consulta["status_cartao"]
            == "CANCELADO"
        )

        # ====================================================
        # QR ANTIGO NÃO PODE MAIS IDENTIFICAR
        # ====================================================

        colaborador_qr_antigo = (
            buscar_colaborador_por_qr(
                codigo_qr_antigo
            )
        )

        assert colaborador_qr_antigo is None

        # ====================================================
        # GERA NOVO QR
        # ====================================================

        codigo_qr_novo = gerar_codigo_qr()

        assert codigo_qr_novo != codigo_qr_antigo

        # ====================================================
        # EMITE NOVO CARTÃO
        # ====================================================

        cartao_novo = emitir_cartao(
            colaborador_id=colaborador_id,
            codigo_qr=codigo_qr_novo,
        )

        assert cartao_novo["status"] == "VALIDO"

        assert (
            cartao_novo["colaborador_id"]
            == colaborador_id
        )

        assert (
            cartao_novo["id"]
            != cartao_antigo["id"]
        )

        # ====================================================
        # GERA IMAGEM DO NOVO QR
        # ====================================================

        caminho_qr_novo = gerar_imagem_qrcode(
            codigo_qr=codigo_qr_novo,
            matricula=matricula,
        )

        assert caminho_qr_novo.exists()

        # ====================================================
        # NOVO QR DEVE FUNCIONAR
        # ====================================================

        colaborador_qr_novo = (
            buscar_colaborador_por_qr(
                codigo_qr_novo
            )
        )

        assert colaborador_qr_novo is not None

        assert (
            colaborador_qr_novo["id"]
            == colaborador_id
        )

        assert (
            colaborador_qr_novo["status_cartao"]
            == "VALIDO"
        )

        # ====================================================
        # RESULTADO
        # ====================================================

        print("\nTESTE APROVADO")

        print(
            f"Colaborador: {colaborador['nome']}"
        )

        print(
            f"Matrícula: {matricula}"
        )

        print(
            "Cartão inicial criado como VALIDO."
        )

        print(
            "Cartão antigo invalidado corretamente."
        )

        print(
            "QR antigo não autoriza mais acesso."
        )

        print(
            "Novo cartão emitido corretamente."
        )

        print(
            "Novo QR autoriza o colaborador."
        )

    except Exception as erro:

        print("\nTESTE REPROVADO")
        print(f"Erro: {erro}")

        raise

    finally:

        # ====================================================
        # LIMPEZA
        # ====================================================

        conexao = None

        try:

            if colaborador_id is not None:

                conexao = conectar()

                with conexao.cursor() as cursor:

                    cursor.execute(
                        """
                        DELETE FROM registros_acesso
                        WHERE colaborador_id = %s;
                        """,
                        (colaborador_id,),
                    )

                    cursor.execute(
                        """
                        DELETE FROM cartoes_acesso
                        WHERE colaborador_id = %s;
                        """,
                        (colaborador_id,),
                    )

                    cursor.execute(
                        """
                        DELETE FROM colaboradores
                        WHERE id = %s;
                        """,
                        (colaborador_id,),
                    )

                conexao.commit()

            # Imagem antiga
            if (
                caminho_qr_antigo is not None
                and caminho_qr_antigo.exists()
            ):
                caminho_qr_antigo.unlink()

            # Imagem nova
            if (
                caminho_qr_novo is not None
                and caminho_qr_novo.exists()
            ):
                caminho_qr_novo.unlink()

            print(
                "Dados e imagens temporários removidos."
            )

        except Exception as erro_limpeza:

            if conexao is not None:
                conexao.rollback()

            print(
                "Aviso: erro durante a limpeza."
            )

            print(
                f"Erro da limpeza: {erro_limpeza}"
            )

        finally:

            if conexao is not None:
                conexao.close()

            print(
                "Conexão de limpeza encerrada."
            )


if __name__ == "__main__":
    testar_cartao_acesso()