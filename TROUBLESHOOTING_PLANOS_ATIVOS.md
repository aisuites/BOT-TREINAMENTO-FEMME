# 🔧 TROUBLESHOOTING - PLANOS ATIVOS

**Data:** 10/01/2026 21:22 UTC-03  
**Problema:** Erro ao carregar unidades  
**Status:** ✅ RESOLVIDO

---

## ❌ PROBLEMA IDENTIFICADO

### Erro na Interface:
```
Dropdown "Unidade": "Erro ao carregar unidades"
```

### Erro nos Logs:
```python
NameError: name 'logger' is not defined
apps.core.integrations.planos.IntegrationError: Configuração obrigatória ausente: FEMME_LOGIN
```

---

## 🔍 CAUSA RAIZ

### 1. Logger Não Importado
**Arquivo:** `/opt/bot/app/apps/core/views.py`

**Problema:** Faltava o import do logger.

**Solução:**
```python
import logging

logger = logging.getLogger(__name__)
```

---

### 2. Variáveis de Ambiente Não Carregadas
**Problema:** Após adicionar credenciais no `.env.development`, apenas `docker compose restart` não foi suficiente.

**Causa:** O Docker Compose carrega variáveis de ambiente apenas no `up`, não no `restart`.

**Solução:**
```bash
# ❌ NÃO FUNCIONA
docker compose restart bot_web

# ✅ FUNCIONA
docker compose down
docker compose up -d
```

---

## ✅ CORREÇÕES APLICADAS

### 1. Adicionar Logger em views.py

**Arquivo:** `/opt/bot/app/apps/core/views.py`

```python
# Adicionar no topo do arquivo
import logging

logger = logging.getLogger(__name__)
```

**Commit:** Linha 8-10

---

### 2. Reiniciar Container Corretamente

```bash
# Parar todos os containers
docker compose down

# Subir novamente (carrega .env.development)
docker compose up -d

# Verificar logs
docker compose logs -f bot_web
```

---

## 🧪 VALIDAÇÃO

### Verificar Credenciais Carregadas:

```bash
docker compose exec bot_web python manage.py shell -c "
from django.conf import settings
print('FEMME_LOGIN:', getattr(settings, 'FEMME_LOGIN', 'NOT SET'))
print('FEMME_PASSWORD:', 'SET' if getattr(settings, 'FEMME_PASSWORD', None) else 'NOT SET')
print('AWS_CLIENT_ID:', getattr(settings, 'AWS_CLIENT_ID', 'NOT SET'))
print('AWS_CLIENT_SECRET:', 'SET' if getattr(settings, 'AWS_CLIENT_SECRET', None) else 'NOT SET')
"
```

**Saída Esperada:**
```
FEMME_LOGIN: 'lu.sato'
FEMME_PASSWORD: SET
AWS_CLIENT_ID: '47j7b3mj7515q63q7skn8rqj79'
AWS_CLIENT_SECRET: SET
```

---

## 📝 CHECKLIST DE TROUBLESHOOTING

Quando houver erro ao carregar unidades/convênios/planos:

- [ ] **1. Verificar se credenciais estão no .env.development**
  ```bash
  cat /opt/bot/.env.development | grep -E "FEMME|AWS"
  ```

- [ ] **2. Reiniciar container corretamente**
  ```bash
  docker compose down && docker compose up -d
  ```

- [ ] **3. Verificar se credenciais foram carregadas**
  ```bash
  docker compose exec bot_web python manage.py shell -c "from django.conf import settings; print(settings.FEMME_LOGIN)"
  ```

- [ ] **4. Verificar logs de erro**
  ```bash
  docker compose logs --tail=50 bot_web | grep -i error
  ```

- [ ] **5. Testar endpoint manualmente**
  ```bash
  # Obter sessionid do browser (DevTools > Application > Cookies)
  curl http://localhost:8000/api/planos/unidades/ \
    -H "Cookie: sessionid=SEU_SESSION_ID"
  ```

---

## 🚨 ERROS COMUNS

### Erro 1: "Configuração obrigatória ausente: FEMME_LOGIN"

**Causa:** Credenciais não estão no `.env.development` ou container não foi reiniciado corretamente.

**Solução:**
1. Adicionar credenciais no `.env.development`
2. Executar `docker compose down && docker compose up -d`

---

### Erro 2: "NameError: name 'logger' is not defined"

**Causa:** Falta import do logger em `views.py`.

**Solução:**
```python
import logging
logger = logging.getLogger(__name__)
```

---

### Erro 3: "Erro ao autenticar com FEMME"

**Causa:** Credenciais incorretas ou API FEMME fora do ar.

**Solução:**
1. Validar credenciais com equipe FEMME
2. Testar API FEMME manualmente:
   ```bash
   curl -X POST https://agendamento-digital-b3-rw-femme.pixeon.cloud/api/femme/Autenticacao \
     -H "Content-Type: application/json" \
     -d '{"login": "SEU_LOGIN", "senha": "SUA_SENHA"}'
   ```

---

### Erro 4: "Erro ao autenticar com AWS"

**Causa:** Credenciais AWS incorretas ou API fora do ar.

**Solução:**
1. Validar credenciais AWS
2. Testar API AWS manualmente:
   ```bash
   curl -X POST https://bi14ljafz0.execute-api.us-east-1.amazonaws.com/dev/token \
     -d "grant_type=client_credentials&client_id=SEU_ID&client_secret=SEU_SECRET"
   ```

---

## 📊 LOGS ÚTEIS

### Ver logs em tempo real:
```bash
docker compose logs -f bot_web
```

### Ver últimas 100 linhas:
```bash
docker compose logs --tail=100 bot_web
```

### Filtrar por erro:
```bash
docker compose logs bot_web | grep -i "error\|exception\|traceback"
```

### Ver logs de integração:
```bash
docker compose logs bot_web | grep -i "femme\|aws\|planos"
```

---

## ✅ SISTEMA FUNCIONANDO

Após as correções, o sistema deve:

1. ✅ Carregar unidades automaticamente ao abrir a página
2. ✅ Carregar convênios ao selecionar unidade
3. ✅ Buscar planos ao clicar "Buscar planos"
4. ✅ Filtrar planos em tempo real
5. ✅ Paginar resultados (se > 10 planos)

---

## 📞 SUPORTE

Se o problema persistir após seguir este guia:

1. Verificar se as APIs FEMME e AWS estão acessíveis
2. Validar credenciais com equipe de infraestrutura
3. Verificar logs completos do container
4. Reportar issue com logs anexados

---

**Problema resolvido em:** 10/01/2026 21:22 UTC-03  
**Tempo de resolução:** ~10 minutos  
**Causa:** Logger não importado + container não reiniciado corretamente
