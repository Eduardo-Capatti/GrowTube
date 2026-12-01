CREATE TABLE IF NOT EXISTS usuario (
    id_usuario INT NOT NULL AUTO_INCREMENT,
    nome_usuario VARCHAR(100) NOT NULL,
    email_usuario VARCHAR(254) NOT NULL,
    senha_hash VARCHAR(255) NOT NULL,
    criado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id_usuario),
    UNIQUE KEY uq_usuario_email (email_usuario)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS sessao (
    id_sessao BIGINT NOT NULL AUTO_INCREMENT,
    id_usuario INT NOT NULL,
    token_hash CHAR(64) NOT NULL,
    expira_em DATETIME NOT NULL,
    criado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id_sessao),
    UNIQUE KEY uq_sessao_token (token_hash),
    KEY idx_sessao_usuario (id_usuario),
    CONSTRAINT fk_sessao_usuario FOREIGN KEY (id_usuario) REFERENCES usuario (id_usuario) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS buscador (
    id_buscador BIGINT NOT NULL AUTO_INCREMENT,
    id_usuario INT NOT NULL,
    palavra_chave VARCHAR(160) NOT NULL DEFAULT '',
    canal VARCHAR(160) NOT NULL DEFAULT '',
    ordenacao ENUM('relevance', 'viewCount') NOT NULL DEFAULT 'relevance',
    resultados_json JSON NULL,
    criado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id_buscador),
    KEY idx_buscador_usuario_criado (id_usuario, criado_em),
    CONSTRAINT fk_buscador_usuario FOREIGN KEY (id_usuario) REFERENCES usuario (id_usuario) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS mensagem_chat (
    id_mensagem BIGINT NOT NULL AUTO_INCREMENT,
    id_buscador BIGINT NOT NULL,
    id_usuario INT NOT NULL,
    papel ENUM('user', 'assistant') NOT NULL,
    conteudo TEXT NOT NULL,
    criado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id_mensagem),
    KEY idx_mensagem_busca_criado (id_buscador, criado_em, id_mensagem),
    KEY idx_mensagem_usuario (id_usuario),
    CONSTRAINT fk_mensagem_buscador FOREIGN KEY (id_buscador) REFERENCES buscador (id_buscador) ON DELETE CASCADE,
    CONSTRAINT fk_mensagem_usuario FOREIGN KEY (id_usuario) REFERENCES usuario (id_usuario) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS video (
    id_video BIGINT NOT NULL AUTO_INCREMENT,
    youtube_id VARCHAR(32) NOT NULL,
    titulo_video VARCHAR(200) NULL,
    descricao_video TEXT NULL,
    tags_video JSON NULL,
    transcricao LONGTEXT NULL,
    canal VARCHAR(100) NULL,
    inscritos BIGINT UNSIGNED NULL,
    likes BIGINT UNSIGNED NULL,
    visualizacoes BIGINT UNSIGNED NULL,
    thumb VARCHAR(500) NULL,
    atualizado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id_video),
    UNIQUE KEY uq_video_youtube_id (youtube_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS buscador_video (
    id_buscador BIGINT NOT NULL,
    id_video BIGINT NOT NULL,
    posicao SMALLINT UNSIGNED NOT NULL DEFAULT 0,
    PRIMARY KEY (id_buscador, id_video),
    KEY idx_buscador_video_video (id_video),
    CONSTRAINT fk_buscador_video_buscador FOREIGN KEY (id_buscador) REFERENCES buscador (id_buscador) ON DELETE CASCADE,
    CONSTRAINT fk_buscador_video_video FOREIGN KEY (id_video) REFERENCES video (id_video) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS elemento_thumbnail (
    id_elemento_thumb BIGINT NOT NULL AUTO_INCREMENT,
    elementos JSON NULL,
    id_video BIGINT NOT NULL,
    id_buscador BIGINT NOT NULL,
    PRIMARY KEY (id_elemento_thumb),
    UNIQUE KEY uq_elemento_video_busca (id_video, id_buscador),
    KEY idx_elemento_buscador (id_buscador),
    CONSTRAINT fk_elemento_buscador FOREIGN KEY (id_buscador) REFERENCES buscador (id_buscador) ON DELETE CASCADE,
    CONSTRAINT fk_elemento_video FOREIGN KEY (id_video) REFERENCES video (id_video) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS analise_transcricao (
    id_transcricao BIGINT NOT NULL AUTO_INCREMENT,
    transcricao JSON NULL,
    id_video BIGINT NOT NULL,
    id_buscador BIGINT NOT NULL,
    PRIMARY KEY (id_transcricao),
    UNIQUE KEY uq_transcricao_video_busca (id_video, id_buscador),
    KEY idx_transcricao_buscador (id_buscador),
    CONSTRAINT fk_transcricao_video FOREIGN KEY (id_video) REFERENCES video (id_video) ON DELETE CASCADE,
    CONSTRAINT fk_transcricao_buscador FOREIGN KEY (id_buscador) REFERENCES buscador (id_buscador) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS descricao_titulo (
    id_descricao_titulo BIGINT NOT NULL AUTO_INCREMENT,
    descricao_titulo JSON NULL,
    id_video BIGINT NOT NULL,
    id_buscador BIGINT NOT NULL,
    PRIMARY KEY (id_descricao_titulo),
    UNIQUE KEY uq_descricao_video_busca (id_video, id_buscador),
    KEY idx_descricao_buscador (id_buscador),
    CONSTRAINT fk_descricao_video FOREIGN KEY (id_video) REFERENCES video (id_video) ON DELETE CASCADE,
    CONSTRAINT fk_descricao_buscador FOREIGN KEY (id_buscador) REFERENCES buscador (id_buscador) ON DELETE CASCADE
) ENGINE=InnoDB;
