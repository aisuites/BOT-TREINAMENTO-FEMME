#!/bin/bash
# =============================================================================
# BOT FEMME INOVA - SCRIPT DE MIGRAÇÃO DE DADOS
# =============================================================================
# Este script migra dados do servidor antigo para o novo servidor
# Uso: bash deploy_migrate.sh [servidor_origem]
# Data: 12/02/2026

set -e

# Cores
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m'

# Funções de log
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[✓]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[!]${NC} $1"
}

log_error() {
    echo -e "${RED}[✗]${NC} $1"
}

log_step() {
    echo ""
    echo -e "${CYAN}=========================================================================${NC}"
    echo -e "${CYAN}$1${NC}"
    echo -e "${CYAN}=========================================================================${NC}"
    echo ""
}

# Configurações
SOURCE_SERVER="${1}"
BACKUP_DIR="/opt/backups/bot"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="bot_backup_${TIMESTAMP}.sql"
MEDIA_BACKUP="bot_media_${TIMESTAMP}.tar.gz"

# Banner
clear
echo -e "${CYAN}"
cat << "EOF"
╔═══════════════════════════════════════════════════════════════════════╗
║                                                                       ║
║           BOT FEMME INOVA - MIGRAÇÃO DE DADOS                         ║
║                                                                       ║
╚═══════════════════════════════════════════════════════════════════════╝
EOF
echo -e "${NC}"

# Verificar se servidor origem foi fornecido
if [ -z "$SOURCE_SERVER" ]; then
    log_error "Servidor de origem não fornecido"
    echo ""
    echo "Uso: bash deploy_migrate.sh [servidor_origem]"
    echo "Exemplo: bash deploy_migrate.sh root@servidor-antigo.com"
    echo ""
    exit 1
fi

log_info "Servidor de origem: $SOURCE_SERVER"
log_info "Diretório de backup: $BACKUP_DIR"
echo ""

read -p "Deseja continuar com a migração? [S/n]: " -n 1 -r
echo
if [[ $REPLY =~ ^[Nn]$ ]]; then
    log_warning "Migração cancelada pelo usuário"
    exit 0
fi

# =============================================================================
# FASE 1: BACKUP DO SERVIDOR ORIGEM
# =============================================================================
log_step "FASE 1/4: BACKUP DO SERVIDOR ORIGEM"

log_info "Criando backup do banco de dados no servidor origem..."
ssh $SOURCE_SERVER "docker exec bot_postgres pg_dump -U bot_user -d bot_db --clean --if-exists" > "${BACKUP_DIR}/${BACKUP_FILE}"

if [ -f "${BACKUP_DIR}/${BACKUP_FILE}" ]; then
    BACKUP_SIZE=$(du -h "${BACKUP_DIR}/${BACKUP_FILE}" | cut -f1)
    log_success "Backup do banco criado: ${BACKUP_FILE} (${BACKUP_SIZE})"
else
    log_error "Erro ao criar backup do banco"
    exit 1
fi

log_info "Criando backup dos arquivos de mídia no servidor origem..."
ssh $SOURCE_SERVER "cd /opt/bot && tar -czf /tmp/${MEDIA_BACKUP} app/media/" 2>/dev/null || true

log_info "Baixando backup de mídia..."
scp $SOURCE_SERVER:/tmp/${MEDIA_BACKUP} ${BACKUP_DIR}/ 2>/dev/null || log_warning "Nenhum arquivo de mídia encontrado (normal em instalação nova)"

if [ -f "${BACKUP_DIR}/${MEDIA_BACKUP}" ]; then
    MEDIA_SIZE=$(du -h "${BACKUP_DIR}/${MEDIA_BACKUP}" | cut -f1)
    log_success "Backup de mídia criado: ${MEDIA_BACKUP} (${MEDIA_SIZE})"
else
    log_warning "Sem arquivos de mídia para migrar"
fi

log_success "FASE 1 CONCLUÍDA: Backups criados"

# =============================================================================
# FASE 2: VALIDAR SERVIDOR DESTINO
# =============================================================================
log_step "FASE 2/4: VALIDAR SERVIDOR DESTINO"

log_info "Verificando se aplicação está rodando..."
if ! docker ps | grep -q bot_web; then
    log_error "Aplicação BOT não está rodando no servidor destino"
    log_info "Execute primeiro: cd /opt/bot && docker compose up -d"
    exit 1
fi
log_success "Aplicação está rodando"

log_info "Verificando se PostgreSQL está acessível..."
if ! docker exec bot_postgres pg_isready -U bot_user &>/dev/null; then
    log_error "PostgreSQL não está acessível"
    exit 1
fi
log_success "PostgreSQL está acessível"

log_success "FASE 2 CONCLUÍDA: Servidor destino validado"

# =============================================================================
# FASE 3: RESTAURAR DADOS
# =============================================================================
log_step "FASE 3/4: RESTAURAR DADOS NO SERVIDOR DESTINO"

echo ""
log_warning "ATENÇÃO: Esta operação vai SUBSTITUIR todos os dados atuais!"
log_warning "Certifique-se de ter um backup se necessário."
echo ""
read -p "Deseja continuar com a restauração? [S/n]: " -n 1 -r
echo
if [[ $REPLY =~ ^[Nn]$ ]]; then
    log_warning "Restauração cancelada pelo usuário"
    exit 0
fi

log_info "Parando aplicação..."
docker compose stop bot_web bot_celery
log_success "Aplicação parada"

log_info "Restaurando banco de dados..."
cat "${BACKUP_DIR}/${BACKUP_FILE}" | docker exec -i bot_postgres psql -U bot_user -d bot_db

if [ $? -eq 0 ]; then
    log_success "Banco de dados restaurado com sucesso"
else
    log_error "Erro ao restaurar banco de dados"
    log_info "Iniciando aplicação novamente..."
    docker compose start bot_web bot_celery
    exit 1
fi

if [ -f "${BACKUP_DIR}/${MEDIA_BACKUP}" ]; then
    log_info "Restaurando arquivos de mídia..."
    tar -xzf "${BACKUP_DIR}/${MEDIA_BACKUP}" -C /opt/bot/
    log_success "Arquivos de mídia restaurados"
fi

log_info "Iniciando aplicação..."
docker compose start bot_web bot_celery
sleep 10
log_success "Aplicação iniciada"

log_success "FASE 3 CONCLUÍDA: Dados restaurados"

# =============================================================================
# FASE 4: VALIDAÇÃO
# =============================================================================
log_step "FASE 4/4: VALIDAÇÃO DA MIGRAÇÃO"

log_info "Aguardando aplicação inicializar (30 segundos)..."
sleep 30

log_info "Verificando containers..."
if docker ps | grep -q bot_web && docker ps | grep -q bot_postgres; then
    log_success "Containers estão rodando"
else
    log_error "Containers não estão rodando corretamente"
    exit 1
fi

log_info "Testando health endpoint..."
if curl -sf http://localhost:8000/health/ > /dev/null; then
    log_success "Health endpoint OK"
else
    log_warning "Health endpoint não respondeu (pode estar iniciando)"
fi

log_info "Verificando dados no banco..."
USER_COUNT=$(docker exec bot_postgres psql -U bot_user -d bot_db -t -c "SELECT COUNT(*) FROM auth_user;" 2>/dev/null | tr -d ' ')
if [ -n "$USER_COUNT" ] && [ "$USER_COUNT" -gt 0 ]; then
    log_success "Banco contém $USER_COUNT usuários"
else
    log_warning "Banco parece estar vazio"
fi

CONVENIO_COUNT=$(docker exec bot_postgres psql -U bot_user -d bot_db -t -c "SELECT COUNT(*) FROM core_convenio;" 2>/dev/null | tr -d ' ')
if [ -n "$CONVENIO_COUNT" ] && [ "$CONVENIO_COUNT" -gt 0 ]; then
    log_success "Banco contém $CONVENIO_COUNT convênios"
fi

CHUNK_COUNT=$(docker exec bot_postgres psql -U bot_user -d bot_db -t -c "SELECT COUNT(*) FROM core_knowledgechunk;" 2>/dev/null | tr -d ' ')
if [ -n "$CHUNK_COUNT" ] && [ "$CHUNK_COUNT" -gt 0 ]; then
    log_success "Banco contém $CHUNK_COUNT chunks de conhecimento"
fi

MESSAGE_COUNT=$(docker exec bot_postgres psql -U bot_user -d bot_db -t -c "SELECT COUNT(*) FROM core_chatmessage;" 2>/dev/null | tr -d ' ')
if [ -n "$MESSAGE_COUNT" ] && [ "$MESSAGE_COUNT" -gt 0 ]; then
    log_success "Banco contém $MESSAGE_COUNT mensagens de chat"
fi

log_success "FASE 4 CONCLUÍDA: Validação OK"

# =============================================================================
# RESUMO FINAL
# =============================================================================
echo ""
echo -e "${CYAN}=========================================================================${NC}"
echo -e "${GREEN}✓ MIGRAÇÃO CONCLUÍDA COM SUCESSO!${NC}"
echo -e "${CYAN}=========================================================================${NC}"
echo ""
echo -e "${YELLOW}📊 RESUMO DA MIGRAÇÃO:${NC}"
echo ""
echo "  📁 Backup do banco: ${BACKUP_FILE} (${BACKUP_SIZE})"
if [ -f "${BACKUP_DIR}/${MEDIA_BACKUP}" ]; then
    echo "  📁 Backup de mídia: ${MEDIA_BACKUP} (${MEDIA_SIZE})"
fi
echo ""
echo "  👥 Usuários migrados: ${USER_COUNT}"
echo "  🏥 Convênios migrados: ${CONVENIO_COUNT}"
echo "  📚 Chunks migrados: ${CHUNK_COUNT}"
echo "  💬 Mensagens migradas: ${MESSAGE_COUNT}"
echo ""
echo -e "${YELLOW}🔧 PRÓXIMOS PASSOS:${NC}"
echo ""
echo "  1. Testar login no admin: https://seu-dominio.com/admin/"
echo "  2. Verificar se convênios e áreas estão corretos"
echo "  3. Testar chat com assistente"
echo "  4. Verificar métricas: https://seu-dominio.com/metricas/"
echo "  5. (Opcional) Limpar backups antigos: rm ${BACKUP_DIR}/bot_backup_*"
echo ""
echo -e "${YELLOW}📚 BACKUPS SALVOS EM:${NC}"
echo ""
echo "  ${BACKUP_DIR}/${BACKUP_FILE}"
if [ -f "${BACKUP_DIR}/${MEDIA_BACKUP}" ]; then
    echo "  ${BACKUP_DIR}/${MEDIA_BACKUP}"
fi
echo ""
echo -e "${YELLOW}⚠️  IMPORTANTE:${NC}"
echo ""
echo "  - Backups foram mantidos em ${BACKUP_DIR}/"
echo "  - Guarde os backups em local seguro"
echo "  - Teste todas as funcionalidades antes de deletar servidor antigo"
echo ""
echo -e "${CYAN}=========================================================================${NC}"
echo ""

log_success "Migração finalizada! 🎉"
