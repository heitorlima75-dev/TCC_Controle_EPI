-- Tabela de colaboradores cadastrados
CREATE TABLE IF NOT EXISTS colaboradores (
    id BIGSERIAL PRIMARY KEY,
    nome VARCHAR(120) NOT NULL,
    matricula VARCHAR(30) NOT NULL UNIQUE,
    setor VARCHAR(80) NOT NULL,
    funcao VARCHAR(80) NOT NULL,
    codigo_qr VARCHAR(100) NOT NULL UNIQUE,
    ativo BOOLEAN NOT NULL DEFAULT TRUE,
    criado_em TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);


-- Tabela que registra tentativas de acesso
CREATE TABLE IF NOT EXISTS registros_acesso (
    id BIGSERIAL PRIMARY KEY,

    colaborador_id BIGINT,
    codigo_qr_lido VARCHAR(100) NOT NULL,
    qr_valido BOOLEAN NOT NULL,

    capacete_detectado BOOLEAN,
    oculos_detectado BOOLEAN,

    confianca_capacete NUMERIC(5, 4),
    confianca_oculos NUMERIC(5, 4),

    resultado VARCHAR(10) NOT NULL,
    motivo VARCHAR(255),

    data_hora TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_registro_colaborador
        FOREIGN KEY (colaborador_id)
        REFERENCES colaboradores(id),

    CONSTRAINT chk_resultado
        CHECK (resultado IN ('LIBERADO', 'NEGADO')),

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


-- Índices para facilitar as consultas do dashboard
CREATE INDEX IF NOT EXISTS idx_registros_colaborador
    ON registros_acesso(colaborador_id);

CREATE INDEX IF NOT EXISTS idx_registros_data_hora
    ON registros_acesso(data_hora);