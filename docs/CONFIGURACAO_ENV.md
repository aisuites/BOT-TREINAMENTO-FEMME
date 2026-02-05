# 📝 GUIA DE CONFIGURAÇÃO - VARIÁVEIS DE AMBIENTE

## 🎯 QUAL ARQUIVO USAR?

Você está usando: **`.env.development`** ✅

### Arquivos disponíveis:

1. **`.env.example`** - Template base (NÃO usar diretamente)
2. **`.env.development`** - **ESTE É O QUE VOCÊ USA** (desenvolvimento/produção atual)
3. **`.env.production.example`** - Template para produção futura (NÃO usar diretamente)

---

## ⚠️ VARIÁVEIS OBRIGATÓRIAS FALTANDO

### 1. **OPENAI_API_KEY** (CRÍTICO)

**Status:** ⚠️ **FALTANDO**

**O que fazer:**
```bash
# Editar .env.development e adicionar:
OPENAI_API_KEY=sk-proj-sua-chave-real-aqui
```

**Onde obter:** https://platform.openai.com/api-keys

**Custo:** ~$0.003 por interação (modelo gpt-4o-mini)

---

## 📊 COMPARAÇÃO DE MODELOS GPT

### ❌ gpt-4-turbo-preview (ANTIGO - estava no código)
- **Custo:** $0.01/1K tokens (input) + $0.03/1K tokens (output)
- **Velocidade:** Mais lento
- **Custo médio por interação:** ~$0.015-0.030

### ✅ gpt-4o-mini (NOVO - já atualizei no código)
- **Custo:** $0.15/1M tokens (input) + $0.60/1M tokens (output)
- **Velocidade:** Muito mais rápido
- **Custo médio por interação:** ~$0.001-0.003
- **Economia:** **~90% mais barato!** 💰

**Já atualizei o código para usar `gpt-4o-mini`** em `/app/apps/core/constants.py`

---

## 📋 VARIÁVEIS CONFIGURADAS CORRETAMENTE

✅ **DATABASE_URL** - PostgreSQL configurado  
✅ **REDIS_URL** - Cache configurado  
✅ **CELERY_BROKER_URL** - Filas configuradas  
✅ **SECRET_KEY** - Chave de segurança (trocar em produção)  
✅ **ALLOWED_HOSTS** - Domínio configurado  
✅ **CSRF_TRUSTED_ORIGINS** - Domínio configurado  

---

## 🔧 VARIÁVEIS OPCIONAIS (podem ficar comentadas)

### EMAIL (para notificações futuras)
```bash
# EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
# EMAIL_HOST=smtp.gmail.com
# EMAIL_PORT=587
# EMAIL_USE_TLS=True
# EMAIL_HOST_USER=seu-email@gmail.com
# EMAIL_HOST_PASSWORD=sua-senha-app
```

### SENTRY (para monitoramento de erros)
```bash
# SENTRY_DSN=https://seu-dsn@sentry.io/projeto
```

---

## ✏️ COMO PREENCHER O .env.development

### Opção 1: Editar manualmente

```bash
# Abrir arquivo
nano /opt/bot/.env.development

# Adicionar/atualizar:
OPENAI_API_KEY=sk-proj-sua-chave-aqui
```

### Opção 2: Usar o arquivo completo que criei

```bash
# Copiar o arquivo completo que criei
cp /opt/bot/.env.development.complete /opt/bot/.env.development

# Editar apenas a chave OpenAI
nano /opt/bot/.env.development
```

---

## 🔍 DIFERENÇAS ENTRE OS 3 ARQUIVOS (ANTES)

### Problemas identificados:

1. **Falta de padronização** - cada arquivo tinha estrutura diferente
2. **Variáveis faltando** - alguns tinham EMAIL, outros não
3. **Valores inconsistentes** - DATABASE_URL diferente entre arquivos
4. **Documentação ruim** - sem comentários explicativos

### ✅ AGORA PADRONIZADOS:

- Mesma estrutura em todos
- Mesmas seções organizadas
- Comentários explicativos
- Valores consistentes
- Documentação clara

---

## 🚀 PRÓXIMOS PASSOS

### 1. Adicionar OPENAI_API_KEY

```bash
# Editar .env.development
nano /opt/bot/.env.development

# Adicionar linha:
OPENAI_API_KEY=sk-proj-sua-chave-real-aqui
```

### 2. Reiniciar aplicação

```bash
docker compose restart bot_web
```

### 3. Testar chat

Acessar: https://bot-femmeintegra.aisuites.com.br/

---

## 💡 DICAS

### Gerar SECRET_KEY segura (para produção):

```bash
docker compose exec bot_web python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

### Verificar variáveis carregadas:

```bash
docker compose exec bot_web python manage.py shell
```

```python
from django.conf import settings
print(f"DEBUG: {settings.DEBUG}")
print(f"OPENAI_API_KEY: {settings.OPENAI_API_KEY[:10]}...")  # Primeiros 10 chars
print(f"ALLOWED_HOSTS: {settings.ALLOWED_HOSTS}")
```

---

## 📞 RESUMO

**Arquivo atual:** `.env.development`  
**Status:** ⚠️ Falta apenas `OPENAI_API_KEY`  
**Modelo GPT:** ✅ Atualizado para `gpt-4o-mini` (90% mais barato)  
**Ação necessária:** Adicionar chave OpenAI  

**Depois disso, está pronto para usar!** 🎉
