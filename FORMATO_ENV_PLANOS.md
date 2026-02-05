# ⚠️ FORMATO CORRETO DAS VARIÁVEIS DE AMBIENTE

## 🔴 PROBLEMA IDENTIFICADO

A variável `FEMME_PASSWORD` está vazia no container:
```
FEMME_LOGIN: 'lu.sato'      ✅ OK
FEMME_PASSWORD: ''          ❌ VAZIO
```

---

## ✅ FORMATO CORRETO NO .env.development

### **IMPORTANTE: Sem espaços, sem aspas, sem comentários na mesma linha**

```bash
# ========================================
# PLANOS ATIVOS - Credenciais
# ========================================

# FEMME API
FEMME_LOGIN=lu.sato
FEMME_PASSWORD=sua_senha_aqui_sem_aspas

# AWS API
AWS_CLIENT_ID=47j7b3mj7515q63q7skn8rqj79
AWS_CLIENT_SECRET=sua_secret_aqui_sem_aspas
```

---

## ❌ FORMATOS INCORRETOS (NÃO USAR)

### 1. Com aspas (ERRADO):
```bash
FEMME_PASSWORD="sua_senha"     # ❌ Vai incluir as aspas na senha
FEMME_PASSWORD='sua_senha'     # ❌ Vai incluir as aspas na senha
```

### 2. Com espaços (ERRADO):
```bash
FEMME_PASSWORD = sua_senha     # ❌ Espaços ao redor do =
FEMME_PASSWORD=sua senha       # ❌ Espaço na senha (precisa aspas)
```

### 3. Com comentário na mesma linha (PODE DAR PROBLEMA):
```bash
FEMME_PASSWORD=senha123 # minha senha    # ⚠️ Pode incluir o comentário
```

### 4. Vazio ou comentado (ERRADO):
```bash
FEMME_PASSWORD=                # ❌ Vazio
# FEMME_PASSWORD=senha123      # ❌ Comentado
```

---

## ✅ CASOS ESPECIAIS

### Se a senha tem caracteres especiais:

**Caracteres seguros (sem aspas):**
```bash
FEMME_PASSWORD=Senha123!@#     # ✅ OK
FEMME_PASSWORD=abc_def-123     # ✅ OK
```

**Caracteres que precisam de aspas duplas:**
```bash
FEMME_PASSWORD="senha com espaços"      # ✅ OK (com espaços)
FEMME_PASSWORD="senha$com&especiais"    # ✅ OK (com $ ou &)
```

**⚠️ ATENÇÃO:** Se usar aspas duplas, o Django vai ler COM as aspas. Prefira senhas sem espaços.

---

## 🔧 COMO CORRIGIR

### 1. Editar o arquivo .env.development

```bash
nano /opt/bot/.env.development
```

### 2. Adicionar as variáveis no formato correto

```bash
# Copiar e colar exatamente assim (substituir valores):
FEMME_LOGIN=lu.sato
FEMME_PASSWORD=SUA_SENHA_REAL_AQUI
AWS_CLIENT_ID=47j7b3mj7515q63q7skn8rqj79
AWS_CLIENT_SECRET=SUA_SECRET_REAL_AQUI
```

### 3. Salvar e sair
- `Ctrl + O` (salvar)
- `Enter` (confirmar)
- `Ctrl + X` (sair)

### 4. Reiniciar container

```bash
cd /opt/bot
docker compose down
docker compose up -d
```

### 5. Validar

```bash
docker compose exec bot_web python manage.py shell -c "
from django.conf import settings
print('FEMME_LOGIN:', repr(settings.FEMME_LOGIN))
print('FEMME_PASSWORD:', 'SET (' + str(len(settings.FEMME_PASSWORD)) + ' chars)' if settings.FEMME_PASSWORD else 'EMPTY')
print('AWS_CLIENT_ID:', repr(settings.AWS_CLIENT_ID))
print('AWS_CLIENT_SECRET:', 'SET (' + str(len(settings.AWS_CLIENT_SECRET)) + ' chars)' if settings.AWS_CLIENT_SECRET else 'EMPTY')
"
```

**Saída esperada:**
```
FEMME_LOGIN: 'lu.sato'
FEMME_PASSWORD: SET (12 chars)          ← Deve mostrar quantidade de caracteres
AWS_CLIENT_ID: '47j7b3mj7515q63q7skn8rqj79'
AWS_CLIENT_SECRET: SET (32 chars)       ← Deve mostrar quantidade de caracteres
```

---

## 📋 CHECKLIST

- [ ] Abrir `/opt/bot/.env.development`
- [ ] Verificar que `FEMME_PASSWORD=` tem valor (sem aspas)
- [ ] Verificar que `AWS_CLIENT_SECRET=` tem valor (sem aspas)
- [ ] Verificar que não há espaços ao redor do `=`
- [ ] Verificar que não há comentários na mesma linha
- [ ] Salvar arquivo
- [ ] Executar `docker compose down && docker compose up -d`
- [ ] Validar com comando acima
- [ ] Recarregar página de Planos Ativos

---

## 🎯 EXEMPLO COMPLETO DO .env.development

```bash
# Core Django
SECRET_KEY=django-insecure-sua-chave-aqui
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1,bot-femmeintegra.aisuites.com.br
CSRF_TRUSTED_ORIGINS=http://localhost:8000,http://bot-femmeintegra.aisuites.com.br

# Database
DATABASE_URL=postgresql://bot_user:bot_password@bot_postgres:5432/bot_db

# Redis
REDIS_URL=redis://bot_redis:6379/0

# OpenAI
OPENAI_API_KEY=sk-proj-sua-chave-aqui

# PLANOS ATIVOS - Integrações
FEMME_LOGIN=lu.sato
FEMME_PASSWORD=sua_senha_real_sem_aspas
AWS_CLIENT_ID=47j7b3mj7515q63q7skn8rqj79
AWS_CLIENT_SECRET=sua_secret_real_sem_aspas
```

---

**Após corrigir, o erro deve desaparecer!** ✅
