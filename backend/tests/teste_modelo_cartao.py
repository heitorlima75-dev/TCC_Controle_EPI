from datetime import datetime

from sqlalchemy import func, select, text
from sqlalchemy.orm import selectinload

from backend.app.modelos import CartaoAcesso, Colaborador
from backend.app.orm import SessaoLocal, engine


def testar_modelo_cartao():
    """Consulta cartões e colaboradores sem alterar dados."""

    try:
        with SessaoLocal() as sessao:
            # Impede alterações durante esta transação.
            sessao.execute(
                text("SET TRANSACTION READ ONLY")
            )

            total = sessao.execute(
                select(func.count()).select_from(CartaoAcesso)
            ).scalar_one()

            # Consulta o primeiro cartão e carrega seu colaborador.
            cartao = sessao.scalars(
                select(CartaoAcesso)
                .options(
                    selectinload(CartaoAcesso.colaborador)
                )
                .order_by(CartaoAcesso.id)
                .limit(1)
            ).first()

            if cartao is not None:
                assert isinstance(cartao, CartaoAcesso)
                assert isinstance(cartao.id, int)
                assert isinstance(cartao.colaborador_id, int)

                assert isinstance(cartao.codigo_qr, str)
                assert cartao.codigo_qr

                assert cartao.status in (
                    "VALIDO",
                    "CANCELADO",
                )

                assert isinstance(
                    cartao.criado_em,
                    datetime,
                )
                assert cartao.criado_em.utcoffset() is not None

                if cartao.status == "VALIDO":
                    assert cartao.invalidado_em is None

                else:
                    assert isinstance(
                        cartao.invalidado_em,
                        datetime,
                    )
                    assert (
                        cartao.invalidado_em.utcoffset()
                        is not None
                    )

                # Confere o relacionamento nas duas direções.
                assert isinstance(
                    cartao.colaborador,
                    Colaborador,
                )

                assert (
                    cartao.colaborador.id
                    == cartao.colaborador_id
                )

                assert cartao in cartao.colaborador.cartoes

            print("\nTESTE APROVADO")
            print("Consulta pelo modelo CartaoAcesso funcionando.")
            print(f"Cartões cadastrados: {total}")

            if cartao is not None:
                print(
                    f"ID do cartão consultado: {cartao.id}"
                )
                print(
                    f"Status do cartão: {cartao.status}"
                )
                print(
                    "Matrícula vinculada: "
                    f"{cartao.colaborador.matricula}"
                )
                print(
                    "Relacionamento entre cartão "
                    "e colaborador funcionando."
                )

            else:
                print(
                    "Nenhum cartão disponível "
                    "para conferir o relacionamento."
                )

            print("Nenhuma tabela ou dado foi alterado.")

    except Exception:
        print("\nTESTE REPROVADO")
        raise

    finally:
        engine.dispose()
        print("Conexões do teste encerradas.")


if __name__ == "__main__":
    testar_modelo_cartao()