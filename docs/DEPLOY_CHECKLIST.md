# 🚀 CHECKLIST DE DEPLOY - BOT FEMME INTEGRA

## ✅ PRÉ-REQUISITOS

### 1. Variáveis de Ambiente

Adicione no `.env.development` (ou `.env.production`):

```bash
# OPENAI API KEY (OBRIGATÓRIO)
OPENAI_API_KEY=sk-proj-your-actual-api-key-here
```

**Onde obter:** https://platform.openai.com/api-keys

### 2. Banco de Dados

Certifique-se que o PostgreSQL tem a extensão **pgvector** instalada:

```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

### 3. Fixtures Carregadas

```bash
docker compose exec bot_web python manage.py loaddata initial_data
```

Isso carrega:
- 1 SystemPromptTemplate
- 20 Áreas
- 14 ChunkTemplates  
- 5 FAQs padrão

---

## 🔧 SETUP INICIAL

### 1. Coletar Arquivos Estáticos

```bash
docker compose exec bot_web python manage.py collectstatic --noinput
```

### 2. Aplicar Migrações

```bash
docker compose exec bot_web python manage.py migrate
```

### 3. Criar Superusuário

```bash
docker compose exec bot_web python manage.py createsuperuser
```

### 4. Gerar Embeddings dos Chunks

```bash
docker compose exec bot_web python manage.py generate_embeddings
```

---

## 📋 CONFIGURAR CONVÊNIOS

### 1. Acessar Django Admin

https://bot-femmeintegra.aisuites.com.br/admin/

### 2. Criar Convênios

Para cada convênio:
1. **Criar registro** em "Convênios"
2. **Preencher dados básicos** (nome, código, descrição)
3. **Criar 14 chunks padrão** (ação no admin)
4. **Preencher conteúdo** de cada chunk
5. **Gerar embeddings** (automático ao salvar ou via comando)

### 3. Criar FAQs

Para cada convênio:
1. Acessar "FAQs"
2. Criar perguntas frequentes
3. Associar ao convênio
4. Definir ordem de exibição

---

## 🧪 TESTAR FUNCIONALIDADES

### 1. Login
- ✅ Acessar https://bot-femmeintegra.aisuites.com.br/
- ✅ Fazer login com credenciais
- ✅ Verificar redirecionamento para dashboard

### 2. Dashboard
- ✅ Selecionar área (opcional)
- ✅ Selecionar convênio
- ✅ Clicar em "Ver perguntas frequentes"
- ✅ Verificar carregamento de FAQs

### 3. Chat com IA
- ✅ Selecionar convênio
- ✅ Clicar em "Perguntar ao assistente"
- ✅ Enviar mensagem de teste
- ✅ Verificar resposta do GPT
- ✅ Verificar contexto RAG (chunks similares)

### 4. Páginas Novas
- ✅ Acessar "Planos Ativos"
- ✅ Acessar "Campanhas Ativas"
- ✅ Acessar "Vídeos Treinamento"
- ✅ Acessar "Tabela Exames Ginecológicos"

---

## 🔍 VERIFICAR LOGS

```bash
# Logs do Django
docker compose logs -f bot_web

# Logs do Celery (se houver)
docker compose logs -f bot_celery
```

---

## ⚠️ TROUBLESHOOTING

### Erro: "OPENAI_API_KEY não configurada"
**Solução:** Adicionar `OPENAI_API_KEY` no `.env.development`

### Erro: "relation 'vector' does not exist"
**Solução:** Instalar extensão pgvector no PostgreSQL
```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

### Chat não responde
**Verificar:**
1. ✅ OPENAI_API_KEY configurada
2. ✅ Convênio tem chunks com embeddings
3. ✅ Chunks estão ativos
4. ✅ Logs do Django para erros

### FAQs não carregam
**Verificar:**
1. ✅ FAQs estão associadas ao convênio correto
2. ✅ FAQs estão marcadas como ativas
3. ✅ URL `/faq/data/` está acessível

---

## 📊 MONITORAMENTO

### Métricas de Chat

Acessar Django Admin → Chat Metrics para ver:
- Latência por mensagem
- Custos (USD)
- Tokens utilizados
- Chunks recuperados
- Similaridade média

### Logs de Embedding

```bash
docker compose exec bot_web python manage.py shell
```

```python
from apps.core.models import KnowledgeChunk

# Ver chunks sem embedding
chunks_sem_embedding = KnowledgeChunk.objects.filter(
    active=True,
    embedding__isnull=True
)
print(f"Chunks sem embedding: {chunks_sem_embedding.count()}")

# Ver chunks com embedding
chunks_com_embedding = KnowledgeChunk.objects.filter(
    active=True,
    embedding__isnull=False
)
print(f"Chunks com embedding: {chunks_com_embedding.count()}")
```

---

## 🎯 PRÓXIMOS PASSOS

### 1. Configurar Embeds (IMPORTANTE)

Editar templates e substituir placeholders:

**Planos Ativos:**
- Arquivo: `/app/templates/core/planos_ativos.html`
- Substituir: `YOUR_SHEET_ID` pelo ID real do Google Sheets

**Campanhas Ativas:**
- Arquivo: `/app/templates/core/campanhas.html`
- Substituir: `YOUR_SHEET_ID` pelo ID real do Google Sheets

**Vídeos Treinamento:**
- Arquivo: `/app/templates/core/videos.html`
- Substituir: `VIDEO_ID_1`, `VIDEO_ID_2`, etc. pelos IDs reais do YouTube

**Tabela Exames:**
- Arquivo: `/app/templates/core/tabela_exames.html`
- Substituir: `YOUR_SHEET_ID` pelo ID real do Google Sheets

### 2. Adicionar Logo FEMME

Adicionar arquivo em: `/app/static/img/favicon.svg`

### 3. Configurar Notificações (Futuro)

O sistema já está preparado. Para ativar:
1. Descomentar código em `templates/components/header.html`
2. Criar model `Notification`
3. Implementar lógica de notificações

---

## 📝 COMANDOS ÚTEIS

```bash
# Reiniciar aplicação
docker compose restart bot_web

# Ver logs em tempo real
docker compose logs -f bot_web

# Acessar shell Django
docker compose exec bot_web python manage.py shell

# Gerar embeddings manualmente
docker compose exec bot_web python manage.py generate_embeddings

# Auditoria de código
docker compose exec bot_web python manage.py audit_code

# Backup do banco
docker compose exec -T bot_postgres pg_dump -U bot_user bot_db > backup_$(date +%Y%m%d).sql
```

---

## ✅ CHECKLIST FINAL

- [ ] OPENAI_API_KEY configurada
- [ ] pgvector instalado no PostgreSQL
- [ ] Migrações aplicadas
- [ ] Fixtures carregadas
- [ ] Superusuário criado
- [ ] Arquivos estáticos coletados
- [ ] Convênios cadastrados
- [ ] Chunks preenchidos
- [ ] Embeddings gerados
- [ ] FAQs cadastradas
- [ ] Login testado
- [ ] Dashboard testado
- [ ] Chat testado
- [ ] Embeds configurados (Google Sheets/YouTube)
- [ ] Logo adicionado

---

**Data:** $(date +%d/%m/%Y)
**Versão:** 1.0
**Status:** ✅ Pronto para produção
