from sqlalchemy import inspect, text

from backend.app.orm import engine


TABELAS_ESPERADAS = {
    "colaboradores",
    "cartoes_acesso",
    "registros_acesso",
}


def testar_conexao_orm():
    """Testa conexão e tabelas sem alterar os dados."""

    try:
        with engine.connect() as conexao:
            # Impede alterações durante esta transação.
            conexao.execute(
                text("SET TRANSACTION READ ONLY")
            )

            nome_banco = conexao.execute(
                text("SELECT current_database()")
            ).scalar_one()

            tabelas = set(
                inspect(conexao).get_table_names(
                    schema="public"
                )
            )

            tabelas_faltando = TABELAS_ESPERADAS - tabelas

            if tabelas_faltando:
                raise RuntimeError(
                    "Tabelas não encontradas: "
                    + ", ".join(sorted(tabelas_faltando))
                )

            total_colaboradores = conexao.execute(
                text(
                    "SELECT COUNT(*) "
                    "FROM public.colaboradores"
                )
            ).scalar_one()

            print("\nTESTE APROVADO")
            print(f"Banco conectado: {nome_banco}")
            print("As três tabelas foram encontradas.")
            print(
                "Colaboradores cadastrados: "
                f"{total_colaboradores}"
            )
            print("Nenhuma tabela ou dado foi alterado.")

    except Exception:
        print("\nTESTE REPROVADO")
        raise

    finally:
        engine.dispose()
        print("Conexões do teste encerradas.")


if __name__ == "__main__":
    testar_conexao_orm()