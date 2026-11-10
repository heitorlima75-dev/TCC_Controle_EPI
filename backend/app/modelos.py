from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.orm import Base

# ============================================================
# ADMINISTRADORES
# ============================================================

class Administrador(Base):
    """Representa um administrador autorizado do sistema."""

    __tablename__ = "administradores"

    __table_args__ = (
        CheckConstraint(
            "BTRIM(usuario) <> ''",
            name="chk_administrador_usuario_preenchido",
        ),

        CheckConstraint(
            "BTRIM(email) <> ''",
            name="chk_administrador_email_preenchido",
        ),
    )

    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True,
        autoincrement=True,
    )

    usuario: Mapped[str] = mapped_column(
        String(80),
        nullable=False,
        unique=True,
    )

    email: Mapped[str] = mapped_column(
        String(254),
        nullable=False,
        unique=True,
    )

    senha_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    ativo: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=text("TRUE"),
    )

    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )

    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )

    # ============================================================
# TOKENS DE RECUPERAÇÃO DE SENHA
# ============================================================

class TokenRecuperacaoSenha(Base):
    """
    Representa um token temporário e de uso único.

    O token original nunca é armazenado no banco.
    Somente o hash SHA-256 é persistido.
    """

    __tablename__ = "tokens_recuperacao_senha"

    __table_args__ = (
        CheckConstraint(
            "CHAR_LENGTH(token_hash) = 64",
            name="chk_token_recuperacao_hash",
        ),

        Index(
            "idx_tokens_recuperacao_administrador",
            "administrador_id",
        ),

        Index(
            "idx_tokens_recuperacao_expiracao",
            "expira_em",
        ),
    )

    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True,
        autoincrement=True,
    )

    administrador_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey(
            "administradores.id",
            name="fk_token_recuperacao_administrador",
            ondelete="CASCADE",
        ),
        nullable=False,
    )

    token_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        unique=True,
    )

    expira_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    utilizado_em: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )
# ============================================================
# COLABORADORES
# ============================================================

class Colaborador(Base):
    """Representa a tabela existente de colaboradores."""

    __tablename__ = "colaboradores"

    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True,
        autoincrement=True,
    )

    nome: Mapped[str] = mapped_column(
        String(120),
        nullable=False,
    )

    matricula: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        unique=True,
        server_default=text(
            "('COL-' || LPAD("
            "nextval('seq_matricula_colaborador')::TEXT, 6, '0'))"
        ),
    )

    setor: Mapped[str] = mapped_column(
        String(80),
        nullable=False,
    )

    funcao: Mapped[str] = mapped_column(
        String(80),
        nullable=False,
    )

    ativo: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=text("TRUE"),
    )

    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )

    cartoes: Mapped[list["CartaoAcesso"]] = relationship(
        back_populates="colaborador",
        passive_deletes="all",
    )

    registros: Mapped[list["RegistroAcesso"]] = relationship(
        back_populates="colaborador",
        passive_deletes="all",
    )


# ============================================================
# CARTÕES DE ACESSO
# ============================================================

class CartaoAcesso(Base):
    """Representa os cartões existentes, inclusive cancelados."""

    __tablename__ = "cartoes_acesso"

    __table_args__ = (
        CheckConstraint(
            "status IN ('VALIDO', 'CANCELADO')",
            name="chk_status_cartao",
        ),

        CheckConstraint(
            "(status = 'VALIDO' AND invalidado_em IS NULL) OR "
            "(status = 'CANCELADO' AND invalidado_em IS NOT NULL)",
            name="chk_cartao_invalidacao",
        ),

        Index(
            "idx_um_cartao_valido_por_colaborador",
            "colaborador_id",
            unique=True,
            postgresql_where=text("status = 'VALIDO'"),
        ),

        Index(
            "idx_cartoes_colaborador",
            "colaborador_id",
        ),

        Index(
            "idx_cartoes_codigo_qr",
            "codigo_qr",
        ),
    )

    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True,
        autoincrement=True,
    )

    colaborador_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey(
            "colaboradores.id",
            name="fk_cartao_colaborador",
        ),
        nullable=False,
    )

    codigo_qr: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        unique=True,
    )

    status: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        server_default=text("'VALIDO'"),
    )

    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )

    invalidado_em: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    motivo_invalidacao: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    colaborador: Mapped["Colaborador"] = relationship(
        back_populates="cartoes",
    )

    registros: Mapped[list["RegistroAcesso"]] = relationship(
        back_populates="cartao",
        passive_deletes="all",
    )


# ============================================================
# REGISTROS DE ACESSO
# ============================================================

class RegistroAcesso(Base):
    """Representa o histórico de tentativas de acesso."""

    __tablename__ = "registros_acesso"

    __table_args__ = (
        CheckConstraint(
            "resultado IN ('LIBERADO', 'NEGADO')",
            name="chk_resultado",
        ),

        CheckConstraint(
            "confianca_capacete IS NULL OR "
            "confianca_capacete BETWEEN 0 AND 1",
            name="chk_confianca_capacete",
        ),

        CheckConstraint(
            "confianca_oculos IS NULL OR "
            "confianca_oculos BETWEEN 0 AND 1",
            name="chk_confianca_oculos",
        ),

        Index(
            "idx_registros_colaborador",
            "colaborador_id",
        ),

        Index(
            "idx_registros_cartao",
            "cartao_id",
        ),

        Index(
            "idx_registros_data_hora",
            "data_hora",
        ),
    )

    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True,
        autoincrement=True,
    )

    colaborador_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey(
            "colaboradores.id",
            name="fk_registro_colaborador",
        ),
        nullable=True,
    )

    cartao_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey(
            "cartoes_acesso.id",
            name="fk_registro_cartao",
        ),
        nullable=True,
    )

    codigo_qr_lido: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    qr_valido: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
    )

    capacete_detectado: Mapped[bool | None] = mapped_column(
        Boolean,
        nullable=True,
    )

    oculos_detectado: Mapped[bool | None] = mapped_column(
        Boolean,
        nullable=True,
    )

    confianca_capacete: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 4),
        nullable=True,
    )

    confianca_oculos: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 4),
        nullable=True,
    )

    resultado: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
    )

    motivo: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    data_hora: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )

    colaborador: Mapped[Colaborador | None] = relationship(
        back_populates="registros",
    )

    cartao: Mapped[CartaoAcesso | None] = relationship(
        back_populates="registros",
    )