from pathlib import Path

import cv2

from backend.app.banco import conectar, registrar_acesso
from backend.app.cadastro_colaborador import (
    cadastrar_colaborador_com_qrcode,
)
from backend.app.leitor_qrcode import identificar_colaborador_no_frame


def testar_fluxo_completo():
    """Valida cadastro, cartão, QR, identificação e registro de acesso."""

    colaborador_id = None
    caminho_qrcode = None

    try:
        cadastro = cadastrar_colaborador_com_qrcode(
            nome="Teste Fluxo Completo",
            setor="Automação",
            funcao="Técnico",
        )

        colaborador = cadastro["colaborador"]
        cartao = cadastro["cartao"]
        caminho_qrcode = Path(cadastro["caminho_qrcode"])
        colaborador_id = colaborador["id"]

        imagem = cv2.imread(str(caminho_qrcode))
        identificacao = identificar_colaborador_no_frame(imagem)

        assert identificacao["status"] == "IDENTIFICADO"
        assert identificacao["colaborador"]["id"] == colaborador_id
        assert identificacao["colaborador"]["cartao_id"] == cartao["id"]

        acesso = registrar_acesso(
            colaborador_id=colaborador_id,
            cartao_id=cartao["id"],
            codigo_qr_lido=cartao["codigo_qr"],
            qr_valido=True,
            capacete_detectado=True,
            oculos_detectado=True,
            confianca_capacete=0.95,
            confianca_oculos=0.95,
            resultado="LIBERADO",
            motivo="Fluxo integrado validado.",
        )

        assert acesso["resultado"] == "LIBERADO"
        assert acesso["colaborador_id"] == colaborador_id
        assert acesso["cartao_id"] == cartao["id"]

        print("\nTESTE APROVADO")
        print("Cadastro, cartão, QR, leitura e acesso funcionando.")

    except Exception as erro:
        print("\nTESTE REPROVADO")
        print(f"Erro: {erro}")
        raise

    finally:
        if colaborador_id is not None:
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

        if caminho_qrcode is not None and caminho_qrcode.exists():
            caminho_qrcode.unlink()

        print("Dados e imagem temporários removidos.")


if __name__ == "__main__":
    testar_fluxo_completo()
