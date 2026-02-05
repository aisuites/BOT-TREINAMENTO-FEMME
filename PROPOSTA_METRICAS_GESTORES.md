# 📊 PROPOSTA - PÁGINA DE MÉTRICAS PARA GESTORES

**Data:** 10/01/2026 22:04 UTC-03  
**Objetivo:** Criar dashboard de métricas para gestores analisarem uso do chat

---

## 🎯 REQUISITOS FUNCIONAIS

### Métricas Necessárias

1. **Quantidade de Perguntas por Dia**
   - Gráfico de linha temporal
   - Gráfico de pizza (GPT vs FAQ 5+)
   - Tabela com contadores
   - Filtro de período

2. **Quantidade de Perguntas por Área**
   - Gráfico de barras horizontal
   - Tabela ordenada por quantidade
   - Filtro de período

3. **Quantidade de Perguntas por Convênio**
   - Gráfico de barras horizontal
   - Tabela ordenada por quantidade
   - Filtro de período

### Funcionalidades

- ✅ Filtro de período (data início/fim)
- ✅ Download PDF com todos os gráficos
- 🔜 Envio por email (última prioridade)

---

## 🏗️ ARQUITETURA RECOMENDADA

### ✅ OPÇÃO RECOMENDADA: Django View com Permissões

**Por quê?**
1. ✅ **Integração nativa** com sistema de autenticação Django
2. ✅ **Reutiliza** header, CSS global, componentes existentes
3. ✅ **Controle de acesso** via `@login_required` + `@user_passes_test`
4. ✅ **Queries otimizadas** direto no ORM Django
5. ✅ **Manutenção simplificada** (tudo no mesmo codebase)

**Estrutura:**
```
/metricas/              → Página principal (apenas gestores)
/metricas/api/dados/    → API JSON para gráficos
/metricas/api/pdf/      → Gerar e baixar PDF
/metricas/api/email/    → Enviar por email (futuro)
```

---

### ❌ OPÇÃO NÃO RECOMENDADA: Página Separada

**Desvantagens:**
- ❌ Duplicação de autenticação
- ❌ Duplicação de CSS/componentes
- ❌ Mais complexo de manter
- ❌ Necessita API separada

---

## 📊 ESTRUTURA DE DADOS

### Modelos Existentes Utilizados

```python
# apps/core/models.py

ChatSession
├── user (ForeignKey)
├── convenio (ForeignKey)
├── created_at (DateTime)
└── messages (ChatMessage)

ChatMessage
├── session (ForeignKey)
├── message_type ('user', 'bot', 'system')
├── content (TextField)
├── created_at (DateTime)
└── area (ForeignKey - ADICIONAR)

Area (FaqArea)
├── name (CharField)
└── active (BooleanField)
```

### ⚠️ MODIFICAÇÃO NECESSÁRIA

**Adicionar campo `area` em `ChatMessage`:**

```python
class ChatMessage(TimeStampedModel):
    # ... campos existentes ...
    
    area = models.ForeignKey(
        'FaqArea',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='chat_messages',
        verbose_name='área',
        help_text='Área/departamento relacionado à pergunta'
    )
```

**Justificativa:**
- Permite agrupar perguntas por área
- Pode ser inferido automaticamente via RAG (chunks recuperados)
- Ou selecionado manualmente pelo usuário

---

## 🔧 STACK TÉCNICA RECOMENDADA

### Frontend

**Chart.js** (já usado no sistema)
- ✅ Leve e rápido
- ✅ Responsivo
- ✅ Suporta linha, barra, pizza
- ✅ Customizável

**HTML2Canvas + jsPDF** (para PDF)
- ✅ Gera PDF do lado do cliente
- ✅ Captura gráficos renderizados
- ✅ Sem dependência de servidor

**Alternativa:** **ReportLab** (Python)
- ✅ Gera PDF no servidor
- ✅ Mais controle sobre layout
- ⚠️ Mais complexo

### Backend

**Django ORM** (queries agregadas)
```python
from django.db.models import Count, Q
from django.db.models.functions import TruncDate

# Perguntas por dia
ChatMessage.objects.filter(
    message_type='user',
    created_at__range=[start_date, end_date]
).annotate(
    date=TruncDate('created_at')
).values('date').annotate(
    count=Count('id')
).order_by('date')

# Perguntas por convênio
ChatMessage.objects.filter(
    message_type='user',
    created_at__range=[start_date, end_date]
).values(
    'session__convenio__name'
).annotate(
    count=Count('id')
).order_by('-count')

# Perguntas por área
ChatMessage.objects.filter(
    message_type='user',
    created_at__range=[start_date, end_date],
    area__isnull=False
).values(
    'area__name'
).annotate(
    count=Count('id')
).order_by('-count')
```

---

## 🎨 DESIGN E UX

### Layout da Página

```
┌─────────────────────────────────────────────────┐
│ Header (reutilizado)                            │
├─────────────────────────────────────────────────┤
│ 📊 Métricas de Uso - Chat FEMME                 │
│                                                 │
│ Filtros:                                        │
│ [Data Início] [Data Fim] [Aplicar] [PDF] [📧]  │
├─────────────────────────────────────────────────┤
│ 1. PERGUNTAS POR DIA                            │
│ ┌─────────────────┬─────────────────┐           │
│ │ Gráfico Linha   │ Gráfico Pizza   │           │
│ │ (temporal)      │ (GPT vs FAQ)    │           │
│ └─────────────────┴─────────────────┘           │
│ Tabela: GPT: 3,361 | FAQ 5+: 1,393             │
├─────────────────────────────────────────────────┤
│ 2. PERGUNTAS POR ÁREA                           │
│ ┌─────────────────────────────────┐             │
│ │ Gráfico Barras Horizontal       │             │
│ └─────────────────────────────────┘             │
│ Tabela ordenada                                 │
├─────────────────────────────────────────────────┤
│ 3. PERGUNTAS POR CONVÊNIO                       │
│ ┌─────────────────────────────────┐             │
│ │ Gráfico Barras Horizontal       │             │
│ └─────────────────────────────────┘             │
│ Tabela ordenada                                 │
└─────────────────────────────────────────────────┘
```

### Cores

Reutilizar paleta do sistema:
- **Roxo primário:** `#6B46C1` (gráficos)
- **Roxo secundário:** `#8B5CF6` (hover)
- **Cinza:** `#64748B` (texto)
- **Branco:** `#FFFFFF` (fundo)

---

## 🔐 CONTROLE DE ACESSO

### Permissões

**Opção 1: Flag `is_staff` (Simples)**
```python
@login_required
@user_passes_test(lambda u: u.is_staff)
def metricas_view(request):
    # Apenas staff/gestores
    pass
```

**Opção 2: Grupo "Gestores" (Recomendado)**
```python
from django.contrib.auth.decorators import login_required, user_passes_test

def is_gestor(user):
    return user.groups.filter(name='Gestores').exists() or user.is_superuser

@login_required
@user_passes_test(is_gestor)
def metricas_view(request):
    # Apenas grupo Gestores ou superuser
    pass
```

**Opção 3: Permissão Customizada (Mais Flexível)**
```python
# models.py
class Meta:
    permissions = [
        ("view_metrics", "Pode visualizar métricas"),
    ]

# views.py
@login_required
@permission_required('core.view_metrics')
def metricas_view(request):
    pass
```

**Recomendação:** Opção 2 (Grupo "Gestores")

---

## 📁 ESTRUTURA DE ARQUIVOS

```
app/
├── apps/core/
│   ├── views.py
│   │   └── metricas_view()          # View principal
│   │   └── metricas_api_dados()     # API JSON
│   │   └── metricas_api_pdf()       # Gerar PDF
│   ├── urls.py
│   │   └── path('metricas/', ...)
│   └── models.py
│       └── ChatMessage.area (ADICIONAR)
├── templates/core/
│   └── metricas.html                # Template principal
├── static/
│   ├── css/pages/
│   │   └── metricas.css             # CSS específico
│   └── js/pages/
│       └── metricas.js              # Lógica dos gráficos
└── requirements.txt
    └── reportlab (se usar PDF server-side)
```

---

## 🚀 PLANO DE IMPLEMENTAÇÃO

### Fase 1: Estrutura Base (Prioridade Alta)

1. **Adicionar campo `area` em `ChatMessage`**
   - Migration
   - Atualizar admin
   - Lógica para inferir área automaticamente

2. **Criar view e template básico**
   - URL `/metricas/`
   - Controle de acesso (grupo Gestores)
   - Template com header reutilizado

3. **Implementar filtro de período**
   - Form com data início/fim
   - Validação

### Fase 2: Gráficos (Prioridade Alta)

4. **API de dados JSON**
   - Endpoint `/metricas/api/dados/`
   - Queries agregadas
   - Retornar JSON formatado

5. **Gráfico 1: Perguntas por Dia**
   - Chart.js linha temporal
   - Chart.js pizza (GPT vs FAQ)
   - Tabela com contadores

6. **Gráfico 2: Perguntas por Área**
   - Chart.js barras horizontal
   - Tabela ordenada

7. **Gráfico 3: Perguntas por Convênio**
   - Chart.js barras horizontal
   - Tabela ordenada

### Fase 3: Download PDF (Prioridade Média)

8. **Implementar geração de PDF**
   - Opção A: HTML2Canvas + jsPDF (client-side)
   - Opção B: ReportLab (server-side)
   - Botão "Baixar PDF"

### Fase 4: Envio por Email (Prioridade Baixa)

9. **Implementar envio por email**
   - Celery task assíncrona
   - Anexar PDF
   - Form para email destinatário

---

## 📊 QUERIES OTIMIZADAS

### 1. Perguntas por Dia

```python
from django.db.models import Count, Q
from django.db.models.functions import TruncDate

def get_perguntas_por_dia(start_date, end_date):
    """Retorna perguntas agrupadas por dia."""
    return ChatMessage.objects.filter(
        message_type='user',
        created_at__range=[start_date, end_date]
    ).annotate(
        date=TruncDate('created_at')
    ).values('date').annotate(
        total=Count('id'),
        gpt=Count('id', filter=Q(had_context=True)),
        faq=Count('id', filter=Q(had_context=False))
    ).order_by('date')
```

### 2. Perguntas por Área

```python
def get_perguntas_por_area(start_date, end_date):
    """Retorna perguntas agrupadas por área."""
    return ChatMessage.objects.filter(
        message_type='user',
        created_at__range=[start_date, end_date],
        area__isnull=False
    ).values(
        'area__name'
    ).annotate(
        count=Count('id')
    ).order_by('-count')
```

### 3. Perguntas por Convênio

```python
def get_perguntas_por_convenio(start_date, end_date):
    """Retorna perguntas agrupadas por convênio."""
    return ChatMessage.objects.filter(
        message_type='user',
        created_at__range=[start_date, end_date]
    ).values(
        'session__convenio__name'
    ).annotate(
        count=Count('id')
    ).order_by('-count')
```

---

## 💡 DECISÕES TÉCNICAS

### 1. Django View vs Página Separada?

**✅ Django View (Recomendado)**
- Integração nativa
- Reutilização de componentes
- Controle de acesso simplificado
- Manutenção mais fácil

### 2. Chart.js vs Outras Bibliotecas?

**✅ Chart.js (Recomendado)**
- Já usado no sistema
- Leve e rápido
- Documentação excelente
- Suporta todos os tipos necessários

### 3. PDF Client-side vs Server-side?

**Opção A: HTML2Canvas + jsPDF (Client-side)**
- ✅ Mais simples de implementar
- ✅ Não sobrecarrega servidor
- ⚠️ Qualidade pode variar

**Opção B: ReportLab (Server-side)**
- ✅ Mais controle sobre layout
- ✅ Qualidade consistente
- ⚠️ Mais complexo

**Recomendação:** Começar com Opção A, migrar para B se necessário

### 4. Como Inferir Área Automaticamente?

**Opção 1: Via RAG (Chunks Recuperados)**
```python
# Pegar área do chunk mais relevante
if chunks:
    area = chunks[0].convenio.faq_areas.first()
    message.area = area
```

**Opção 2: Via Classificação (Futuro)**
```python
# Usar LLM para classificar pergunta
area = classify_question(user_message)
message.area = area
```

**Recomendação:** Opção 1 (mais simples)

---

## ⚠️ CONSIDERAÇÕES

### Performance

- ✅ Queries agregadas otimizadas
- ✅ Indexes em `created_at`, `message_type`
- ✅ Cache de 5 minutos para dados (opcional)

### Segurança

- ✅ Controle de acesso via grupo Gestores
- ✅ Validação de datas
- ✅ CSRF protection

### UX

- ✅ Loading spinner durante carregamento
- ✅ Mensagens de erro amigáveis
- ✅ Responsivo (mobile-friendly)

---

## 📋 CHECKLIST DE IMPLEMENTAÇÃO

### Backend
- [ ] Adicionar campo `area` em `ChatMessage`
- [ ] Criar migration
- [ ] Criar grupo "Gestores" no admin
- [ ] Criar view `metricas_view`
- [ ] Criar API `metricas_api_dados`
- [ ] Implementar queries agregadas
- [ ] Adicionar URLs

### Frontend
- [ ] Criar template `metricas.html`
- [ ] Criar CSS `metricas.css`
- [ ] Criar JS `metricas.js`
- [ ] Implementar filtro de período
- [ ] Implementar gráfico linha (perguntas/dia)
- [ ] Implementar gráfico pizza (GPT vs FAQ)
- [ ] Implementar gráfico barras (área)
- [ ] Implementar gráfico barras (convênio)
- [ ] Implementar tabelas

### PDF
- [ ] Implementar geração de PDF
- [ ] Botão download PDF
- [ ] Testar qualidade

### Email (Futuro)
- [ ] Implementar envio por email
- [ ] Celery task
- [ ] Form de destinatário

---

## 🎯 PRÓXIMOS PASSOS

1. **Validar proposta com usuário**
   - Arquitetura (Django view)
   - Stack técnica (Chart.js, HTML2Canvas)
   - Controle de acesso (grupo Gestores)

2. **Confirmar campo `area`**
   - Como inferir automaticamente?
   - Obrigatório ou opcional?

3. **Definir período padrão**
   - Últimos 30 dias?
   - Último mês?
   - Customizável?

4. **Iniciar implementação**
   - Fase 1: Estrutura base
   - Fase 2: Gráficos
   - Fase 3: PDF
   - Fase 4: Email

---

## 📊 ESTIMATIVA DE ESFORÇO

| Fase | Tarefas | Tempo Estimado |
|------|---------|----------------|
| **Fase 1: Base** | Models, views, template | 2-3 horas |
| **Fase 2: Gráficos** | API + Chart.js | 4-5 horas |
| **Fase 3: PDF** | HTML2Canvas + jsPDF | 2-3 horas |
| **Fase 4: Email** | Celery + email | 2-3 horas |
| **TOTAL** | | **10-14 horas** |

---

## ✅ RECOMENDAÇÃO FINAL

### Arquitetura Recomendada

**✅ Django View com Permissões (Grupo Gestores)**

**Justificativa:**
1. Integração nativa com sistema existente
2. Reutilização de componentes (header, CSS, auth)
3. Controle de acesso simplificado
4. Manutenção mais fácil
5. Performance adequada

### Stack Técnica

- **Backend:** Django ORM (queries agregadas)
- **Frontend:** Chart.js (gráficos)
- **PDF:** HTML2Canvas + jsPDF (client-side)
- **Email:** Celery + Django email (futuro)

### Priorização

1. ✅ **Alta:** Estrutura base + Gráficos
2. ⚠️ **Média:** Download PDF
3. 🔜 **Baixa:** Envio por email

---

**Aguardando aprovação para iniciar implementação!** 🚀
