import sys
from pathlib import Path


PASTA_PROJETO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PASTA_PROJETO))

from app.banco import conectar


def testar_crud_colaborador():
    conexao = None

    try:
        conexao = conectar()

        with conexao.cursor() as cursor:
            # CREATE: cadastra um colaborador de teste
            cursor.execute(
                """
                INSERT INTO colaboradores (
                    nome,
                    matricula,
                    setor,
                    funcao,
                    codigo_qr
                )
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id;
                """,
                (
                    "Colaborador Teste",
                    "TESTE-001",
                    "Manutenção",
                    "Técnico",
                    "QR-TESTE-001",
                ),
            )

            colaborador_id = cursor.fetchone()[0]

            # READ: consulta o colaborador cadastrado
            cursor.execute(
                """
                SELECT nome, matricula, setor, funcao, codigo_qr, ativo
                FROM colaboradores
                WHERE id = %s;
                """,
                (colaborador_id,),
            )

            colaborador = cursor.fetchone()

            assert colaborador is not None
            assert colaborador[0] == "Colaborador Teste"
            assert colaborador[1] == "TESTE-001"
            assert colaborador[5] is True

            # UPDATE: desativa o colaborador
            cursor.execute(
                """
                UPDATE colaboradores
                SET ativo = FALSE
                WHERE id = %s
                RETURNING ativo;
                """,
                (colaborador_id,),
            )

            ativo = cursor.fetchone()[0]
            assert ativo is False

            # DELETE: remove o registro de teste
            cursor.execute(
                """
                DELETE FROM colaboradores
                WHERE id = %s;
                """,
                (colaborador_id,),
            )

            cursor.execute(
                """
                SELECT id
                FROM colaboradores
                WHERE id = %s;
                """,
                (colaborador_id,),
            )

            assert cursor.fetchone() is None

        # Desfaz toda a transação para garantir um banco limpo
        conexao.rollback()

        print("\nTESTE APROVADO")
        print("Cadastro, consulta, atualização e remoção funcionaram.")
        print("Os dados de teste não foram mantidos no banco.")

    except Exception as erro:
        if conexao is not None:
            conexao.rollback()

        print("\nTESTE REPROVADO")
        print(f"Erro: {erro}")
        raise

    finally:
        if conexao is not None:
            conexao.close()
            print("Conexão encerrada.")


if __name__ == "__main__":
    testar_crud_colaborador()