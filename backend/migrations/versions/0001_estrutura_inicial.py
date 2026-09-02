"""Estrutura inicial do sistema de controle de EPIs."""

from alembic import op
import sqlalchemy as sa


revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    """Cria a estrutura em um banco que ainda não possui as tabelas."""

    # ========================================================
    # SEQUÊNCIA DAS MATRÍCULAS
    # ========================================================

    op.execute(
        sa.schema.CreateSequence(
            sa.Sequence(
                "seq_matricula_colaborador",
                data_type=sa.BigInteger(),
                start=1,
                increment=1,
                minvalue=1,
                maxvalue=9223372036854775807,
                cycle=False,
                cache=1,
            )
        )
    )

    # ========================================================
    # COLABORADORES
    # ========================================================

    op.create_table(
        "colaboradores",

        sa.Column(
            "id",
            sa.BigInteger(),
            primary_key=True,
            autoincrement=True,
        ),

        sa.Column("nome", sa.String(120), nullable=False),

        sa.Column(
            "matricula",
            sa.String(30),
            nullable=False,
            server_default=sa.text(
                "('COL-' || LPAD("
                "nextval('seq_matricula_colaborador')::TEXT, 6, '0'))"
            ),
        ),

        sa.Column("setor", sa.String(80), nullable=False),
        sa.Column("funcao", sa.String(80), nullable=False),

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

        sa.UniqueConstraint("matricula"),
    )

    # ========================================================
    # CARTÕES DE ACESSO
    # ========================================================

    op.create_table(
        "cartoes_acesso",

        sa.Column(
            "id",
            sa.BigInteger(),
            primary_key=True,
            autoincrement=True,
        ),

        sa.Column(
            "colaborador_id",
            sa.BigInteger(),
            nullable=False,
        ),

        sa.Column("codigo_qr", sa.String(100), nullable=False),

        sa.Column(
            "status",
            sa.String(10),
            nullable=False,
            server_default=sa.text("'VALIDO'"),
        ),

        sa.Column(
            "criado_em",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),

        sa.Column(
            "invalidado_em",
            sa.DateTime(timezone=True),
            nullable=True,
        ),

        sa.Column(
            "motivo_invalidacao",
            sa.String(255),
            nullable=True,
        ),

        sa.ForeignKeyConstraint(
            ["colaborador_id"],
            ["colaboradores.id"],
            name="fk_cartao_colaborador",
        ),

        sa.UniqueConstraint("codigo_qr"),

        sa.CheckConstraint(
            "status IN ('VALIDO', 'CANCELADO')",
            name="chk_status_cartao",
        ),

        sa.CheckConstraint(
            "(status = 'VALIDO' AND invalidado_em IS NULL) OR "
            "(status = 'CANCELADO' AND invalidado_em IS NOT NULL)",
            name="chk_cartao_invalidacao",
        ),
    )

    op.create_index(
        "idx_um_cartao_valido_por_colaborador",
        "cartoes_acesso",
        ["colaborador_id"],
        unique=True,
        postgresql_where=sa.text("status = 'VALIDO'"),
    )

    op.create_index(
        "idx_cartoes_colaborador",
        "cartoes_acesso",
        ["colaborador_id"],
    )

    op.create_index(
        "idx_cartoes_codigo_qr",
        "cartoes_acesso",
        ["codigo_qr"],
    )

    # ========================================================
    # REGISTROS DE ACESSO
    # ========================================================

    op.create_table(
        "registros_acesso",

        sa.Column(
            "id",
            sa.BigInteger(),
            primary_key=True,
            autoincrement=True,
        ),

        sa.Column(
            "colaborador_id",
            sa.BigInteger(),
            nullable=True,
        ),

        sa.Column(
            "cartao_id",
            sa.BigInteger(),
            nullable=True,
        ),

        sa.Column(
            "codigo_qr_lido",
            sa.String(100),
            nullable=False,
        ),

        sa.Column("qr_valido", sa.Boolean(), nullable=False),
        sa.Column("capacete_detectado", sa.Boolean(), nullable=True),
        sa.Column("oculos_detectado", sa.Boolean(), nullable=True),

        sa.Column(
            "confianca_capacete",
            sa.Numeric(5, 4),
            nullable=True,
        ),

        sa.Column(
            "confianca_oculos",
            sa.Numeric(5, 4),
            nullable=True,
        ),

        sa.Column("resultado", sa.String(10), nullable=False),
        sa.Column("motivo", sa.String(255), nullable=True),

        sa.Column(
            "data_hora",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),

        sa.ForeignKeyConstraint(
            ["colaborador_id"],
            ["colaboradores.id"],
            name="fk_registro_colaborador",
        ),

        sa.ForeignKeyConstraint(
            ["cartao_id"],
            ["cartoes_acesso.id"],
            name="fk_registro_cartao",
        ),

        sa.CheckConstraint(
            "resultado IN ('LIBERADO', 'NEGADO')",
            name="chk_resultado",
        ),

        sa.CheckConstraint(
            "confianca_capacete IS NULL OR "
            "confianca_capacete BETWEEN 0 AND 1",
            name="chk_confianca_capacete",
        ),

        sa.CheckConstraint(
            "confianca_oculos IS NULL OR "
            "confianca_oculos BETWEEN 0 AND 1",
            name="chk_confianca_oculos",
        ),
    )

    op.create_index(
        "idx_registros_colaborador",
        "registros_acesso",
        ["colaborador_id"],
    )

    op.create_index(
        "idx_registros_cartao",
        "registros_acesso",
        ["cartao_id"],
    )

    op.create_index(
        "idx_registros_data_hora",
        "registros_acesso",
        ["data_hora"],
    )


def downgrade():
    """ATENÇÃO: remove as tabelas e seus dados."""

    op.drop_table("registros_acesso")
    op.drop_table("cartoes_acesso")
    op.drop_table("colaboradores")

    op.execute(
        sa.schema.DropSequence(
            sa.Sequence("seq_matricula_colaborador")
        )
    )