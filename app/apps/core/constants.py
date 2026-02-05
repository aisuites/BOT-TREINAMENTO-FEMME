"""
Constantes da aplicação core - BOT FEMME INOVA.

Centraliza valores hardcoded para facilitar manutenção e configuração.
"""

# ============================================
# EMBEDDINGS E IA
# ============================================

# OpenAI
OPENAI_EMBEDDING_MODEL = 'text-embedding-3-small'
OPENAI_EMBEDDING_DIMENSIONS = 1536
OPENAI_CHAT_MODEL = 'gpt-4o-mini'  # Mais barato e eficiente que gpt-4-turbo

# Rate Limiting
EMBEDDING_GENERATION_DELAY_SECONDS = 0.2  # Delay entre gerações de embeddings

# Retrieval (RAG)
DEFAULT_RETRIEVAL_TOP_K = 5
DEFAULT_RETRIEVAL_THRESHOLD = 0.6  # Threshold de distância máxima (menor = mais similar)
DEFAULT_MAX_CONTEXT_TOKENS = 4000

# ============================================
# CHUNK TEMPLATES
# ============================================

# Número padrão de chunks por convênio
DEFAULT_CHUNK_TEMPLATES_COUNT = 14

# Categorias de chunks
CHUNK_CATEGORIES = {
    'definicoes': 'Definições',
    'exames': 'Exames e Procedimentos',
    'autorizacao': 'Autorização',
    'regras': 'Regras e Políticas',
    'unidades': 'Unidades de Atendimento',
    'planos': 'Planos e Coberturas',
}

# ============================================
# MÉTRICAS E CUSTOS
# ============================================

# Custos (em centavos de dólar)
EMBEDDING_COST_PER_1K_TOKENS = 0.002  # $0.00002 por 1K tokens
LLM_COST_PER_1K_INPUT_TOKENS = 0.01   # $0.0001 por 1K tokens
LLM_COST_PER_1K_OUTPUT_TOKENS = 0.03  # $0.0003 por 1K tokens

# Latência (em milissegundos)
LATENCY_THRESHOLD_FAST = 2000    # < 2s = rápido
LATENCY_THRESHOLD_MEDIUM = 5000  # < 5s = médio
# > 5s = lento

# Custo (em dólares)
COST_THRESHOLD_LOW = 0.01   # < $0.01 = baixo
# > $0.01 = alto

# ============================================
# PERCENTUAIS E THRESHOLDS
# ============================================

# Completion percentage
COMPLETION_PERCENTAGE_HIGH = 100  # 100% = completo
COMPLETION_PERCENTAGE_MEDIUM = 1  # > 0% = parcial
COMPLETION_PERCENTAGE_LOW = 0     # 0% = vazio

# ============================================
# LOGGING E ARQUIVOS
# ============================================

# Logging
LOG_FILE_MAX_BYTES = 15 * 1024 * 1024  # 15MB
LOG_FILE_BACKUP_COUNT = 10

# ============================================
# TIMEZONE
# ============================================

DEFAULT_TIMEZONE = 'America/Sao_Paulo'

# ============================================
# ADMIN DISPLAY
# ============================================

# Truncate lengths
TITLE_TRUNCATE_LENGTH = 50
CONTENT_PREVIEW_LENGTH = 30

# ============================================
# VALIDAÇÃO
# ============================================

# Minimum content length for embedding generation
MIN_CONTENT_LENGTH_FOR_EMBEDDING = 10

# ============================================
# CACHE
# ============================================

# Cache timeouts (em segundos)
CACHE_TIMEOUT_SHORT = 300      # 5 minutos
CACHE_TIMEOUT_MEDIUM = 3600    # 1 hora
CACHE_TIMEOUT_LONG = 86400     # 24 horas
