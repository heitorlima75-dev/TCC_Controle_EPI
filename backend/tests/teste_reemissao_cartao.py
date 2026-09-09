from pathlib import Path

import cv2

from backend.app.banco import (
    buscar_cartao_por_qr,
    buscar_colaborador_por_qr,
    conectar,
)
from backend.app.cadastro_colaborador import (
    cadastrar_colaborador_com_qrcode,
    reemitir_cartao_com_qrcode,
)


def limpar_dados_teste(
    colaborador_id,
    caminho_qrcode=None,
):
    """Remove os dados e a imagem utilizados no teste."""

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


def testar_reemissao_cartao():
    """
    Verifica se:

    1. o cartão inicial é criado;
    2. o cartão inicial é cancelado;
    3. um novo cartão é emitido;
    4. o QR antigo deixa de identificar;
    5. o QR novo identifica o colaborador;
    6. a imagem passa a conter o novo código.
    """

    colaborador_id = None
    caminho_qrcode = None

    try:
        resultado_inicial = (
            cadastrar_colaborador_com_qrcode(
                nome="Teste Reemissão de Cartão",
                setor="Automação",
                funcao="Técnico",
            )
        )

        colaborador = resultado_inicial[
            "colaborador"
        ]

        cartao_inicial = resultado_inicial[
            "cartao"
        ]

        colaborador_id = colaborador["id"]

        caminho_qrcode = Path(
            resultado_inicial[
                "caminho_qrcode"
            ]
        )

        codigo_antigo = cartao_inicial[
            "codigo_qr"
        ]

        resultado_reemissao = (
            reemitir_cartao_com_qrcode(
                colaborador_id=colaborador_id,
                motivo="Teste de reemissão de cartão.",
            )
        )

        cartao_anterior = resultado_reemissao[
            "cartao_anterior"
        ]

        cartao_novo = resultado_reemissao[
            "cartao_novo"
        ]

        codigo_novo = cartao_novo[
            "codigo_qr"
        ]

        assert codigo_novo != codigo_antigo

        assert (
            cartao_anterior["id"]
            == cartao_inicial["id"]
        )

        assert (
            cartao_anterior["status"]
            == "CANCELADO"
        )

        assert (
            cartao_anterior["invalidado_em"]
            is not None
        )

        assert (
            cartao_anterior["motivo_invalidacao"]
            == "Teste de reemissão de cartão."
        )

        assert cartao_novo["status"] == "VALIDO"

        assert (
            cartao_novo["colaborador_id"]
            == colaborador_id
        )

        assert resultado_reemissao[
            "imagem_atualizada"
        ] is True

        assert resultado_reemissao[
            "aviso"
        ] is None

        # Confirma diretamente no banco que o cartão
        # anterior está cancelado.
        cartao_antigo_banco = buscar_cartao_por_qr(
            codigo_antigo
        )

        assert cartao_antigo_banco is not None

        assert (
            cartao_antigo_banco["status_cartao"]
            == "CANCELADO"
        )

        # O QR antigo não pode mais autorizar.
        assert (
            buscar_colaborador_por_qr(
                codigo_antigo
            )
            is None
        )

        # O novo QR deve autorizar.
        colaborador_novo_qr = (
            buscar_colaborador_por_qr(
                codigo_novo
            )
        )

        assert colaborador_novo_qr is not None

        assert (
            colaborador_novo_qr["id"]
            == colaborador_id
        )

        assert (
            colaborador_novo_qr["codigo_qr"]
            == codigo_novo
        )

        assert (
            colaborador_novo_qr["status_cartao"]
            == "VALIDO"
        )

        # Deve existir somente um cartão válido.
        conexao = conectar()

        try:
            with conexao.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT COUNT(*)
                    FROM cartoes_acesso
                    WHERE colaborador_id = %s
                    AND status = 'VALIDO';
                    """,
                    (colaborador_id,),
                )

                quantidade_validos = (
                    cursor.fetchone()[0]
                )

                cursor.execute(
                    """
                    SELECT COUNT(*)
                    FROM cartoes_acesso
                    WHERE colaborador_id = %s;
                    """,
                    (colaborador_id,),
                )

                quantidade_total = (
                    cursor.fetchone()[0]
                )

        finally:
            conexao.close()

        assert quantidade_validos == 1
        assert quantidade_total == 2

        # Confirma que a imagem foi substituída e agora
        # contém o novo código.
        caminho_novo = Path(
            resultado_reemissao[
                "caminho_qrcode"
            ]
        )

        assert caminho_novo.exists()
        assert caminho_novo == caminho_qrcode

        imagem = cv2.imread(
            str(caminho_novo)
        )

        if imagem is None:
            raise RuntimeError(
                "Não foi possível abrir a nova "
                "imagem do QR Code."
            )

        detector = cv2.QRCodeDetector()

        conteudo_lido, pontos, _ = (
            detector.detectAndDecode(
                imagem
            )
        )

        assert pontos is not None
        assert conteudo_lido == codigo_novo

        print("\nTESTE APROVADO")
        print(
            f"Colaborador: {colaborador['nome']}"
        )
        print(
            f"Matrícula: {colaborador['matricula']}"
        )
        print(
            "Cartão anterior cancelado corretamente."
        )
        print(
            "QR antigo não identifica mais o colaborador."
        )
        print(
            "Novo cartão emitido como VALIDO."
        )
        print(
            "Novo QR identifica o colaborador."
        )
        print(
            "Imagem local atualizada com o novo código."
        )
        print(
            "Existe somente um cartão válido."
        )

    except Exception as erro:
        print("\nTESTE REPROVADO")
        print(f"Erro: {erro}")
        raise

    finally:
        if colaborador_id is not None:
            limpar_dados_teste(
                colaborador_id=colaborador_id,
                caminho_qrcode=caminho_qrcode,
            )

            print(
                "Dados e imagem de teste removidos."
            )


if __name__ == "__main__":
    testar_reemissao_cartao()