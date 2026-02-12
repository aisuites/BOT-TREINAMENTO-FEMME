#!/bin/bash
# =============================================================================
# BOT FEMME INOVA - SCRIPT DE BACKUP DO BANCO DE DADOS
# =============================================================================
# Este script cria backup do banco de dados e arquivos de mídia
# Uso: bash backup_database.sh
# Data: 12/02/2026

set -e

# Cores
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Funções de log
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[✓]${NC} $1"
}

log_error() {
    echo -e "${RED}[✗]${NC} $1"
}

# Configurações
BACKUP_DIR="/opt/backups/bot"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="bot_backup_${TIMESTAMP}.sql"
MEDIA_BACKUP="bot_media_${TIMESTAMP}.tar.gz"

echo ""
log_info "BOT FEMME INOVA - Backup do Banco de Dados"
echo ""

# Criar diretório de backup se não existir
mkdir -p $BACKUP_DIR

# Verificar se container está rodando
if ! docker ps | grep -q bot_postgres; then
    log_error "Container bot_postgres não está rodando"
    exit 1
fi

# Backup do banco de dados
log_info "Criando backup do banco de dados..."
docker exec bot_postgres pg_dump -U bot_user -d bot_db --clean --if-exists > "${BACKUP_DIR}/${BACKUP_FILE}"

if [ -f "${BACKUP_DIR}/${BACKUP_FILE}" ]; then
    BACKUP_SIZE=$(du -h "${BACKUP_DIR}/${BACKUP_FILE}" | cut -f1)
    log_success "Backup criado: ${BACKUP_FILE} (${BACKUP_SIZE})"
else
    log_error "Erro ao criar backup"
    exit 1
fi

# Backup dos arquivos de mídia
log_info "Criando backup dos arquivos de mídia..."
if [ -d "/opt/bot/app/media" ] && [ "$(ls -A /opt/bot/app/media 2>/dev/null)" ]; then
    cd /opt/bot
    tar -czf "${BACKUP_DIR}/${MEDIA_BACKUP}" app/media/ 2>/dev/null
    
    if [ -f "${BACKUP_DIR}/${MEDIA_BACKUP}" ]; then
        MEDIA_SIZE=$(du -h "${BACKUP_DIR}/${MEDIA_BACKUP}" | cut -f1)
        log_success "Backup de mídia criado: ${MEDIA_BACKUP} (${MEDIA_SIZE})"
    fi
else
    log_info "Nenhum arquivo de mídia para backup"
fi

# Estatísticas do banco
log_info "Estatísticas do banco de dados:"
USER_COUNT=$(docker exec bot_postgres psql -U bot_user -d bot_db -t -c "SELECT COUNT(*) FROM auth_user;" 2>/dev/null | tr -d ' ')
CONVENIO_COUNT=$(docker exec bot_postgres psql -U bot_user -d bot_db -t -c "SELECT COUNT(*) FROM core_convenio;" 2>/dev/null | tr -d ' ')
CHUNK_COUNT=$(docker exec bot_postgres psql -U bot_user -d bot_db -t -c "SELECT COUNT(*) FROM core_knowledgechunk;" 2>/dev/null | tr -d ' ')
MESSAGE_COUNT=$(docker exec bot_postgres psql -U bot_user -d bot_db -t -c "SELECT COUNT(*) FROM core_chatmessage;" 2>/dev/null | tr -d ' ')

echo "  - Usuários: ${USER_COUNT}"
echo "  - Convênios: ${CONVENIO_COUNT}"
echo "  - Chunks: ${CHUNK_COUNT}"
echo "  - Mensagens: ${MESSAGE_COUNT}"

echo ""
log_success "Backup concluído!"
echo ""
echo "Arquivos salvos em:"
echo "  - ${BACKUP_DIR}/${BACKUP_FILE}"
if [ -f "${BACKUP_DIR}/${MEDIA_BACKUP}" ]; then
    echo "  - ${BACKUP_DIR}/${MEDIA_BACKUP}"
fi
echo ""

# Listar backups existentes
log_info "Backups existentes:"
ls -lh ${BACKUP_DIR}/bot_backup_*.sql 2>/dev/null | tail -5 | awk '{print "  - " $9 " (" $5 ")"}'
echo ""
