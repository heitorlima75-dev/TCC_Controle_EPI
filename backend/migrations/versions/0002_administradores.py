"""Adiciona administradores ao sistema."""

from alembic import op
import sqlalchemy as sa


revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    """Cria a tabela de administradores."""

    op.create_table(
        "administradores",

        sa.Column(
            "id",
            sa.BigInteger(),
            primary_key=True,
            autoincrement=True,
        ),

        sa.Column(
            "usuario",
            sa.String(80),
            nullable=False,
        ),

        sa.Column(
            "email",
            sa.String(254),
            nullable=False,
        ),

        sa.Column(
            "senha_hash",
            sa.String(255),
            nullable=False,
        ),

        sa.Column(
            "ativo",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("TRUE"),
        ),

        sa.Column(
            "criado_em",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),

        sa.Column(
            "atualizado_em",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),

        sa.CheckConstraint(
            "BTRIM(usuario) <> ''",
            name="chk_administrador_usuario_preenchido",
        ),

        sa.CheckConstraint(
            "BTRIM(email) <> ''",
            name="chk_administrador_email_preenchido",
        ),

        sa.UniqueConstraint(
            "usuario",
            name="uq_administradores_usuario",
        ),

        sa.UniqueConstraint(
            "email",
            name="uq_administradores_email",
        ),
    )


def downgrade():
    """Remove a tabela de administradores."""

    op.drop_table("administradores")