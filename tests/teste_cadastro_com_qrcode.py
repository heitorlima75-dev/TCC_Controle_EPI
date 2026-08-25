import sys
from pathlib import Path

import cv2


PASTA_PROJETO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PASTA_PROJETO))

from app.banco import (
    buscar_colaborador_por_matricula,
    buscar_colaborador_por_qr,
    conectar,
)
from app.cadastro_colaborador import cadastrar_colaborador_com_qrcode


MATRICULA_TESTE = "CADASTRO-QR-TESTE-001"
CAMINHO_QR_TESTE = (
    PASTA_PROJETO
    / "qrcodes"
    / f"qr_{MATRICULA_TESTE}.png"
)


def limpar_dados_teste():
    conexao = conectar()

    try:
        with conexao.cursor() as cursor:
            cursor.execute(
                """
                DELETE FROM registros_acesso
                WHERE colaborador_id IN (
                    SELECT id
                    FROM colaboradores
                    WHERE matricula = %s
                );
                """,
                (MATRICULA_TESTE,),
            )

            cursor.execute(
                """
                DELETE FROM colaboradores
                WHERE matricula = %s;
                """,
                (MATRICULA_TESTE,),
            )

        conexao.commit()

    finally:
        conexao.close()

    if CAMINHO_QR_TESTE.exists():
        CAMINHO_QR_TESTE.unlink()


def testar_cadastro_com_qrcode():
    limpar_dados_teste()

    try:
        resultado = cadastrar_colaborador_com_qrcode(
            nome="Colaborador Cadastro QR",
            matricula=MATRICULA_TESTE,
            setor="Automação",
            funcao="Técnico de Automação",
        )

        colaborador = resultado["colaborador"]
        caminho_qrcode = Path(resultado["caminho_qrcode"])

        assert colaborador["nome"] == "Colaborador Cadastro QR"
        assert colaborador["matricula"] == MATRICULA_TESTE
        assert colaborador["codigo_qr"].startswith("EPI-")
        assert caminho_qrcode.exists()

        encontrado_matricula = buscar_colaborador_por_matricula(
            MATRICULA_TESTE
        )

        assert encontrado_matricula is not None
        assert encontrado_matricula["id"] == colaborador["id"]

        encontrado_qr = buscar_colaborador_por_qr(
            colaborador["codigo_qr"]
        )

        assert encontrado_qr is not None
        assert encontrado_qr["matricula"] == MATRICULA_TESTE

        imagem = cv2.imread(str(caminho_qrcode))
        detector = cv2.QRCodeDetector()

        conteudo_lido, pontos, _ = detector.detectAndDecode(imagem)

        assert pontos is not None
        assert conteudo_lido == colaborador["codigo_qr"]

        print("\nTESTE APROVADO")
        print("Colaborador cadastrado no PostgreSQL.")
        print("Código exclusivo salvo no banco.")
        print("Imagem do QR Code criada e validada.")
        print("Consulta pelo QR Code funcionando.")

    except Exception as erro:
        print("\nTESTE REPROVADO")
        print(f"Erro: {erro}")
        raise

    finally:
        limpar_dados_teste()
        print("Dados e imagem de teste removidos.")


if __name__ == "__main__":
    testar_cadastro_com_qrcode()