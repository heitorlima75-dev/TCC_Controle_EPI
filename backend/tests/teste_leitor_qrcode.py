from pathlib import Path

import cv2
import numpy as np
import qrcode

from backend.app.banco import conectar
from backend.app.cadastro_colaborador import (
    cadastrar_colaborador_com_qrcode,
)
from backend.app.leitor_qrcode import identificar_colaborador_no_frame


PASTA_PROJETO = Path(__file__).resolve().parents[2]
PASTA_QRCODES = PASTA_PROJETO / "storage" / "qrcodes"

CODIGO_INVALIDO = "QR-LEITOR-INVALIDO-001"
CAMINHO_INVALIDO = PASTA_QRCODES / "teste_leitor_invalido.png"


def limpar_dados_teste(colaborador_id, caminho_valido=None):
    conexao = conectar()

    try:
        with conexao.cursor() as cursor:
            cursor.execute(
                "DELETE FROM registros_acesso WHERE colaborador_id = %s;",
                (colaborador_id,),
            )
            cursor.execute(
                "DELETE FROM cartoes_acesso WHERE colaborador_id = %s;",
                (colaborador_id,),
            )
            cursor.execute(
                "DELETE FROM colaboradores WHERE id = %s;",
                (colaborador_id,),
            )

        conexao.commit()

    except Exception:
        conexao.rollback()
        raise

    finally:
        conexao.close()

    for caminho in (caminho_valido, CAMINHO_INVALIDO):
        if caminho is not None and caminho.exists():
            caminho.unlink()


def testar_leitor_qrcode():
    colaborador_id = None
    caminho_valido = None

    try:
        PASTA_QRCODES.mkdir(parents=True, exist_ok=True)
        qrcode.make(CODIGO_INVALIDO).save(CAMINHO_INVALIDO)

        resultado_cadastro = cadastrar_colaborador_com_qrcode(
            nome="Teste Leitor QR",
            setor="Automação",
            funcao="Técnico",
        )

        colaborador = resultado_cadastro["colaborador"]
        cartao = resultado_cadastro["cartao"]
        caminho_valido = Path(resultado_cadastro["caminho_qrcode"])
        colaborador_id = colaborador["id"]

        frame_valido = cv2.imread(str(caminho_valido))
        resultado_valido = identificar_colaborador_no_frame(frame_valido)

        assert resultado_valido["status"] == "IDENTIFICADO"
        assert resultado_valido["codigo_qr"] == cartao["codigo_qr"]
        assert resultado_valido["colaborador"] is not None
        assert resultado_valido["colaborador"]["id"] == colaborador_id
        assert (
            resultado_valido["colaborador"]["matricula"]
            == colaborador["matricula"]
        )

        frame_invalido = cv2.imread(str(CAMINHO_INVALIDO))
        resultado_invalido = identificar_colaborador_no_frame(frame_invalido)

        assert resultado_invalido["status"] == "NAO_CADASTRADO"
        assert resultado_invalido["codigo_qr"] == CODIGO_INVALIDO
        assert resultado_invalido["colaborador"] is None

        frame_sem_qr = np.full((400, 400, 3), 255, dtype=np.uint8)
        resultado_sem_qr = identificar_colaborador_no_frame(frame_sem_qr)

        assert resultado_sem_qr["status"] == "AGUARDANDO_QR"
        assert resultado_sem_qr["codigo_qr"] is None
        assert resultado_sem_qr["colaborador"] is None

        print("\nTESTE APROVADO")
        print("QR Code válido: colaborador identificado.")
        print("QR Code desconhecido: colaborador não localizado.")
        print("Imagem sem QR Code: sistema aguardando.")

    except Exception as erro:
        print("\nTESTE REPROVADO")
        print(f"Erro: {erro}")
        raise

    finally:
        if colaborador_id is not None:
            limpar_dados_teste(colaborador_id, caminho_valido)
        elif CAMINHO_INVALIDO.exists():
            CAMINHO_INVALIDO.unlink()

        print("Dados e imagens temporárias removidos.")


if __name__ == "__main__":
    testar_leitor_qrcode()
