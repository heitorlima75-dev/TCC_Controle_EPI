from pprint import pprint

from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import inspect, text

from backend.app import modelos
from backend.app.orm import Base, engine


TABELAS_ESPERADAS = {
    modelos.Colaborador.__tablename__,
    modelos.CartaoAcesso.__tablename__,
    modelos.RegistroAcesso.__tablename__,
}


def incluir_nome(nome, tipo, nomes_pais):
    """Limita a comparação às três tabelas do projeto."""

    if tipo == "table":
        return nome in TABELAS_ESPERADAS

    return True


def testar_compatibilidade_orm():
    """Compara a estrutura sem criar migrações ou alterar o banco."""

    try:
        with engine.connect() as conexao:
            # Impede alterações durante esta transação.
            conexao.execute(
                text("SET TRANSACTION READ ONLY")
            )

            esquema = conexao.execute(
                text("SELECT current_schema()")
            ).scalar_one()

            if esquema != "public":
                raise RuntimeError(
                    "O esquema padrão não é public. "
                    "Revise antes de continuar."
                )

            contexto = MigrationContext.configure(
                connection=conexao,
                opts={
                    "compare_type": True,
                    "compare_server_default": False,
                    "include_schemas": False,
                    "include_name": incluir_nome,
                },
            )

            diferencas = compare_metadata(
                contexto,
                Base.metadata,
            )

            # Consulta a configuração da sequência.
            # Não chama nextval nem gera outra matrícula.
            sequencia = conexao.execute(
                text(
                    "SELECT start_value, increment_by, min_value, "
                    "max_value, cycle, cache_size "
                    "FROM pg_sequences "
                    "WHERE schemaname = 'public' "
                    "AND sequencename = 'seq_matricula_colaborador'"
                )
            ).mappings().one_or_none()

            print("\nSEQUÊNCIA DE MATRÍCULAS")

            pprint(
                dict(sequencia)
                if sequencia is not None
                else "Não encontrada"
            )

            inspetor = inspect(conexao)

            existentes = set(
                inspetor.get_table_names(schema="public")
            )

            print("\nPADRÕES E REGRAS PARA REVISÃO")

            for tabela in sorted(TABELAS_ESPERADAS & existentes):
                print(f"\nTabela: {tabela}")

                # O esquema padrão já foi confirmado como public.
                # Não informar schema aqui evita o truncamento
                # da expressão DEFAULT da matrícula pelo inspetor.
                colunas = inspetor.get_columns(tabela)

                for coluna in colunas:
                    if coluna["name"] in {
                        "id",
                        "matricula",
                        "ativo",
                        "status",
                        "criado_em",
                        "data_hora",
                    }:
                        print(
                            f"  DEFAULT {coluna['name']}: "
                            f"{coluna.get('default')}"
                        )

                regras = inspetor.get_check_constraints(
                    tabela,
                    schema="public",
                )

                for regra in regras:
                    print(
                        f"  CHECK {regra['name']}: "
                        f"{regra['sqltext']}"
                    )

            if diferencas:
                print("\nDIFERENÇAS ENCONTRADAS PELO ALEMBIC")
                pprint(diferencas)

                raise RuntimeError(
                    "Existem diferenças para revisar. "
                    "Nada foi aplicado."
                )

            if sequencia is None:
                raise RuntimeError(
                    "A sequência de matrículas não foi encontrada."
                )

            print("\nVERIFICAÇÃO INICIAL APROVADA")
            print(
                "O comparador não apontou diferenças "
                "nos itens avaliados."
            )
            print(
                "Os DEFAULTs e CHECKs acima "
                "ainda precisam de revisão manual."
            )
            print(
                "Nenhuma tabela, dado ou sequência foi alterado."
            )

    except Exception:
        print(
            "\nVERIFICAÇÃO INTERROMPIDA: "
            "revise o resultado antes de continuar."
        )
        raise

    finally:
        engine.dispose()
        print("Conexões do teste encerradas.")


if __name__ == "__main__":
    testar_compatibilidade_orm()