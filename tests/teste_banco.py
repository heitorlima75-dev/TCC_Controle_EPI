import sys
from pathlib import Path


# Permite importar arquivos da pasta app
PASTA_PROJETO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PASTA_PROJETO))

from app.banco import conectar


def testar_conexao():
    conexao = None

    try:
        conexao = conectar()

        with conexao.cursor() as cursor:
            cursor.execute(
                """
                SELECT current_database(), current_user, version();
                """
            )

            banco, usuario, versao = cursor.fetchone()

        print("\nConexão realizada com sucesso!")
        print(f"Banco conectado: {banco}")
        print(f"Usuário: {usuario}")
        print(f"Versão: {versao}")

    except Exception as erro:
        print("\nFalha ao conectar com o banco.")
        print(f"Erro: {erro}")

    finally:
        if conexao is not None:
            conexao.close()
            print("Conexão encerrada.")


if __name__ == "__main__":
    testar_conexao()