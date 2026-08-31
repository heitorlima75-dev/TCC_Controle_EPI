from pathlib import Path

import cv2

from backend.app.banco import (
    buscar_cartao_por_qr,
    buscar_colaborador_por_matricula,
    buscar_colaborador_por_qr,
    conectar,
)
from backend.app.cadastro_colaborador import (
    cadastrar_colaborador_com_qrcode,
)


def limpar_dados_teste(colaborador_id, caminho_qrcode=None):
    """
    Remove todos os dados criados durante o teste.

    Ordem:
    1. registros de acesso;
    2. cartões;
    3. colaborador;
    4. imagem do QR Code.
    """

    conexao = conectar()

    try:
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

    except Exception:
        conexao.rollback()
        raise

    finally:
        conexao.close()

    if (
        caminho_qrcode is not None
        and caminho_qrcode.exists()
    ):
        caminho_qrcode.unlink()


def testar_cadastro_com_qrcode():
    """
    Testa o fluxo completo de cadastro:

    colaborador
        ↓
    matrícula automática
        ↓
    código QR
        ↓
    cartão válido
        ↓
    imagem PNG
        ↓
    consulta pelo QR
    """

    colaborador_id = None
    caminho_qrcode = None

    try:

        # ====================================================
        # CADASTRA COLABORADOR + CARTÃO + QR
        # ====================================================

        resultado = cadastrar_colaborador_com_qrcode(
            nome="Colaborador Cadastro QR",
            setor="Automação",
            funcao="Técnico de Automação",
        )

        colaborador = resultado["colaborador"]
        cartao = resultado["cartao"]

        caminho_qrcode = Path(
            resultado["caminho_qrcode"]
        )

        colaborador_id = colaborador["id"]

        # ====================================================
        # TESTA DADOS DO COLABORADOR
        # ====================================================

        assert (
            colaborador["nome"]
            == "Colaborador Cadastro QR"
        )

        assert colaborador["setor"] == "Automação"

        assert (
            colaborador["funcao"]
            == "Técnico de Automação"
        )

        assert colaborador["ativo"] is True

        # ====================================================
        # TESTA MATRÍCULA AUTOMÁTICA
        # ====================================================

        matricula = colaborador["matricula"]

        assert matricula.startswith("COL-")

        numero_matricula = matricula.replace(
            "COL-",
            "",
        )

        assert len(numero_matricula) == 6
        assert numero_matricula.isdigit()

        # ====================================================
        # TESTA CARTÃO
        # ====================================================

        assert (
            cartao["colaborador_id"]
            == colaborador_id
        )

        assert cartao["codigo_qr"].startswith(
            "EPI-"
        )

        assert cartao["status"] == "VALIDO"

        codigo_qr = cartao["codigo_qr"]

        # ====================================================
        # TESTA ARQUIVO DO QR
        # ====================================================

        assert caminho_qrcode.exists()
        assert caminho_qrcode.is_file()

        # O nome da imagem deve usar a matrícula automática.
        assert (
            caminho_qrcode.name
            == f"qr_{matricula}.png"
        )

        # ====================================================
        # BUSCA COLABORADOR PELA MATRÍCULA
        # ====================================================

        encontrado_matricula = (
            buscar_colaborador_por_matricula(
                matricula
            )
        )

        assert encontrado_matricula is not None

        assert (
            encontrado_matricula["id"]
            == colaborador_id
        )

        # ====================================================
        # BUSCA CARTÃO PELO QR
        # ====================================================

        cartao_encontrado = buscar_cartao_por_qr(
            codigo_qr
        )

        assert cartao_encontrado is not None

        assert (
            cartao_encontrado["cartao_id"]
            == cartao["id"]
        )

        assert (
            cartao_encontrado["status_cartao"]
            == "VALIDO"
        )

        assert (
            cartao_encontrado["colaborador_id"]
            == colaborador_id
        )

        # ====================================================
        # BUSCA COLABORADOR PELO QR VÁLIDO
        # ====================================================

        encontrado_qr = buscar_colaborador_por_qr(
            codigo_qr
        )

        assert encontrado_qr is not None

        assert (
            encontrado_qr["id"]
            == colaborador_id
        )

        assert (
            encontrado_qr["matricula"]
            == matricula
        )

        assert (
            encontrado_qr["status_cartao"]
            == "VALIDO"
        )

        # ====================================================
        # TESTA LEITURA DA IMAGEM DO QR CODE
        # ====================================================

        imagem = cv2.imread(
            str(caminho_qrcode)
        )

        assert imagem is not None

        detector = cv2.QRCodeDetector()

        conteudo_lido, pontos, _ = (
            detector.detectAndDecode(imagem)
        )

        assert pontos is not None

        assert conteudo_lido == codigo_qr

        # ====================================================
        # RESULTADO
        # ====================================================

        print("\nTESTE APROVADO")

        print(
            "Colaborador cadastrado no PostgreSQL."
        )

        print(
            f"Matrícula automática: {matricula}"
        )

        print(
            "Cartão de acesso criado."
        )

        print(
            "Status do cartão: VALIDO"
        )

        print(
            "Código QR exclusivo salvo "
            "em cartoes_acesso."
        )

        print(
            "Imagem do QR Code criada "
            "e validada."
        )

        print(
            "Consulta pela matrícula funcionando."
        )

        print(
            "Consulta pelo cartão funcionando."
        )

        print(
            "Consulta do colaborador pelo "
            "QR funcionando."
        )

    except Exception as erro:

        print("\nTESTE REPROVADO")
        print(f"Erro: {erro}")

        raise

    finally:

        if colaborador_id is not None:

            try:
                limpar_dados_teste(
                    colaborador_id,
                    caminho_qrcode,
                )

                print(
                    "Dados e imagem de teste removidos."
                )

            except Exception as erro_limpeza:

                print(
                    "Aviso: ocorreu um erro "
                    "durante a limpeza."
                )

                print(
                    f"Erro da limpeza: {erro_limpeza}"
                )


if __name__ == "__main__":
    testar_cadastro_com_qrcode()