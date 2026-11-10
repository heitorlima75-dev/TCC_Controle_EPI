"""Adiciona tokens seguros para recuperação de senha."""

from alembic import op
import sqlalchemy as sa


revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    """Cria a tabela de tokens de recuperação."""

    op.create_table(
        "tokens_recuperacao_senha",

        sa.Column(
            "id",
            sa.BigInteger(),
            primary_key=True,
            autoincrement=True,
        ),

        sa.Column(
            "administrador_id",
            sa.BigInteger(),
            nullable=False,
        ),

        sa.Column(
            "token_hash",
            sa.String(64),
            nullable=False,
        ),

        sa.Column(
            "expira_em",
            sa.DateTime(timezone=True),
            nullable=False,
        ),

        sa.Column(
            "utilizado_em",
            sa.DateTime(timezone=True),
            nullable=True,
        ),

        sa.Column(
            "criado_em",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),

        sa.CheckConstraint(
            "CHAR_LENGTH(token_hash) = 64",
            name="chk_token_recuperacao_hash",
        ),

        sa.ForeignKeyConstraint(
            ["administrador_id"],
            ["administradores.id"],
            name="fk_token_recuperacao_administrador",
            ondelete="CASCADE",
        ),

        sa.UniqueConstraint(
            "token_hash",
            name="uq_tokens_recuperacao_token_hash",
        ),
    )

    op.create_index(
        "idx_tokens_recuperacao_administrador",
        "tokens_recuperacao_senha",
        ["administrador_id"],
    )

    op.create_index(
        "idx_tokens_recuperacao_expiracao",
        "tokens_recuperacao_senha",
        ["expira_em"],
    )


def downgrade():
    """Remove a tabela de tokens de recuperação."""

    op.drop_index(
        "idx_tokens_recuperacao_expiracao",
        table_name="tokens_recuperacao_senha",
    )

    op.drop_index(
        "idx_tokens_recuperacao_administrador",
        table_name="tokens_recuperacao_senha",
    )

    op.drop_table("tokens_recuperacao_senha")