-- =============================================================================
-- BOT FEMME INOVA - SCRIPT DE INICIALIZAÇÃO DO POSTGRESQL
-- =============================================================================
-- Este script é executado automaticamente quando o PostgreSQL é criado
-- Data: 09/01/2026

-- =============================================================================
-- EXTENSÕES PARA BOT FEMME
-- =============================================================================

-- UUID para IDs únicos (sessões de chat)
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Texto completo (Full Text Search) para busca em documentos
CREATE EXTENSION IF NOT EXISTS "unaccent";

-- Trigram para busca aproximada
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Vector para embeddings e busca semântica (RAG)
CREATE EXTENSION IF NOT EXISTS "vector";

-- =============================================================================
-- FUNÇÕES ÚTEIS PARA BOT FEMME
-- =============================================================================

-- Função para slugify (converter texto em slug)
CREATE OR REPLACE FUNCTION slugify(value TEXT)
RETURNS TEXT AS $$
BEGIN
    RETURN trim(both '-' from regexp_replace(lower(unaccent(value)), '[^a-z0-9\\-_]+', '-', 'gi'));
END;
$$ LANGUAGE plpgsql IMMUTABLE STRICT;

-- =============================================================================
-- CONFIGURAÇÕES DE DESENVOLVIMENTO
-- =============================================================================

-- Timezone para Fortaleza/Ceará
SET timezone = 'America/Fortaleza';

-- Configurações de memória para desenvolvimento (256MB container)
ALTER SYSTEM SET shared_buffers = '64MB';
ALTER SYSTEM SET work_mem = '2MB';
ALTER SYSTEM SET maintenance_work_mem = '32MB';
ALTER SYSTEM SET effective_cache_size = '192MB';

-- Reload das configurações
SELECT pg_reload_conf();

-- =============================================================================
-- LOG DE INICIALIZAÇÃO
-- =============================================================================

DO $$
BEGIN
    RAISE NOTICE '=============================================================================';
    RAISE NOTICE 'BOT FEMME INOVA - PostgreSQL inicializado com sucesso!';
    RAISE NOTICE '=============================================================================';
    RAISE NOTICE 'Database: %', current_database();
    RAISE NOTICE 'Versão PostgreSQL: %', version();
    RAISE NOTICE 'Extensão pgvector: INSTALADA';
    RAISE NOTICE 'Timezone: %', current_setting('timezone');
    RAISE NOTICE 'Data/Hora: %', now();
    RAISE NOTICE '=============================================================================';
END $$;
