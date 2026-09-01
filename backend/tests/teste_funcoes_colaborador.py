from pathlib import Path

from backend.app.banco import (
    buscar_colaborador_por_matricula,
    buscar_colaborador_por_qr,
    conectar,
)
from backend.app.cadastro_colaborador import (
    cadastrar_colaborador_com_qrcode,
)


def limpar_dados_teste(colaborador_id, caminho_qrcode=None):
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


def testar_funcoes_colaborador():
    colaborador_id = None
    caminho_qrcode = None

    try:
        resultado = cadastrar_colaborador_com_qrcode(
            nome="Colaborador Função Teste",
            setor="Automação",
            funcao="Técnico de Automação",
        )

        colaborador = resultado["colaborador"]
        cartao = resultado["cartao"]
        caminho_qrcode = Path(resultado["caminho_qrcode"])
        colaborador_id = colaborador["id"]

        assert colaborador["matricula"].startswith("COL-")
        assert colaborador["ativo"] is True
        assert cartao["status"] == "VALIDO"

        encontrado_matricula = buscar_colaborador_por_matricula(
            colaborador["matricula"]
        )

        assert encontrado_matricula is not None
        assert encontrado_matricula["id"] == colaborador_id
        assert encontrado_matricula["nome"] == "Colaborador Função Teste"

        encontrado_qr = buscar_colaborador_por_qr(cartao["codigo_qr"])

        assert encontrado_qr is not None
        assert encontrado_qr["id"] == colaborador_id
        assert encontrado_qr["cartao_id"] == cartao["id"]
        assert encontrado_qr["status_cartao"] == "VALIDO"

        print("\nTESTE APROVADO")
        print("Matrícula automática funcionando.")
        print("Cadastro, cartão e consultas funcionando.")

    except Exception as erro:
        print("\nTESTE REPROVADO")
        print(f"Erro: {erro}")
        raise

    finally:
        if colaborador_id is not None:
            limpar_dados_teste(colaborador_id, caminho_qrcode)
            print("Dados e imagem de teste removidos.")


if __name__ == "__main__":
    testar_funcoes_colaborador()
