from backend.app.banco import conectar


TABELAS_ESPERADAS = {
    "colaboradores",
    "cartoes_acesso",
    "registros_acesso",
}


def testar_tabelas():
    """Verifica se todas as tabelas esperadas existem no PostgreSQL."""

    conexao = None

    try:
        conexao = conectar()

        with conexao.cursor() as cursor:
            cursor.execute(
                """
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'public';
                """
            )

            tabelas_encontradas = {
                linha[0] for linha in cursor.fetchall()
            }

        tabelas_faltando = TABELAS_ESPERADAS - tabelas_encontradas

        if tabelas_faltando:
            print("\nTESTE REPROVADO")
            print("As seguintes tabelas ainda não existem:")

            for tabela in sorted(tabelas_faltando):
                print(f"- {tabela}")

            raise SystemExit(1)

        print("\nTESTE APROVADO")
        print("Todas as tabelas esperadas foram encontradas.")

    except Exception as erro:
        print("\nTESTE REPROVADO")
        print(f"Erro: {erro}")
        raise

    finally:
        if conexao is not None:
            conexao.close()
            print("Conexão encerrada.")


if __name__ == "__main__":
    testar_tabelas()
