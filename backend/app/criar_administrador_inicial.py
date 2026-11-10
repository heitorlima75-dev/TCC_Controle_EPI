import os
import re
from getpass import getpass
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import func, select
from werkzeug.security import generate_password_hash

from backend.app.modelos import Administrador
from backend.app.orm import SessaoLocal


# ============================================================
# CONFIGURAÇÃO
# ============================================================

PASTA_PROJETO = Path(__file__).resolve().parents[2]

load_dotenv(PASTA_PROJETO / ".env")


# ============================================================
# VALIDAÇÕES
# ============================================================

def email_valido(email):
    """Executa uma validação básica do endereço de e-mail."""

    padrao = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"

    return re.fullmatch(
        padrao,
        email,
    ) is not None


# ============================================================
# CADASTRO INICIAL
# ============================================================

def criar_administrador_inicial():
    """Cria o primeiro administrador do banco selecionado."""

    modo_banco = os.getenv(
        "DB_MODE",
        "local",
    ).strip().lower()

    usuario_padrao = os.getenv(
        "ADMIN_USERNAME",
        "admin",
    ).strip()

    print()
    print("=" * 60)
    print("CADASTRO DO ADMINISTRADOR INICIAL")
    print("=" * 60)

    print(f"Banco selecionado: {modo_banco}")
    print()

    usuario_informado = input(
        f"Usuário [{usuario_padrao}]: "
    ).strip()

    usuario = (
        usuario_informado
        or usuario_padrao
    )

    email = input(
        "E-mail para recuperação de senha: "
    ).strip().lower()

    if not usuario:
        raise ValueError(
            "O usuário administrativo é obrigatório."
        )

    if len(usuario) > 80:
        raise ValueError(
            "O usuário pode possuir no máximo 80 caracteres."
        )

    if not email_valido(email):
        raise ValueError(
            "O endereço de e-mail informado é inválido."
        )

    if len(email) > 254:
        raise ValueError(
            "O e-mail pode possuir no máximo 254 caracteres."
        )

    senha = getpass(
        "Senha administrativa atual: "
    )

    confirmacao = getpass(
        "Confirme a senha administrativa: "
    )

    if senha != confirmacao:
        raise ValueError(
            "As senhas informadas são diferentes."
        )

    if len(senha) < 8:
        raise ValueError(
            "A senha precisa possuir pelo menos 8 caracteres."
        )

    senha_hash = generate_password_hash(
        senha
    )

    with SessaoLocal() as sessao:
        administrador_usuario = sessao.scalar(
            select(Administrador).where(
                func.lower(
                    Administrador.usuario
                ) == usuario.lower()
            )
        )

        if administrador_usuario:
            raise ValueError(
                "Já existe um administrador com esse usuário."
            )

        administrador_email = sessao.scalar(
            select(Administrador).where(
                func.lower(
                    Administrador.email
                ) == email
            )
        )

        if administrador_email:
            raise ValueError(
                "Já existe um administrador com esse e-mail."
            )

        administrador = Administrador(
            usuario=usuario,
            email=email,
            senha_hash=senha_hash,
            ativo=True,
        )

        sessao.add(
            administrador
        )

        sessao.commit()
        sessao.refresh(
            administrador
        )

        print()
        print("ADMINISTRADOR CRIADO COM SUCESSO")
        print(f"ID: {administrador.id}")
        print(f"Usuário: {administrador.usuario}")
        print(f"E-mail: {administrador.email}")
        print(f"Ativo: {administrador.ativo}")


if __name__ == "__main__":
    criar_administrador_inicial()