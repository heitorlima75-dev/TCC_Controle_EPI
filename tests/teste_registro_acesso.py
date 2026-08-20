import sys
from pathlib import Path


PASTA_PROJETO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PASTA_PROJETO))

from app.banco import conectar


def testar_registros_acesso():
    conexao = None

    try:
        conexao = conectar()

        with conexao.cursor() as cursor:
            # Cria um colaborador temporário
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
                    "Teste Registro de Acesso",
                    "ACESSO-TESTE-001",
                    "Produção",
                    "Operador",
                    "QR-ACESSO-TESTE-001",
                ),
            )

            colaborador_id = cursor.fetchone()[0]

            # Testa um acesso liberado
            cursor.execute(
                """
                INSERT INTO registros_acesso (
                    colaborador_id,
                    codigo_qr_lido,
                    qr_valido,
                    capacete_detectado,
                    oculos_detectado,
                    confianca_capacete,
                    confianca_oculos,
                    resultado,
                    motivo
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id;
                """,
                (
                    colaborador_id,
                    "QR-ACESSO-TESTE-001",
                    True,
                    True,
                    True,
                    0.95,
                    0.91,
                    "LIBERADO",
                    "Todos os EPIs foram detectados.",
                ),
            )

            acesso_liberado_id = cursor.fetchone()[0]

            # Testa um acesso negado
            cursor.execute(
                """
                INSERT INTO registros_acesso (
                    colaborador_id,
                    codigo_qr_lido,
                    qr_valido,
                    capacete_detectado,
                    oculos_detectado,
                    confianca_capacete,
                    confianca_oculos,
                    resultado,
                    motivo
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id;
                """,
                (
                    colaborador_id,
                    "QR-ACESSO-TESTE-001",
                    True,
                    True,
                    False,
                    0.93,
                    0.20,
                    "NEGADO",
                    "Óculos de proteção não detectados.",
                ),
            )

            acesso_negado_id = cursor.fetchone()[0]

            # Consulta os dois registros
            cursor.execute(
                """
                SELECT
                    resultado,
                    capacete_detectado,
                    oculos_detectado,
                    motivo
                FROM registros_acesso
                WHERE id IN (%s, %s)
                ORDER BY id;
                """,
                (acesso_liberado_id, acesso_negado_id),
            )

            registros = cursor.fetchall()

            assert len(registros) == 2

            assert registros[0][0] == "LIBERADO"
            assert registros[0][1] is True
            assert registros[0][2] is True

            assert registros[1][0] == "NEGADO"
            assert registros[1][1] is True
            assert registros[1][2] is False

        # Desfaz todos os dados temporários
        conexao.rollback()

        print("\nTESTE APROVADO")
        print("Registro de acesso liberado funcionando.")
        print("Registro de acesso negado funcionando.")
        print("Os dados temporários não foram mantidos.")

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
    testar_registros_acesso()