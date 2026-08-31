import secrets
from pathlib import Path

from backend.app.banco import (
    conectar,
    registrar_acesso,
)
from backend.app.cadastro_colaborador import (
    cadastrar_colaborador_com_qrcode,
)


def testar_registros_acesso():
    """
    Testa a função real de registro de acesso.

    Casos testados:
    1. acesso liberado com cartão válido;
    2. acesso negado por falta de EPI;
    3. acesso negado por QR desconhecido.

    Todos os dados temporários são removidos no final.
    """

    colaborador_id = None
    cartao_id = None
    caminho_qrcode = None

    registros_criados = []

    sufixo = secrets.token_hex(4)

    try:

        # ====================================================
        # CRIA COLABORADOR + CARTÃO + QR
        # ====================================================

        resultado_cadastro = (
            cadastrar_colaborador_com_qrcode(
                nome="Teste Registro de Acesso",
                setor="Produção",
                funcao="Operador",
            )
        )

        colaborador = resultado_cadastro[
            "colaborador"
        ]

        cartao = resultado_cadastro[
            "cartao"
        ]

        caminho_qrcode = Path(
            resultado_cadastro[
                "caminho_qrcode"
            ]
        )

        colaborador_id = colaborador["id"]
        cartao_id = cartao["id"]

        codigo_qr = cartao["codigo_qr"]

        # Confirma que a estrutura inicial está correta.
        assert colaborador["ativo"] is True
        assert cartao["status"] == "VALIDO"
        assert codigo_qr.startswith("EPI-")

        # ====================================================
        # TESTE 1 - ACESSO LIBERADO
        # ====================================================

        acesso_liberado = registrar_acesso(
            colaborador_id=colaborador_id,
            cartao_id=cartao_id,
            codigo_qr_lido=codigo_qr,
            qr_valido=True,
            capacete_detectado=True,
            oculos_detectado=True,
            confianca_capacete=0.95,
            confianca_oculos=0.91,
            resultado="LIBERADO",
            motivo="Todos os EPIs foram detectados.",
        )

        registros_criados.append(
            acesso_liberado["id"]
        )

        assert (
            acesso_liberado["resultado"]
            == "LIBERADO"
        )

        assert (
            acesso_liberado["qr_valido"]
            is True
        )

        assert (
            acesso_liberado["colaborador_id"]
            == colaborador_id
        )

        assert (
            acesso_liberado["cartao_id"]
            == cartao_id
        )

        assert (
            acesso_liberado["capacete_detectado"]
            is True
        )

        assert (
            acesso_liberado["oculos_detectado"]
            is True
        )

        # ====================================================
        # TESTE 2 - ACESSO NEGADO POR FALTA DE EPI
        # ====================================================

        acesso_negado_epi = registrar_acesso(
            colaborador_id=colaborador_id,
            cartao_id=cartao_id,
            codigo_qr_lido=codigo_qr,
            qr_valido=True,
            capacete_detectado=True,
            oculos_detectado=False,
            confianca_capacete=0.93,
            confianca_oculos=0.20,
            resultado="NEGADO",
            motivo="Óculos de proteção não detectados.",
        )

        registros_criados.append(
            acesso_negado_epi["id"]
        )

        assert (
            acesso_negado_epi["resultado"]
            == "NEGADO"
        )

        assert (
            acesso_negado_epi["qr_valido"]
            is True
        )

        assert (
            acesso_negado_epi["colaborador_id"]
            == colaborador_id
        )

        assert (
            acesso_negado_epi["cartao_id"]
            == cartao_id
        )

        assert (
            acesso_negado_epi["capacete_detectado"]
            is True
        )

        assert (
            acesso_negado_epi["oculos_detectado"]
            is False
        )

        # ====================================================
        # TESTE 3 - QR NÃO CADASTRADO
        # ====================================================

        codigo_qr_invalido = (
            f"QR-INVALIDO-{sufixo}"
        )

        acesso_qr_invalido = registrar_acesso(
            colaborador_id=None,
            cartao_id=None,
            codigo_qr_lido=codigo_qr_invalido,
            qr_valido=False,
            capacete_detectado=None,
            oculos_detectado=None,
            confianca_capacete=None,
            confianca_oculos=None,
            resultado="NEGADO",
            motivo="QR Code não cadastrado.",
        )

        registros_criados.append(
            acesso_qr_invalido["id"]
        )

        assert (
            acesso_qr_invalido["resultado"]
            == "NEGADO"
        )

        assert (
            acesso_qr_invalido["qr_valido"]
            is False
        )

        assert (
            acesso_qr_invalido["colaborador_id"]
            is None
        )

        assert (
            acesso_qr_invalido["cartao_id"]
            is None
        )

        assert (
            acesso_qr_invalido["capacete_detectado"]
            is None
        )

        assert (
            acesso_qr_invalido["oculos_detectado"]
            is None
        )

        # ====================================================
        # RESULTADO
        # ====================================================

        print("\nTESTE APROVADO")

        print(
            "Acesso liberado com cartão válido funcionando."
        )

        print(
            "Acesso negado por falta de EPI funcionando."
        )

        print(
            "QR não cadastrado funcionando."
        )

        print(
            "Relacionamento com cartao_id funcionando."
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

            conexao = conectar()

            with conexao.cursor() as cursor:

                # Primeiro remove os registros de acesso.
                if registros_criados:

                    cursor.execute(
                        """
                        DELETE FROM registros_acesso
                        WHERE id = ANY(%s);
                        """,
                        (registros_criados,),
                    )

                # Depois remove os cartões.
                if colaborador_id is not None:

                    cursor.execute(
                        """
                        DELETE FROM cartoes_acesso
                        WHERE colaborador_id = %s;
                        """,
                        (colaborador_id,),
                    )

                    # Por último remove o colaborador.
                    cursor.execute(
                        """
                        DELETE FROM colaboradores
                        WHERE id = %s;
                        """,
                        (colaborador_id,),
                    )

            conexao.commit()

            # Remove imagem do QR temporário.
            if (
                caminho_qrcode is not None
                and caminho_qrcode.exists()
            ):
                caminho_qrcode.unlink()

            print(
                "Dados e imagem temporários removidos."
            )

        except Exception as erro_limpeza:

            if conexao is not None:
                conexao.rollback()

            print(
                "Aviso: erro ao remover "
                "dados temporários."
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
    testar_registros_acesso()