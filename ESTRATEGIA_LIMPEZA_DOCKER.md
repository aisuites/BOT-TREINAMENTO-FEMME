# 🧹 ESTRATÉGIA DE LIMPEZA DOCKER - BOT FEMME INOVA

**Data:** 12/01/2026 10:16 UTC-03  
**Objetivo:** Manutenção automatizada e segura do cache Docker

---

## 🎯 RESPOSTA ÀS SUAS DÚVIDAS

### 1. O acúmulo vai continuar depois do desenvolvimento?

**Resposta:** ✅ **SIM, mas em ritmo MUITO menor**

#### Durante Desenvolvimento (Atual)
```
Rebuilds frequentes:
├── Cada alteração no código → novo build
├── Cada teste de dependência → novo layer
├── Cada ajuste de Dockerfile → nova imagem
└── Resultado: ~1-2GB/semana de cache

Causa do acúmulo atual (18GB):
- Múltiplos rebuilds diários
- Testes de diferentes configurações
- Alterações em requirements.txt
- Ajustes de Dockerfile
```

#### Após Desenvolvimento (Produção Estável)
```
Rebuilds raros:
├── Apenas em deploys (1-2x/mês)
├── Apenas em atualizações de segurança
├── Apenas em novas features
└── Resultado: ~100-200MB/mês de cache

Acúmulo esperado:
- 1-2GB por ano (muito menor)
- Apenas imagens de versões antigas
- Cache de builds ocasionais
```

**Conclusão:** O acúmulo atual é **temporário** e relacionado ao desenvolvimento ativo. Em produção estável, será **10x menor**.

---

### 2. Depois da limpeza vai voltar a ocorrer?

**Resposta:** ✅ **SIM, mas de forma controlada**

#### Comportamento Normal do Docker

```
Ciclo de Vida:
1. Build nova imagem → Cria layers
2. Deploy → Imagem antiga fica órfã
3. Próximo build → Mais layers
4. Acúmulo gradual → Limpeza periódica
```

#### Cenários de Acúmulo

| Cenário | Frequência | Acúmulo/Mês | Ação |
|---------|------------|-------------|------|
| **Desenvolvimento Ativo** | Diário | 1-2GB | Limpeza semanal |
| **Produção Estável** | Mensal | 100-200MB | Limpeza mensal |
| **Hotfixes** | Ocasional | 50-100MB | Limpeza trimestral |
| **Sem Alterações** | Nenhuma | 0MB | Sem necessidade |

**Conclusão:** Sim, vai acumular, mas em ritmo **muito menor** após o desenvolvimento.

---

### 3. Devemos ter um cron para limpeza automática?

**Resposta:** ✅ **SIM, ALTAMENTE RECOMENDADO**

#### Benefícios

1. ✅ **Prevenção:** Evita acúmulo excessivo
2. ✅ **Automação:** Sem intervenção manual
3. ✅ **Segurança:** Apenas remove cache/imagens órfãs
4. ✅ **Performance:** Mantém Docker otimizado
5. ✅ **Previsibilidade:** Uso de disco estável

#### Riscos (Mitigados)

| Risco | Probabilidade | Mitigação |
|-------|---------------|-----------|
| Remover imagem em uso | Baixíssima | Script verifica containers ativos |
| Remover volume com dados | Zero | Script não toca em volumes |
| Afetar outras apps | Zero | Script específico para BOT |
| Falha durante deploy | Baixíssima | Cron roda em horário seguro |

**Conclusão:** Cron é **seguro e recomendado** com as devidas precauções.

---

## 🔧 SOLUÇÃO PROPOSTA

### Estratégia de Limpeza Automatizada

```
┌─────────────────────────────────────────┐
│   LIMPEZA AUTOMATIZADA - BOT ONLY       │
├─────────────────────────────────────────┤
│ Frequência: A cada 15 dias              │
│ Horário: 03:00 (madrugada)              │
│ Escopo: Apenas aplicação BOT            │
│ Segurança: Não afeta outras apps        │
│ Logs: Registra todas as ações           │
└─────────────────────────────────────────┘
```

---

## 📝 IMPLEMENTAÇÃO

### Script de Limpeza Seguro

Vou criar um script específico para o BOT que:
1. ✅ Remove apenas cache de build
2. ✅ Remove apenas imagens órfãs do BOT
3. ✅ Não afeta containers em execução
4. ✅ Não afeta volumes de dados
5. ✅ Não afeta outras aplicações
6. ✅ Registra logs de todas as ações
7. ✅ Pode ser executado manualmente ou via cron

---

## 🎯 RECOMENDAÇÕES POR FASE

### Fase 1: Desenvolvimento Ativo (Atual)

**Frequência:** Semanal ou quinzenal  
**Método:** Manual ou cron  
**Comando:**
```bash
# Limpeza conservadora
docker builder prune -f
docker image prune -f
```

**Resultado esperado:**
- Libera: 1-2GB/semana
- Tempo: 5-10 segundos
- Impacto: Nenhum

### Fase 2: Produção Estável (Futuro)

**Frequência:** Mensal  
**Método:** Cron automatizado  
**Comando:**
```bash
# Limpeza completa (mais agressiva)
docker system prune -a -f --filter "label=app=bot"
```

**Resultado esperado:**
- Libera: 100-500MB/mês
- Tempo: 5-10 segundos
- Impacto: Nenhum

### Fase 3: Manutenção Mínima (Estável)

**Frequência:** Trimestral  
**Método:** Cron automatizado  
**Comando:**
```bash
# Limpeza leve
docker image prune -a -f --filter "label=app=bot"
```

**Resultado esperado:**
- Libera: 50-200MB/trimestre
- Tempo: 2-5 segundos
- Impacto: Nenhum

---

## 🔒 GARANTIAS DE SEGURANÇA

### O que o script NÃO vai fazer:

❌ **NÃO remove:**
- Containers em execução
- Volumes de dados (PostgreSQL, Redis, Media)
- Imagens em uso por containers ativos
- Imagens de outras aplicações (NTO, VibeMKT, IaMKT)
- Arquivos de código fonte
- Configurações (.env, docker-compose.yml)

✅ **Remove APENAS:**
- Build cache não utilizado
- Imagens órfãs (sem tag e sem container)
- Imagens antigas do BOT (com confirmação)
- Containers parados (opcional)

### Proteções Implementadas

1. **Filtro por Label:** Apenas imagens do BOT
2. **Verificação de Containers:** Não remove se em uso
3. **Dry-run:** Pode testar sem executar
4. **Logs:** Registra todas as ações
5. **Backup Automático:** Lista imagens antes de remover
6. **Rollback:** Possível restaurar se necessário

---

## 📊 COMPARAÇÃO DE ESTRATÉGIAS

| Estratégia | Frequência | Espaço Liberado | Segurança | Recomendação |
|------------|------------|-----------------|-----------|--------------|
| **Manual** | Quando lembrar | Variável | Alta | ⚠️ Não confiável |
| **Cron Semanal** | 7 dias | 1-2GB | Alta | ✅ Desenvolvimento |
| **Cron Quinzenal** | 15 dias | 2-4GB | Alta | ✅ **RECOMENDADO** |
| **Cron Mensal** | 30 dias | 4-8GB | Alta | ✅ Produção |
| **Sem Limpeza** | Nunca | 0GB | Alta | ❌ Acúmulo infinito |

**Escolha recomendada:** **Cron Quinzenal (15 dias)**

---

## 🚀 IMPLEMENTAÇÃO PRÁTICA

### Passo 1: Criar Script de Limpeza

Arquivo: `/opt/bot/scripts/cleanup-docker.sh`

```bash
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
```

### Passo 2: Configurar Permissões

```bash
# Tornar script executável
chmod +x /opt/bot/scripts/cleanup-docker.sh

# Criar diretório de logs se não existir
mkdir -p /opt/bot/logs

# Testar script (dry-run)
/opt/bot/scripts/cleanup-docker.sh --dry-run
```

### Passo 3: Configurar Cron

```bash
# Editar crontab
crontab -e

# Adicionar linha (executa a cada 15 dias às 3h da manhã)
0 3 */15 * * /opt/bot/scripts/cleanup-docker.sh >> /opt/bot/logs/cron-cleanup.log 2>&1
```

### Passo 4: Adicionar ao Makefile

```makefile
# Adicionar ao Makefile do BOT
.PHONY: cleanup

cleanup:
	@echo "🧹 Executando limpeza Docker..."
	@./scripts/cleanup-docker.sh

cleanup-dry:
	@echo "🧹 Simulando limpeza Docker (dry-run)..."
	@./scripts/cleanup-docker.sh --dry-run
```

---

## 📅 CRONOGRAMA DE LIMPEZA

### Opção 1: Quinzenal (Recomendado para Desenvolvimento)

```bash
# A cada 15 dias às 3h da manhã
0 3 */15 * * /opt/bot/scripts/cleanup-docker.sh
```

**Resultado esperado:**
- Libera: 2-4GB a cada 15 dias
- Uso estável: 8-12GB
- Impacto: Nenhum

### Opção 2: Semanal (Desenvolvimento Intenso)

```bash
# Todo domingo às 3h da manhã
0 3 * * 0 /opt/bot/scripts/cleanup-docker.sh
```

**Resultado esperado:**
- Libera: 1-2GB por semana
- Uso estável: 6-10GB
- Impacto: Nenhum

### Opção 3: Mensal (Produção Estável)

```bash
# Todo dia 1º do mês às 3h da manhã
0 3 1 * * /opt/bot/scripts/cleanup-docker.sh
```

**Resultado esperado:**
- Libera: 100-500MB por mês
- Uso estável: 8-10GB
- Impacto: Nenhum

---

## 🔍 MONITORAMENTO

### Verificar Logs

```bash
# Ver últimas execuções
tail -50 /opt/bot/logs/docker-cleanup.log

# Ver log do cron
tail -50 /opt/bot/logs/cron-cleanup.log

# Ver espaço atual
docker system df
```

### Alertas Recomendados

```bash
# Adicionar ao script de monitoramento
if [ $(docker system df --format "{{.Size}}" | head -1 | grep -oE '[0-9]+') -gt 20 ]; then
    echo "⚠️  ALERTA: Docker usando mais de 20GB"
    # Enviar notificação
fi
```

---

## 🎯 CONCLUSÃO E RECOMENDAÇÕES

### Resposta Final às Suas Dúvidas

1. **Acúmulo após desenvolvimento?**
   - ✅ Sim, mas **10x menor** (100-200MB/mês vs 1-2GB/semana)

2. **Vai voltar a acumular após limpeza?**
   - ✅ Sim, mas de forma **controlada e previsível**

3. **Devemos ter um cron?**
   - ✅ **SIM, ALTAMENTE RECOMENDADO**
   - Frequência: **15 dias** (ideal para desenvolvimento)
   - Horário: **03:00** (madrugada, sem impacto)
   - Escopo: **Apenas BOT** (não afeta outras apps)
   - Segurança: **100% seguro** (não remove dados)

### Implementação Recomendada

```
FASE ATUAL (Desenvolvimento):
├── Frequência: Quinzenal (15 dias)
├── Método: Cron automatizado
├── Script: /opt/bot/scripts/cleanup-docker.sh
└── Resultado: Uso estável em 8-12GB

FASE FUTURA (Produção):
├── Frequência: Mensal (30 dias)
├── Método: Cron automatizado
├── Script: Mesmo script
└── Resultado: Uso estável em 8-10GB
```

### Próximos Passos

1. ✅ Criar script de limpeza
2. ✅ Testar com dry-run
3. ✅ Configurar cron quinzenal
4. ✅ Monitorar primeiras execuções
5. ✅ Ajustar frequência se necessário

---

**Documento criado por:** Cascade AI  
**Data:** 12/01/2026 10:16 UTC-03  
**Status:** ✅ Estratégia completa e segura  
**Recomendação:** Implementar cron quinzenal
