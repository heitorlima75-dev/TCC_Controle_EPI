import sys
from pathlib import Path


PASTA_PROJETO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PASTA_PROJETO))

from app.banco import (
    buscar_colaborador_por_matricula,
    buscar_colaborador_por_qr,
    cadastrar_colaborador,
    conectar,
)


MATRICULA_TESTE = "FUNCAO-TESTE-001"
QR_TESTE = "QR-FUNCAO-TESTE-001"


def limpar_dados_teste():
    conexao = conectar()

    try:
        with conexao.cursor() as cursor:
            cursor.execute(
                """
                DELETE FROM colaboradores
                WHERE matricula = %s;
                """,
                (MATRICULA_TESTE,),
            )

        conexao.commit()

    finally:
        conexao.close()


def testar_funcoes_colaborador():
    limpar_dados_teste()

    try:
        cadastrado = cadastrar_colaborador(
            nome="Colaborador Função Teste",
            matricula=MATRICULA_TESTE,
            setor="Automação",
            funcao="Técnico de Automação",
            codigo_qr=QR_TESTE,
        )

        assert cadastrado["matricula"] == MATRICULA_TESTE
        assert cadastrado["ativo"] is True

        encontrado_matricula = buscar_colaborador_por_matricula(
            MATRICULA_TESTE
        )

        assert encontrado_matricula is not None
        assert encontrado_matricula["nome"] == "Colaborador Função Teste"

        encontrado_qr = buscar_colaborador_por_qr(QR_TESTE)

        assert encontrado_qr is not None
        assert encontrado_qr["codigo_qr"] == QR_TESTE

        print("\nTESTE APROVADO")
        print("As funções de cadastro e consulta funcionaram.")

    except Exception as erro:
        print("\nTESTE REPROVADO")
        print(f"Erro: {erro}")
        raise

    finally:
        limpar_dados_teste()
        print("Os dados de teste foram removidos.")
        print("Conexão encerrada.")


if __name__ == "__main__":
    testar_funcoes_colaborador()