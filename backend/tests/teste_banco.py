from backend.app.banco import conectar


def testar_conexao():
    """Testa a conexão com o PostgreSQL configurado no projeto."""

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

        print("\nTESTE APROVADO")
        print("Conexão realizada com sucesso!")
        print(f"Banco conectado: {banco}")
        print(f"Usuário: {usuario}")
        print(f"Versão: {versao}")

    except Exception as erro:
        print("\nTESTE REPROVADO")
        print(f"Erro: {erro}")
        raise

    finally:
        if conexao is not None:
            conexao.close()
            print("Conexão encerrada.")


if __name__ == "__main__":
    testar_conexao()