from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, select, text
from sqlalchemy.orm import selectinload

from backend.app.modelos import (
    CartaoAcesso,
    Colaborador,
    RegistroAcesso,
)
from backend.app.orm import SessaoLocal, engine


def testar_modelo_registro_acesso():
    """Consulta o histórico sem criar acessos fictícios."""

    try:
        with SessaoLocal() as sessao:
            sessao.execute(
                text("SET TRANSACTION READ ONLY")
            )

            total = sessao.execute(
                select(func.count()).select_from(RegistroAcesso)
            ).scalar_one()

            registro = sessao.scalars(
                select(RegistroAcesso)
                .options(
                    selectinload(RegistroAcesso.colaborador),
                    selectinload(RegistroAcesso.cartao),
                )
                .order_by(RegistroAcesso.id.desc())
                .limit(1)
            ).first()

            if registro is not None:
                assert isinstance(registro, RegistroAcesso)
                assert isinstance(registro.id, int)
                assert isinstance(registro.codigo_qr_lido, str)
                assert isinstance(registro.qr_valido, bool)

                assert registro.resultado in (
                    "LIBERADO",
                    "NEGADO",
                )

                assert isinstance(registro.data_hora, datetime)
                assert registro.data_hora.utcoffset() is not None

                for campo in (
                    "capacete_detectado",
                    "oculos_detectado",
                ):
                    valor = getattr(registro, campo)

                    assert (
                        valor is None
                        or isinstance(valor, bool)
                    )

                for campo in (
                    "confianca_capacete",
                    "confianca_oculos",
                ):
                    valor = getattr(registro, campo)

                    if valor is not None:
                        assert isinstance(valor, Decimal)
                        assert (
                            Decimal("0")
                            <= valor
                            <= Decimal("1")
                        )

                if registro.colaborador_id is None:
                    assert registro.colaborador is None

                else:
                    assert isinstance(
                        registro.colaborador,
                        Colaborador,
                    )
                    assert (
                        registro.colaborador.id
                        == registro.colaborador_id
                    )

                if registro.cartao_id is None:
                    assert registro.cartao is None

                else:
                    assert isinstance(
                        registro.cartao,
                        CartaoAcesso,
                    )
                    assert (
                        registro.cartao.id
                        == registro.cartao_id
                    )

            print("\nTESTE APROVADO")
            print("Consulta pelo modelo RegistroAcesso funcionando.")
            print(f"Registros de acesso: {total}")

            if registro is not None:
                print(
                    f"ID do registro consultado: {registro.id}"
                )
                print(
                    f"Resultado: {registro.resultado}"
                )
                print(
                    "Campos e vínculos do registro "
                    "consultado conferidos."
                )

            else:
                print("A tabela está vazia. A consulta funcionou.")
                print(
                    "Os relacionamentos não foram "
                    "testados com dados reais."
                )

            print("Nenhuma tabela ou dado foi alterado.")

    except Exception:
        print("\nTESTE REPROVADO")
        raise

    finally:
        engine.dispose()
        print("Conexões do teste encerradas.")


if __name__ == "__main__":
    testar_modelo_registro_acesso()