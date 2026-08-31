-- ============================================================
-- SISTEMA DE CONTROLE DE ACESSO COM VERIFICAÇÃO DE EPIs
-- Banco de dados: controle_epi
-- ============================================================


-- ============================================================
-- SEQUÊNCIA PARA MATRÍCULA AUTOMÁTICA
-- ============================================================

CREATE SEQUENCE IF NOT EXISTS seq_matricula_colaborador
    START WITH 1
    INCREMENT BY 1;


-- ============================================================
-- TABELA DE COLABORADORES
-- ============================================================

CREATE TABLE IF NOT EXISTS colaboradores (
    id BIGSERIAL PRIMARY KEY,

    nome VARCHAR(120) NOT NULL,

    matricula VARCHAR(30)
        NOT NULL
        UNIQUE
        DEFAULT (
            'COL-' ||
            LPAD(
                nextval('seq_matricula_colaborador')::TEXT,
                6,
                '0'
            )
        ),

    setor VARCHAR(80) NOT NULL,

    funcao VARCHAR(80) NOT NULL,

    ativo BOOLEAN
        NOT NULL
        DEFAULT TRUE,

    criado_em TIMESTAMP WITH TIME ZONE
        NOT NULL
        DEFAULT CURRENT_TIMESTAMP
);


-- ============================================================
-- TABELA DE CARTÕES / QR CODES
-- ============================================================

CREATE TABLE IF NOT EXISTS cartoes_acesso (
    id BIGSERIAL PRIMARY KEY,

    colaborador_id BIGINT NOT NULL,

    codigo_qr VARCHAR(100)
        NOT NULL
        UNIQUE,

    status VARCHAR(10)
        NOT NULL
        DEFAULT 'VALIDO',

    criado_em TIMESTAMP WITH TIME ZONE
        NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    invalidado_em TIMESTAMP WITH TIME ZONE,

    motivo_invalidacao VARCHAR(255),

    CONSTRAINT fk_cartao_colaborador
        FOREIGN KEY (colaborador_id)
        REFERENCES colaboradores(id),

    CONSTRAINT chk_status_cartao
        CHECK (
            status IN (
                'VALIDO',
                'CANCELADO'
            )
        ),

    CONSTRAINT chk_cartao_invalidacao
        CHECK (
            (
                status = 'VALIDO'
                AND invalidado_em IS NULL
            )
            OR
            (
                status = 'CANCELADO'
                AND invalidado_em IS NOT NULL
            )
        )
);


-- ============================================================
-- GARANTE APENAS UM CARTÃO VÁLIDO POR COLABORADOR
-- ============================================================

CREATE UNIQUE INDEX IF NOT EXISTS
    idx_um_cartao_valido_por_colaborador
ON cartoes_acesso(colaborador_id)
WHERE status = 'VALIDO';


-- ============================================================
-- TABELA DE REGISTROS DE ACESSO
-- ============================================================

CREATE TABLE IF NOT EXISTS registros_acesso (
    id BIGSERIAL PRIMARY KEY,

    colaborador_id BIGINT,

    cartao_id BIGINT,

    codigo_qr_lido VARCHAR(100)
        NOT NULL,

    qr_valido BOOLEAN
        NOT NULL,

    capacete_detectado BOOLEAN,

    oculos_detectado BOOLEAN,

    confianca_capacete NUMERIC(5, 4),

    confianca_oculos NUMERIC(5, 4),

    resultado VARCHAR(10)
        NOT NULL,

    motivo VARCHAR(255),

    data_hora TIMESTAMP WITH TIME ZONE
        NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_registro_colaborador
        FOREIGN KEY (colaborador_id)
        REFERENCES colaboradores(id),

    CONSTRAINT fk_registro_cartao
        FOREIGN KEY (cartao_id)
        REFERENCES cartoes_acesso(id),

    CONSTRAINT chk_resultado
        CHECK (
            resultado IN (
                'LIBERADO',
                'NEGADO'
            )
        ),

    CONSTRAINT chk_confianca_capacete
        CHECK (
            confianca_capacete IS NULL
            OR confianca_capacete BETWEEN 0 AND 1
        ),

    CONSTRAINT chk_confianca_oculos
        CHECK (
            confianca_oculos IS NULL
            OR confianca_oculos BETWEEN 0 AND 1
        )
);


-- ============================================================
-- ÍNDICES
-- ============================================================

CREATE INDEX IF NOT EXISTS
    idx_cartoes_colaborador
ON cartoes_acesso(colaborador_id);


CREATE INDEX IF NOT EXISTS
    idx_cartoes_codigo_qr
ON cartoes_acesso(codigo_qr);


CREATE INDEX IF NOT EXISTS
    idx_registros_colaborador
ON registros_acesso(colaborador_id);


CREATE INDEX IF NOT EXISTS
    idx_registros_cartao
ON registros_acesso(cartao_id);


CREATE INDEX IF NOT EXISTS
    idx_registros_data_hora
ON registros_acesso(data_hora);