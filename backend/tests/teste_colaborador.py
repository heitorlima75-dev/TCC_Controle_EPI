from backend.app.banco import (
    buscar_colaborador_por_id,
    buscar_colaborador_por_matricula,
    cadastrar_colaborador,
    conectar,
    definir_status_colaborador,
)


def testar_crud_colaborador():
    """
    Testa as funções principais de colaboradores.

    Testa:
    - cadastro;
    - matrícula automática;
    - consulta por ID;
    - consulta por matrícula;
    - desativação;
    - limpeza do colaborador temporário.
    """

    colaborador_id = None

    try:
        # ====================================================
        # CREATE
        # ====================================================

        colaborador = cadastrar_colaborador(
            nome="Colaborador Teste",
            setor="Manutenção",
            funcao="Técnico",
        )

        colaborador_id = colaborador["id"]

        assert colaborador is not None
        assert colaborador["nome"] == "Colaborador Teste"
        assert colaborador["setor"] == "Manutenção"
        assert colaborador["funcao"] == "Técnico"
        assert colaborador["ativo"] is True

        # ====================================================
        # TESTA MATRÍCULA AUTOMÁTICA
        # ====================================================

        matricula = colaborador["matricula"]

        assert matricula is not None
        assert matricula.startswith("COL-")

        numero_matricula = matricula.replace("COL-", "")

        assert len(numero_matricula) == 6
        assert numero_matricula.isdigit()

        print(
            f"Matrícula automática gerada: {matricula}"
        )

        # ====================================================
        # READ - BUSCA POR ID
        # ====================================================

        colaborador_por_id = buscar_colaborador_por_id(
            colaborador_id
        )

        assert colaborador_por_id is not None
        assert (
            colaborador_por_id["id"]
            == colaborador_id
        )
        assert (
            colaborador_por_id["nome"]
            == "Colaborador Teste"
        )

        # ====================================================
        # READ - BUSCA POR MATRÍCULA
        # ====================================================

        colaborador_por_matricula = (
            buscar_colaborador_por_matricula(
                matricula
            )
        )

        assert colaborador_por_matricula is not None

        assert (
            colaborador_por_matricula["id"]
            == colaborador_id
        )

        assert (
            colaborador_por_matricula["matricula"]
            == matricula
        )

        # ====================================================
        # UPDATE - DESATIVA COLABORADOR
        # ====================================================

        colaborador_desativado = (
            definir_status_colaborador(
                colaborador_id=colaborador_id,
                ativo=False,
            )
        )

        assert (
            colaborador_desativado["ativo"]
            is False
        )

        # Confirma novamente no banco.
        colaborador_consulta = (
            buscar_colaborador_por_id(
                colaborador_id
            )
        )

        assert (
            colaborador_consulta["ativo"]
            is False
        )

        print("\nTESTE APROVADO")
        print("Cadastro de colaborador funcionando.")
        print("Matrícula automática funcionando.")
        print("Consulta por ID funcionando.")
        print("Consulta por matrícula funcionando.")
        print("Desativação do colaborador funcionando.")

    except Exception as erro:
        print("\nTESTE REPROVADO")
        print(f"Erro: {erro}")
        raise

    finally:
        # ====================================================
        # LIMPEZA
        # ====================================================

        if colaborador_id is not None:

            conexao = None

            try:
                conexao = conectar()

                with conexao.cursor() as cursor:
                    cursor.execute(
                        """
                        DELETE FROM colaboradores
                        WHERE id = %s;
                        """,
                        (colaborador_id,),
                    )

                conexao.commit()

                print(
                    "Colaborador temporário removido."
                )

            except Exception as erro_limpeza:

                if conexao is not None:
                    conexao.rollback()

                print(
                    "Aviso: não foi possível remover "
                    "o colaborador temporário."
                )

                print(
                    f"Erro da limpeza: {erro_limpeza}"
                )

            finally:

                if conexao is not None:
                    conexao.close()

                    print(
                        "Conexão de limpeza encerrada."
                    )


if __name__ == "__main__":
    testar_crud_colaborador()