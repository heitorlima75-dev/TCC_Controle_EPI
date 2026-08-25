import sys
from pathlib import Path

import cv2
import numpy as np
import qrcode


PASTA_PROJETO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PASTA_PROJETO))

from app.banco import cadastrar_colaborador, conectar
from app.leitor_qrcode import identificar_colaborador_no_frame


MATRICULA_TESTE = "LEITOR-QR-TESTE-001"
CODIGO_VALIDO = "QR-LEITOR-VALIDO-001"
CODIGO_INVALIDO = "QR-LEITOR-INVALIDO-001"

CAMINHO_VALIDO = PASTA_PROJETO / "qrcodes" / "teste_leitor_valido.png"
CAMINHO_INVALIDO = PASTA_PROJETO / "qrcodes" / "teste_leitor_invalido.png"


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

    for caminho in (CAMINHO_VALIDO, CAMINHO_INVALIDO):
        if caminho.exists():
            caminho.unlink()


def testar_leitor_qrcode():
    limpar_dados_teste()

    try:
        CAMINHO_VALIDO.parent.mkdir(parents=True, exist_ok=True)

        qrcode.make(CODIGO_VALIDO).save(CAMINHO_VALIDO)
        qrcode.make(CODIGO_INVALIDO).save(CAMINHO_INVALIDO)

        cadastrar_colaborador(
            nome="Teste Leitor QR",
            matricula=MATRICULA_TESTE,
            setor="Automação",
            funcao="Técnico",
            codigo_qr=CODIGO_VALIDO,
        )

        # Teste com QR Code cadastrado
        frame_valido = cv2.imread(str(CAMINHO_VALIDO))
        resultado_valido = identificar_colaborador_no_frame(frame_valido)

        assert resultado_valido["status"] == "IDENTIFICADO"
        assert resultado_valido["codigo_qr"] == CODIGO_VALIDO
        assert resultado_valido["colaborador"] is not None
        assert (
            resultado_valido["colaborador"]["matricula"]
            == MATRICULA_TESTE
        )

        # Teste com QR Code não cadastrado
        frame_invalido = cv2.imread(str(CAMINHO_INVALIDO))
        resultado_invalido = identificar_colaborador_no_frame(
            frame_invalido
        )

        assert resultado_invalido["status"] == "NAO_CADASTRADO"
        assert resultado_invalido["codigo_qr"] == CODIGO_INVALIDO
        assert resultado_invalido["colaborador"] is None

        # Teste com imagem sem QR Code
        frame_sem_qr = np.full(
            (400, 400, 3),
            255,
            dtype=np.uint8,
        )

        resultado_sem_qr = identificar_colaborador_no_frame(frame_sem_qr)

        assert resultado_sem_qr["status"] == "AGUARDANDO_QR"
        assert resultado_sem_qr["codigo_qr"] is None
        assert resultado_sem_qr["colaborador"] is None

        print("\nTESTE APROVADO")
        print("QR Code cadastrado: colaborador identificado.")
        print("QR Code desconhecido: colaborador não localizado.")
        print("Imagem sem QR Code: sistema aguardando.")

    except Exception as erro:
        print("\nTESTE REPROVADO")
        print(f"Erro: {erro}")
        raise

    finally:
        limpar_dados_teste()
        print("Dados e imagens temporárias removidos.")


if __name__ == "__main__":
    testar_leitor_qrcode()