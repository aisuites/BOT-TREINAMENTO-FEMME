#!/bin/bash
#
# Script de Limpeza Docker - BOT FEMME INOVA
# Executa limpeza segura apenas da aplicação BOT
#
# Uso:
#   ./cleanup-docker.sh           # Execução normal
#   ./cleanup-docker.sh --dry-run # Teste sem executar
#   ./cleanup-docker.sh --verbose # Modo verboso
#

set -e

# Configurações
APP_NAME="bot"
LOG_FILE="/opt/bot/logs/docker-cleanup.log"
DATE=$(date '+%Y-%m-%d %H:%M:%S')

# Cores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Função de log
log() {
    echo -e "${GREEN}[${DATE}]${NC} $1" | tee -a "$LOG_FILE"
}

log_error() {
    echo -e "${RED}[${DATE}] ERROR:${NC} $1" | tee -a "$LOG_FILE"
}

log_warning() {
    echo -e "${YELLOW}[${DATE}] WARNING:${NC} $1" | tee -a "$LOG_FILE"
}

# Banner
echo "╔════════════════════════════════════════════════════╗"
echo "║   🧹 LIMPEZA DOCKER - BOT FEMME INOVA             ║"
echo "║   Data: ${DATE}                      ║"
echo "╚════════════════════════════════════════════════════╝"
echo ""

# Verificar se Docker está rodando
if ! docker info > /dev/null 2>&1; then
    log_error "Docker não está rodando!"
    exit 1
fi

log "✅ Docker está rodando"

# Verificar containers do BOT
BOT_CONTAINERS=$(docker ps --filter "name=bot_" --format "{{.Names}}" | wc -l)
log "📦 Containers BOT ativos: $BOT_CONTAINERS"

if [ "$BOT_CONTAINERS" -eq 0 ]; then
    log_warning "Nenhum container BOT ativo. Verifique se a aplicação está rodando."
fi

# Espaço antes da limpeza
SPACE_BEFORE=$(docker system df --format "{{.Size}}" | head -1)
log "💾 Espaço Docker antes: $SPACE_BEFORE"

echo ""
echo "─────────────────────────────────────────────────────"
echo "🗑️  INICIANDO LIMPEZA..."
echo "─────────────────────────────────────────────────────"
echo ""

# 1. Limpar build cache
log "1️⃣  Limpando build cache..."
if [ "$1" != "--dry-run" ]; then
    CACHE_REMOVED=$(docker builder prune -f 2>&1 | grep "Total:" || echo "0B")
    log "   ✓ Cache removido: $CACHE_REMOVED"
else
    log "   ℹ️  [DRY-RUN] Build cache seria removido"
fi

# 2. Limpar imagens órfãs (dangling)
log "2️⃣  Limpando imagens órfãs..."
DANGLING_COUNT=$(docker images -f "dangling=true" -q | wc -l)
if [ "$DANGLING_COUNT" -gt 0 ]; then
    if [ "$1" != "--dry-run" ]; then
        docker image prune -f > /dev/null 2>&1
        log "   ✓ Imagens órfãs removidas: $DANGLING_COUNT"
    else
        log "   ℹ️  [DRY-RUN] $DANGLING_COUNT imagens órfãs seriam removidas"
    fi
else
    log "   ✓ Nenhuma imagem órfã encontrada"
fi

# 3. Limpar imagens antigas do BOT (apenas as não utilizadas)
log "3️⃣  Verificando imagens antigas do BOT..."
BOT_IMAGES_OLD=$(docker images --filter "reference=bot-*" --format "{{.ID}}" | wc -l)
BOT_IMAGES_USED=$(docker ps -a --filter "ancestor=bot-bot_web" --format "{{.Image}}" | sort -u | wc -l)
BOT_IMAGES_UNUSED=$((BOT_IMAGES_OLD - BOT_IMAGES_USED))

if [ "$BOT_IMAGES_UNUSED" -gt 0 ]; then
    log "   ⚠️  Imagens BOT não utilizadas: $BOT_IMAGES_UNUSED"
    log "   ℹ️  Use 'docker image prune -a' manualmente para remover"
else
    log "   ✓ Todas as imagens BOT estão em uso"
fi

# 4. Limpar containers parados do BOT
log "4️⃣  Verificando containers parados do BOT..."
STOPPED_CONTAINERS=$(docker ps -a --filter "name=bot_" --filter "status=exited" --format "{{.Names}}" | wc -l)
if [ "$STOPPED_CONTAINERS" -gt 0 ]; then
    if [ "$1" != "--dry-run" ]; then
        docker ps -a --filter "name=bot_" --filter "status=exited" -q | xargs -r docker rm > /dev/null 2>&1
        log "   ✓ Containers parados removidos: $STOPPED_CONTAINERS"
    else
        log "   ℹ️  [DRY-RUN] $STOPPED_CONTAINERS containers parados seriam removidos"
    fi
else
    log "   ✓ Nenhum container parado encontrado"
fi

# 5. Verificar volumes órfãos (NÃO remove, apenas reporta)
log "5️⃣  Verificando volumes órfãos..."
ORPHAN_VOLUMES=$(docker volume ls -f dangling=true -q | wc -l)
if [ "$ORPHAN_VOLUMES" -gt 0 ]; then
    log_warning "   ⚠️  Volumes órfãos encontrados: $ORPHAN_VOLUMES"
    log "   ℹ️  Verifique manualmente com: docker volume ls -f dangling=true"
    log "   ⚠️  NÃO removemos volumes automaticamente (segurança)"
else
    log "   ✓ Nenhum volume órfão encontrado"
fi

# Espaço depois da limpeza
echo ""
echo "─────────────────────────────────────────────────────"
echo "📊 RESULTADO DA LIMPEZA"
echo "─────────────────────────────────────────────────────"
SPACE_AFTER=$(docker system df --format "{{.Size}}" | head -1)
log "💾 Espaço Docker depois: $SPACE_AFTER"

# Resumo
echo ""
echo "╔════════════════════════════════════════════════════╗"
echo "║   ✅ LIMPEZA CONCLUÍDA COM SUCESSO                 ║"
echo "╚════════════════════════════════════════════════════╝"
echo ""
log "📝 Log completo: $LOG_FILE"
echo ""

# Estatísticas finais
docker system df

exit 0
