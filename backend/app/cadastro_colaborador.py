from backend.app.banco import (
    buscar_colaborador_por_matricula,
    cadastrar_colaborador,
)
from backend.app.banco import.gerador_qrcode import gerar_codigo_qr, gerar_imagem_qrcode


def cadastrar_colaborador_com_qrcode(nome, matricula, setor, funcao):
    """Cadastra o colaborador e gera seu QR Code exclusivo."""

    nome = nome.strip()
    matricula = matricula.strip()
    setor = setor.strip()
    funcao = funcao.strip()

    if not nome:
        raise ValueError("O nome não pode estar vazio.")

    if not matricula:
        raise ValueError("A matrícula não pode estar vazia.")

    if not setor:
        raise ValueError("O setor não pode estar vazio.")

    if not funcao:
        raise ValueError("A função não pode estar vazia.")

    colaborador_existente = buscar_colaborador_por_matricula(matricula)

    if colaborador_existente:
        raise ValueError("Já existe um colaborador com essa matrícula.")

    codigo_qr = gerar_codigo_qr()
    caminho_qrcode = gerar_imagem_qrcode(codigo_qr, matricula)

    try:
        colaborador = cadastrar_colaborador(
            nome=nome,
            matricula=matricula,
            setor=setor,
            funcao=funcao,
            codigo_qr=codigo_qr,
        )

    except Exception:
        if caminho_qrcode.exists():
            caminho_qrcode.unlink()

        raise

    return {
        "colaborador": colaborador,
        "caminho_qrcode": str(caminho_qrcode),
    }