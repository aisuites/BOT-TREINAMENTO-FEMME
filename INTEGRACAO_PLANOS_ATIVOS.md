# 🔌 INTEGRAÇÃO DE PLANOS ATIVOS - ANÁLISE E IMPLEMENTAÇÃO

**Data:** 10/01/2026 20:52 UTC-03  
**Status:** ⚠️ NÃO IMPLEMENTADO  
**Prioridade:** ALTA

---

## 📋 RESUMO EXECUTIVO

A funcionalidade de **Planos Ativos** está documentada nos arquivos de referência mas **NÃO está implementada** no sistema atual.

**Situação Atual:**
- ✅ View placeholder criada (`planos_ativos()`)
- ❌ Integração com APIs externas NÃO implementada
- ❌ Template HTML NÃO criado
- ❌ Endpoints de API NÃO implementados
- ❌ Credenciais NÃO configuradas

---

## 🔍 ANÁLISE DOS ARQUIVOS DE REFERÊNCIA

### 1. `planos.py` - Backend Integration

**Localização:** `/opt/bot/docs/arquivos de referencia/planos.py`  
**Linhas:** 231  
**Complexidade:** Média

#### APIs Integradas:

**1. FEMME API:**
```python
FEMME_BASE_URL = "https://agendamento-digital-b3-rw-femme.pixeon.cloud/api/femme"

Endpoints:
- POST /Autenticacao          # Login (token válido 14min)
- GET  /unidade              # Lista unidades
- GET  /Convenio             # Lista convênios
```

**2. AWS API:**
```python
AWS_DEFAULT_BASE = "https://bi14ljafz0.execute-api.us-east-1.amazonaws.com/dev"

Endpoints:
- POST /token                                    # OAuth2 (token válido 55min)
- GET  /unidades/{id}/planos?id_convenio=X      # Lista planos
```

#### Funções Principais:

```python
# Autenticação
def _get_femme_token(force_refresh=False)    # Token FEMME (cache 14min)
def _get_aws_token(force_refresh=False)      # Token AWS (cache 55min)

# Dados
def fetch_unidades()                         # Lista unidades (cache 10min)
def fetch_convenios()                        # Lista convênios (cache 10min)
def fetch_planos(unidade_id, convenio_id)   # Lista planos (sem cache)

# Helpers
def _http_client(**extra)                    # Cliente HTTP (httpx)
def _require_setting(value, name)            # Valida settings
def _clean_identifier(value)                 # Remove não-numéricos
```

#### Features Implementadas:

1. **Cache Inteligente:**
   - Tokens: 14min (FEMME), 55min (AWS)
   - Listas: 10min (unidades, convênios)
   - Planos: Sem cache (dados dinâmicos)

2. **Retry Automático:**
   ```python
   if response.status_code == 401:
       token = _get_token(force_refresh=True)
       response = client.get(url, headers={"Authorization": f"Bearer {token}"})
   ```

3. **Error Handling:**
   ```python
   try:
       # API call
   except httpx.HTTPError as exc:
       logger.exception("Erro ao chamar API: %s", exc)
       raise IntegrationError("Mensagem amigável") from exc
   ```

4. **Validação de Dados:**
   ```python
   if not isinstance(data, list):
       raise IntegrationError("Resposta inesperada")
   ```

---

### 2. `planos_ativos.html` - Frontend

**Localização:** `/opt/bot/docs/arquivos de referencia/planos_ativos.html`  
**Linhas:** 595  
**Complexidade:** Média

#### Design System:

```css
:root {
  --femme-purple: #58236d;
  --femme-purple-soft: #b8a1c6;
  --femme-bg: #fefefe;
  --femme-text: #333333;
  --femme-border: #e7e3ee;
  --femme-shadow: 0 10px 30px rgba(88, 35, 109, 0.08);
  --radius-lg: 16px;
  --radius-pill: 999px;
}
```

#### Componentes:

1. **Header:**
   - Logo FEMME
   - Dropdown "Informações Operacionais"
   - User menu com avatar
   - Botão "Sair"

2. **Filtros:**
   - Select de Unidades (carregamento dinâmico)
   - Select de Convênios (carregamento dinâmico)
   - Botão "Buscar planos"
   - Input de filtro (busca em tempo real)

3. **Tabela:**
   - Colunas: ID, Nome, Unidade, Status
   - Paginação (10 itens/página)
   - Responsive design

4. **JavaScript:**
   ```javascript
   const endpoints = {
       unidades: "{% url 'ui:planos-unidades' %}",
       convenios: "{% url 'ui:planos-convenios' %}",
       planos: "{% url 'ui:planos-lista' %}",
   };
   
   // Features:
   - Carregamento assíncrono (fetch API)
   - Filtro em tempo real
   - Paginação client-side
   - Normalização de texto (acentos)
   - Error handling
   ```

---

### 3. `views.py` - Referência

**Localização:** `/opt/bot/docs/arquivos de referencia/views.py`  
**Linhas:** 368  
**Relevância:** Média (chat já implementado de forma superior)

#### Imports Relevantes:

```python
from integrations.planos import (
    IntegrationError,
    fetch_convenios,
    fetch_planos,
    fetch_unidades,
)
```

**Conclusão:** Confirma que a integração de planos estava em módulo separado `integrations/planos.py`.

---

## 🛠️ IMPLEMENTAÇÃO NECESSÁRIA

### Passo 1: Criar Módulo de Integração

**Arquivo:** `/opt/bot/app/apps/core/integrations/__init__.py`
```python
# Vazio
```

**Arquivo:** `/opt/bot/app/apps/core/integrations/planos.py`
```python
# Copiar conteúdo de docs/arquivos de referencia/planos.py
# Ajustar imports para Django
```

---

### Passo 2: Adicionar Variáveis de Ambiente

**Arquivo:** `/opt/bot/.env.development`
```bash
# FEMME API
FEMME_LOGIN=seu_login_aqui
FEMME_PASSWORD=sua_senha_aqui

# AWS API
AWS_CLIENT_ID=seu_client_id_aqui
AWS_CLIENT_SECRET=seu_client_secret_aqui
AWS_PLANOS_BASE_URL=https://bi14ljafz0.execute-api.us-east-1.amazonaws.com/dev
```

**Arquivo:** `/opt/bot/app/sistema/settings/base.py`
```python
# Planos Ativos - Integrações
FEMME_LOGIN = config('FEMME_LOGIN', default='')
FEMME_PASSWORD = config('FEMME_PASSWORD', default='')
AWS_CLIENT_ID = config('AWS_CLIENT_ID', default='')
AWS_CLIENT_SECRET = config('AWS_CLIENT_SECRET', default='')
AWS_PLANOS_BASE_URL = config('AWS_PLANOS_BASE_URL', default='')
```

---

### Passo 3: Criar Views de API

**Arquivo:** `/opt/bot/app/apps/core/views.py`

```python
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_GET
from .integrations.planos import (
    IntegrationError,
    fetch_unidades,
    fetch_convenios,
    fetch_planos,
)

@login_required
@require_GET
def planos_unidades(request):
    """API: Lista unidades disponíveis."""
    try:
        unidades = fetch_unidades()
        return JsonResponse({'results': unidades})
    except IntegrationError as e:
        return JsonResponse({'error': str(e)}, status=503)

@login_required
@require_GET
def planos_convenios(request):
    """API: Lista convênios disponíveis."""
    try:
        convenios = fetch_convenios()
        return JsonResponse({'results': convenios})
    except IntegrationError as e:
        return JsonResponse({'error': str(e)}, status=503)

@login_required
@require_GET
def planos_lista(request):
    """API: Lista planos por unidade e convênio."""
    unidade_id = request.GET.get('unidade_id')
    convenio_id = request.GET.get('convenio_id')
    
    if not unidade_id or not convenio_id:
        return JsonResponse({
            'error': 'Parâmetros unidade_id e convenio_id são obrigatórios'
        }, status=400)
    
    try:
        planos = fetch_planos(unidade_id, convenio_id)
        return JsonResponse({'results': planos})
    except IntegrationError as e:
        return JsonResponse({'error': str(e)}, status=503)
```

---

### Passo 4: Adicionar URLs

**Arquivo:** `/opt/bot/app/sistema/urls.py`

```python
urlpatterns = [
    # ... existentes ...
    path('planos-ativos/', views.planos_ativos, name='planos-ativos'),
    
    # APIs de Planos
    path('api/planos/unidades/', views.planos_unidades, name='planos-unidades'),
    path('api/planos/convenios/', views.planos_convenios, name='planos-convenios'),
    path('api/planos/lista/', views.planos_lista, name='planos-lista'),
]
```

---

### Passo 5: Criar Template

**Arquivo:** `/opt/bot/app/templates/core/planos_ativos.html`

```html
<!-- Copiar conteúdo de docs/arquivos de referencia/planos_ativos.html -->
<!-- Ajustar URLs para Django template tags -->
```

---

### Passo 6: Instalar Dependência

**Arquivo:** `/opt/bot/app/requirements.txt`

```txt
# Adicionar
httpx==0.27.0  # Cliente HTTP para integrações
```

**Comando:**
```bash
docker compose exec bot_web pip install httpx==0.27.0
```

---

## 🧪 TESTES

### Teste Manual:

```bash
# 1. Configurar credenciais no .env.development

# 2. Reiniciar container
docker compose restart bot_web

# 3. Testar endpoints
curl -H "Cookie: sessionid=..." http://localhost:8000/api/planos/unidades/
curl -H "Cookie: sessionid=..." http://localhost:8000/api/planos/convenios/
curl -H "Cookie: sessionid=..." "http://localhost:8000/api/planos/lista/?unidade_id=1&convenio_id=1"

# 4. Acessar interface
http://localhost:8000/planos-ativos/
```

### Teste Automatizado:

```python
# apps/core/tests/test_integrations.py
from django.test import TestCase
from unittest.mock import patch, MagicMock
from apps.core.integrations.planos import fetch_unidades, fetch_convenios

class PlanosIntegrationTest(TestCase):
    
    @patch('apps.core.integrations.planos._http_client')
    def test_fetch_unidades(self, mock_client):
        # Mock response
        mock_response = MagicMock()
        mock_response.json.return_value = [
            {'id': '1', 'nome': 'Unidade Central'}
        ]
        mock_client.return_value.__enter__.return_value.get.return_value = mock_response
        
        # Test
        unidades = fetch_unidades()
        self.assertEqual(len(unidades), 1)
        self.assertEqual(unidades[0]['nome'], 'Unidade Central')
```

---

## 📊 ESTIMATIVA DE ESFORÇO

| Tarefa | Tempo | Complexidade |
|--------|-------|--------------|
| Criar módulo integrations/planos.py | 30min | Baixa (copiar) |
| Adicionar variáveis de ambiente | 15min | Baixa |
| Criar views de API | 30min | Baixa |
| Adicionar URLs | 10min | Baixa |
| Criar template HTML | 45min | Média |
| Instalar httpx | 5min | Baixa |
| Testes manuais | 30min | Média |
| Testes automatizados | 45min | Média |
| **TOTAL** | **4h** | **Média** |

---

## ⚠️ RISCOS E DEPENDÊNCIAS

### Riscos:

1. **Credenciais Inválidas**
   - Solução: Validar com equipe FEMME

2. **APIs Fora do Ar**
   - Solução: Implementar fallback/mensagem amigável

3. **Mudança de Endpoints**
   - Solução: Configurar URLs via .env

4. **Rate Limiting**
   - Solução: Cache agressivo (já implementado)

### Dependências:

1. ✅ httpx (biblioteca HTTP)
2. ⚠️ Credenciais FEMME (obter com TI)
3. ⚠️ Credenciais AWS (obter com TI)
4. ✅ Redis (já configurado para cache)

---

## ✅ CHECKLIST DE IMPLEMENTAÇÃO

```
[ ] 1. Criar diretório apps/core/integrations/
[ ] 2. Copiar planos.py da referência
[ ] 3. Ajustar imports para Django
[ ] 4. Adicionar variáveis no .env.development
[ ] 5. Adicionar configurações no settings/base.py
[ ] 6. Criar views de API (planos_unidades, planos_convenios, planos_lista)
[ ] 7. Adicionar URLs
[ ] 8. Copiar template planos_ativos.html
[ ] 9. Ajustar template tags Django
[ ] 10. Instalar httpx
[ ] 11. Obter credenciais FEMME
[ ] 12. Obter credenciais AWS
[ ] 13. Testar endpoint /api/planos/unidades/
[ ] 14. Testar endpoint /api/planos/convenios/
[ ] 15. Testar endpoint /api/planos/lista/
[ ] 16. Testar interface completa
[ ] 17. Criar testes automatizados
[ ] 18. Documentar no README
[ ] 19. Deploy em staging
[ ] 20. Validação com usuários
```

---

## 🎯 PRIORIZAÇÃO

**Prioridade:** ALTA  
**Impacto:** ALTO (funcionalidade completa)  
**Esforço:** MÉDIO (4 horas)  
**Risco:** BAIXO (código de referência disponível)

**Recomendação:** Implementar na próxima sprint.

---

## 📚 REFERÊNCIAS

1. `/opt/bot/docs/arquivos de referencia/planos.py` - Backend
2. `/opt/bot/docs/arquivos de referencia/planos_ativos.html` - Frontend
3. `/opt/bot/docs/arquivos de referencia/views.py` - Integração

---

**Status:** ⚠️ AGUARDANDO IMPLEMENTAÇÃO  
**Responsável:** Dev Team  
**Prazo Sugerido:** Próxima Sprint
