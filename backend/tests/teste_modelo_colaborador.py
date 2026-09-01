from datetime import datetime

from sqlalchemy import func, select, text

from backend.app.modelos import Colaborador
from backend.app.orm import SessaoLocal, engine


def testar_modelo_colaborador():
    """Consulta os cadastros pela ORM sem alterar dados."""

    try:
        with SessaoLocal() as sessao:
            # Impede alterações durante esta transação.
            sessao.execute(
                text("SET TRANSACTION READ ONLY")
            )

            # Conta os colaboradores usando o modelo.
            total = sessao.execute(
                select(func.count()).select_from(Colaborador)
            ).scalar_one()

            # Consulta o primeiro colaborador cadastrado.
            colaborador = sessao.scalars(
                select(Colaborador)
                .order_by(Colaborador.id)
                .limit(1)
            ).first()

            if colaborador is not None:
                assert isinstance(colaborador, Colaborador)

                assert isinstance(colaborador.id, int)
                assert isinstance(colaborador.nome, str)
                assert isinstance(colaborador.matricula, str)
                assert isinstance(colaborador.setor, str)
                assert isinstance(colaborador.funcao, str)
                assert isinstance(colaborador.ativo, bool)

                assert isinstance(
                    colaborador.criado_em,
                    datetime,
                )

                assert (
                    colaborador.criado_em.utcoffset()
                    is not None
                )

            print("\nTESTE APROVADO")
            print("Consulta pelo modelo Colaborador funcionando.")
            print(f"Colaboradores cadastrados: {total}")

            if colaborador is not None:
                print(
                    "Matrícula consultada: "
                    f"{colaborador.matricula}"
                )

                print(
                    "Colaborador ativo: "
                    f"{colaborador.ativo}"
                )

            else:
                print(
                    "Nenhum cadastro disponível "
                    "para conferir os atributos."
                )

            print("Nenhuma tabela ou dado foi alterado.")

    except Exception:
        print("\nTESTE REPROVADO")
        raise

    finally:
        engine.dispose()
        print("Conexões do teste encerradas.")


if __name__ == "__main__":
    testar_modelo_colaborador()