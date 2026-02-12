# GUIA DE MIGRAÇÃO DE DADOS - BOT FEMME INOVA

**Data:** 12/02/2026  
**Versão:** 1.0

---

## 📋 ÍNDICE

1. [Visão Geral](#visão-geral)
2. [Pré-requisitos](#pré-requisitos)
3. [Método 1: Migração Automática](#método-1-migração-automática-recomendado)
4. [Método 2: Migração Manual](#método-2-migração-manual)
5. [Validação Pós-Migração](#validação-pós-migração)
6. [Troubleshooting](#troubleshooting)

---

## 🎯 VISÃO GERAL

Este guia explica como migrar dados do servidor atual para um novo servidor, incluindo:

- ✅ Banco de dados PostgreSQL completo
- ✅ Arquivos de mídia (uploads)
- ✅ Usuários e permissões
- ✅ Convênios e áreas
- ✅ Base de conhecimento (chunks)
- ✅ Histórico de conversas
- ✅ Métricas

---

## 💻 PRÉ-REQUISITOS

### No Servidor Atual (Origem)

- ✅ Aplicação BOT rodando
- ✅ Acesso SSH configurado
- ✅ Docker instalado e containers ativos

### No Servidor Novo (Destino)

- ✅ Deploy completo realizado (ver [DEPLOY_NOVO_SERVIDOR.md](DEPLOY_NOVO_SERVIDOR.md))
- ✅ Aplicação BOT rodando
- ✅ Migrations aplicadas
- ✅ Acesso SSH do servidor atual para o novo

### Informações Necessárias

- IP ou hostname do servidor atual
- IP ou hostname do servidor novo (187.77.38.140)
- Credenciais SSH (root ou sudo)

---

## 🚀 MÉTODO 1: MIGRAÇÃO AUTOMÁTICA (RECOMENDADO)

### Passo 1: Conectar ao Servidor Novo

```bash
ssh root@187.77.38.140
```

### Passo 2: Executar Script de Migração

```bash
cd /opt/bot
bash scripts/deploy_migrate.sh root@servidor-atual.com
```

**Substitua `servidor-atual.com` pelo IP ou hostname do servidor atual.**

### O que o script faz:

1. **Backup no servidor origem:**
   - Cria dump do PostgreSQL
   - Compacta arquivos de mídia
   - Baixa backups para o servidor novo

2. **Validação do servidor destino:**
   - Verifica se containers estão rodando
   - Testa conectividade com PostgreSQL

3. **Restauração dos dados:**
   - Para aplicação temporariamente
   - Restaura banco de dados
   - Restaura arquivos de mídia
   - Reinicia aplicação

4. **Validação pós-migração:**
   - Verifica containers
   - Testa health endpoint
   - Conta registros migrados

### Tempo Estimado

- **Banco pequeno (<100MB):** 5-10 minutos
- **Banco médio (100MB-1GB):** 10-30 minutos
- **Banco grande (>1GB):** 30+ minutos

---

## 🔧 MÉTODO 2: MIGRAÇÃO MANUAL

### Passo 1: Criar Backup no Servidor Atual

```bash
# Conectar ao servidor atual
ssh root@servidor-atual.com

# Criar backup do banco
cd /opt/bot
bash scripts/backup_database.sh

# Ou manualmente:
docker exec bot_postgres pg_dump -U bot_user -d bot_db --clean --if-exists > /opt/backups/bot/backup.sql

# Backup de mídia
tar -czf /opt/backups/bot/media.tar.gz app/media/
```

### Passo 2: Transferir Backups para Servidor Novo

```bash
# Do servidor atual para o novo
scp /opt/backups/bot/backup.sql root@187.77.38.140:/opt/backups/bot/
scp /opt/backups/bot/media.tar.gz root@187.77.38.140:/opt/backups/bot/
```

### Passo 3: Restaurar no Servidor Novo

```bash
# Conectar ao servidor novo
ssh root@187.77.38.140

# Ir para diretório da aplicação
cd /opt/bot

# Parar aplicação
docker compose stop bot_web bot_celery

# Restaurar banco de dados
cat /opt/backups/bot/backup.sql | docker exec -i bot_postgres psql -U bot_user -d bot_db

# Restaurar mídia
tar -xzf /opt/backups/bot/media.tar.gz -C /opt/bot/

# Reiniciar aplicação
docker compose start bot_web bot_celery
```

### Passo 4: Validar

```bash
# Aguardar 30 segundos
sleep 30

# Testar health
curl http://localhost:8000/health/

# Verificar dados
docker exec bot_postgres psql -U bot_user -d bot_db -c "SELECT COUNT(*) FROM auth_user;"
docker exec bot_postgres psql -U bot_user -d bot_db -c "SELECT COUNT(*) FROM core_convenio;"
docker exec bot_postgres psql -U bot_user -d bot_db -c "SELECT COUNT(*) FROM core_knowledgechunk;"
```

---

## ✅ VALIDAÇÃO PÓS-MIGRAÇÃO

### 1. Verificar Containers

```bash
docker ps | grep bot
```

Todos os 4 containers devem estar `Up`.

### 2. Testar Login Admin

```
https://seu-dominio.com/admin/
```

Faça login com as credenciais do servidor antigo.

### 3. Verificar Dados Migrados

No admin, verifique:
- ✅ Usuários estão presentes
- ✅ Convênios estão corretos
- ✅ Áreas estão corretas
- ✅ Chunks de conhecimento estão presentes
- ✅ Vídeos estão configurados

### 4. Testar Chat

1. Acesse a aplicação
2. Selecione área e convênio
3. Faça uma pergunta
4. Verifique se o assistente responde corretamente

### 5. Verificar Métricas

```
https://seu-dominio.com/metricas/
```

Verifique se as métricas antigas foram migradas.

### 6. Executar Validação Completa

```bash
cd /opt/bot
bash scripts/deploy_validate.sh seu-dominio.com
```

---

## 🔍 TROUBLESHOOTING

### Erro: "Container bot_postgres não está rodando"

**Solução:**
```bash
cd /opt/bot
docker compose up -d
sleep 30
```

### Erro: "Permissão negada ao restaurar banco"

**Solução:**
```bash
# Verificar se usuário está correto
docker exec bot_postgres psql -U bot_user -d bot_db -c "SELECT version();"

# Se necessário, recriar banco
docker compose down
docker volume rm bot_postgres_data
docker compose up -d
sleep 30
docker exec bot_web python manage.py migrate
```

### Erro: "Arquivos de mídia não aparecem"

**Solução:**
```bash
# Verificar permissões
ls -la /opt/bot/app/media/

# Ajustar permissões se necessário
sudo chown -R 1000:1000 /opt/bot/app/media/
docker compose restart bot_web
```

### Erro: "Backup muito grande, demora muito"

**Solução:**
```bash
# Comprimir backup
gzip /opt/backups/bot/backup.sql

# Transferir comprimido
scp /opt/backups/bot/backup.sql.gz root@187.77.38.140:/opt/backups/bot/

# Descomprimir e restaurar
ssh root@187.77.38.140
gunzip /opt/backups/bot/backup.sql.gz
cat /opt/backups/bot/backup.sql | docker exec -i bot_postgres psql -U bot_user -d bot_db
```

### Erro: "Embeddings não funcionam após migração"

**Solução:**
```bash
# Verificar se extensão pgvector está instalada
docker exec bot_postgres psql -U bot_user -d bot_db -c "SELECT * FROM pg_extension WHERE extname='vector';"

# Se não estiver, instalar
docker exec bot_postgres psql -U bot_user -d bot_db -c "CREATE EXTENSION IF NOT EXISTS vector;"
```

### Erro: "Métricas zeradas após migração"

**Causa:** Métricas são calculadas a partir das mensagens do bot, não do usuário.

**Solução:** As métricas devem estar corretas se as mensagens foram migradas. Aguarde alguns minutos e recarregue a página.

---

## 📊 CHECKLIST DE MIGRAÇÃO

Antes de desligar o servidor antigo, verifique:

- [ ] Todos os usuários conseguem fazer login
- [ ] Convênios e áreas estão corretos
- [ ] Base de conhecimento está completa
- [ ] Chat funciona corretamente
- [ ] Métricas estão sendo exibidas
- [ ] Arquivos de mídia (vídeos, imagens) carregam
- [ ] SSL está funcionando
- [ ] Backups foram salvos em local seguro
- [ ] DNS aponta para o novo servidor
- [ ] Servidor antigo foi testado por 24-48h

---

## 🔐 SEGURANÇA

### Backups

Os backups contêm dados sensíveis:
- Senhas de usuários (hash)
- Histórico de conversas
- Informações de convênios

**Recomendações:**
- Armazene backups em local seguro
- Criptografe backups se necessário
- Delete backups antigos após confirmação
- Não compartilhe backups por canais inseguros

### Limpeza Pós-Migração

Após confirmar que tudo funciona:

```bash
# No servidor novo, limpar backups antigos (opcional)
rm /opt/backups/bot/bot_backup_*.sql
rm /opt/backups/bot/bot_media_*.tar.gz

# No servidor antigo, fazer backup final antes de desligar
ssh root@servidor-antigo.com
cd /opt/bot
bash scripts/backup_database.sh
# Baixar backup final para local seguro
```

---

## 📚 COMANDOS ÚTEIS

### Listar Backups

```bash
ls -lh /opt/backups/bot/
```

### Ver Tamanho do Banco

```bash
docker exec bot_postgres psql -U bot_user -d bot_db -c "SELECT pg_size_pretty(pg_database_size('bot_db'));"
```

### Contar Registros

```bash
# Usuários
docker exec bot_postgres psql -U bot_user -d bot_db -c "SELECT COUNT(*) FROM auth_user;"

# Convênios
docker exec bot_postgres psql -U bot_user -d bot_db -c "SELECT COUNT(*) FROM core_convenio;"

# Chunks
docker exec bot_postgres psql -U bot_user -d bot_db -c "SELECT COUNT(*) FROM core_knowledgechunk;"

# Mensagens
docker exec bot_postgres psql -U bot_user -d bot_db -c "SELECT COUNT(*) FROM core_chatmessage;"
```

### Backup Rápido

```bash
cd /opt/bot
bash scripts/backup_database.sh
```

---

## 🆘 SUPORTE

Para problemas durante a migração:

1. Verifique os logs: `docker compose logs -f`
2. Execute validação: `bash scripts/deploy_validate.sh`
3. Consulte [DEPLOY_NOVO_SERVIDOR.md](DEPLOY_NOVO_SERVIDOR.md)
4. Entre em contato com a equipe de desenvolvimento

---

**Última atualização:** 12/02/2026
