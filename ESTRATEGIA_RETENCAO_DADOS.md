# 📊 ESTRATÉGIA DE RETENÇÃO DE DADOS - MÉTRICAS

**Data:** 10/01/2026 22:12 UTC-03  
**Objetivo:** Definir política de retenção de dados para otimizar armazenamento e performance

---

## 🎯 DECISÕES APROVADAS

### 1. Grupos de Permissões

**3 Níveis de Acesso:**
- **Admin:** Acesso total (superuser)
- **Gestores:** Acesso a métricas e relatórios
- **Operacional:** Acesso ao chat e FAQ (usuários normais)

### 2. Período de Análise

- **Máximo:** 1 ano
- **Padrão:** Últimos 30 dias
- **Customizável:** Qualquer período dentro de 1 ano

### 3. Retenção de Dados

**Dados Detalhados (2-3 meses):**
- Mensagens individuais do chat
- Métricas detalhadas por mensagem (ChatMetrics)
- Sessões de chat

**Dados Agregados (Permanente):**
- Relatórios diários/mensais
- Estatísticas consolidadas
- Não deletar nunca

### 4. Campo Área

- **Opcional (null=True):** Para não quebrar dados antigos
- **Recomendado:** Preencher sempre que possível
- **Em produção:** Começará correto desde o início

---

## 📊 MODELO DE DADOS AGREGADOS

### Novo Modelo: `MetricasAgregadas`

```python
class MetricasAgregadas(models.Model):
    """
    Métricas agregadas por dia para relatórios históricos.
    
    Mantém dados consolidados após limpeza de histórico detalhado.
    """
    
    # Período
    data = models.DateField(
        'data',
        db_index=True,
        help_text='Data do agregado (diário)'
    )
    
    # Agregação por Convênio
    convenio = models.ForeignKey(
        Convenio,
        on_delete=models.CASCADE,
        related_name='metricas_agregadas',
        null=True,
        blank=True,
        verbose_name='convênio',
        help_text='Convênio (null = total geral)'
    )
    
    # Agregação por Área
    area = models.ForeignKey(
        Area,
        on_delete=models.SET_NULL,
        related_name='metricas_agregadas',
        null=True,
        blank=True,
        verbose_name='área',
        help_text='Área (null = total geral ou sem área)'
    )
    
    # === CONTADORES ===
    
    total_perguntas = models.IntegerField(
        'total de perguntas',
        default=0,
        help_text='Total de perguntas do usuário'
    )
    
    perguntas_gpt = models.IntegerField(
        'perguntas GPT',
        default=0,
        help_text='Perguntas respondidas com RAG (had_context=True)'
    )
    
    perguntas_faq = models.IntegerField(
        'perguntas FAQ',
        default=0,
        help_text='Perguntas sem contexto (had_context=False)'
    )
    
    total_sessoes = models.IntegerField(
        'total de sessões',
        default=0,
        help_text='Número de sessões iniciadas'
    )
    
    usuarios_unicos = models.IntegerField(
        'usuários únicos',
        default=0,
        help_text='Número de usuários distintos'
    )
    
    # === MÉTRICAS DE PERFORMANCE ===
    
    tempo_resposta_medio = models.FloatField(
        'tempo de resposta médio',
        null=True,
        blank=True,
        help_text='Tempo médio de resposta em segundos'
    )
    
    tempo_resposta_p95 = models.FloatField(
        'tempo de resposta P95',
        null=True,
        blank=True,
        help_text='Percentil 95 do tempo de resposta'
    )
    
    # === MÉTRICAS DE CUSTO ===
    
    custo_total = models.DecimalField(
        'custo total',
        max_digits=10,
        decimal_places=6,
        default=0,
        help_text='Custo total em USD'
    )
    
    tokens_total = models.IntegerField(
        'tokens total',
        default=0,
        help_text='Total de tokens consumidos'
    )
    
    # === MÉTRICAS DE QUALIDADE ===
    
    taxa_contexto = models.FloatField(
        'taxa de uso de contexto',
        null=True,
        blank=True,
        help_text='% de perguntas que usaram RAG (0-100)'
    )
    
    chunks_medio = models.FloatField(
        'chunks médio',
        null=True,
        blank=True,
        help_text='Número médio de chunks recuperados'
    )
    
    # === METADADOS ===
    
    criado_em = models.DateTimeField(
        'criado em',
        auto_now_add=True
    )
    
    atualizado_em = models.DateTimeField(
        'atualizado em',
        auto_now=True
    )
    
    class Meta:
        verbose_name = "Métricas agregadas"
        verbose_name_plural = "Métricas agregadas"
        ordering = ["-data"]
        unique_together = [
            ['data', 'convenio', 'area']
        ]
        indexes = [
            models.Index(fields=['data']),
            models.Index(fields=['convenio', 'data']),
            models.Index(fields=['area', 'data']),
            models.Index(fields=['-data']),
        ]
    
    def __str__(self):
        parts = [self.data.strftime('%Y-%m-%d')]
        if self.convenio:
            parts.append(self.convenio.name)
        if self.area:
            parts.append(self.area.name)
        return ' - '.join(parts)
```

---

## 🔄 PROCESSO DE AGREGAÇÃO

### 1. Comando Django: `agregar_metricas`

```python
# management/commands/agregar_metricas.py

from django.core.management.base import BaseCommand
from django.db.models import Count, Avg, Sum, Q
from django.db.models.functions import TruncDate
from apps.core.models import ChatMessage, ChatSession, ChatMetrics, MetricasAgregadas
from datetime import datetime, timedelta

class Command(BaseCommand):
    help = 'Agrega métricas diárias para relatórios históricos'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--data',
            type=str,
            help='Data específica (YYYY-MM-DD). Padrão: ontem'
        )
    
    def handle(self, *args, **options):
        # Data a agregar (padrão: ontem)
        if options['data']:
            data = datetime.strptime(options['data'], '%Y-%m-%d').date()
        else:
            data = (datetime.now() - timedelta(days=1)).date()
        
        self.stdout.write(f'Agregando métricas para {data}...')
        
        # 1. Agregar por convênio + área
        self._agregar_por_convenio_area(data)
        
        # 2. Agregar totais gerais
        self._agregar_totais(data)
        
        self.stdout.write(self.style.SUCCESS(f'✅ Métricas agregadas para {data}'))
    
    def _agregar_por_convenio_area(self, data):
        """Agrega métricas por convênio e área."""
        
        # Buscar todas as combinações de convênio + área do dia
        combinacoes = ChatMessage.objects.filter(
            message_type='user',
            created_at__date=data
        ).values(
            'session__convenio',
            'session__area'
        ).distinct()
        
        for comb in combinacoes:
            convenio_id = comb['session__convenio']
            area_id = comb['session__area']
            
            # Filtrar mensagens
            mensagens = ChatMessage.objects.filter(
                message_type='user',
                created_at__date=data,
                session__convenio_id=convenio_id
            )
            
            if area_id:
                mensagens = mensagens.filter(session__area_id=area_id)
            
            # Calcular métricas
            total = mensagens.count()
            gpt = mensagens.filter(had_context=True).count()
            faq = mensagens.filter(had_context=False).count()
            
            # Sessões
            sessoes = ChatSession.objects.filter(
                started_at__date=data,
                convenio_id=convenio_id
            )
            if area_id:
                sessoes = sessoes.filter(area_id=area_id)
            
            total_sessoes = sessoes.count()
            usuarios_unicos = sessoes.values('user').distinct().count()
            
            # Métricas de performance (via ChatMetrics)
            metricas = ChatMetrics.objects.filter(
                message__created_at__date=data,
                message__session__convenio_id=convenio_id
            )
            if area_id:
                metricas = metricas.filter(message__session__area_id=area_id)
            
            stats = metricas.aggregate(
                tempo_medio=Avg('total_latency'),
                custo_total=Sum('total_cost'),
                tokens_total=Sum('total_tokens'),
                chunks_medio=Avg('chunks_retrieved')
            )
            
            # Criar ou atualizar agregado
            MetricasAgregadas.objects.update_or_create(
                data=data,
                convenio_id=convenio_id,
                area_id=area_id,
                defaults={
                    'total_perguntas': total,
                    'perguntas_gpt': gpt,
                    'perguntas_faq': faq,
                    'total_sessoes': total_sessoes,
                    'usuarios_unicos': usuarios_unicos,
                    'tempo_resposta_medio': stats['tempo_medio'],
                    'custo_total': stats['custo_total'] or 0,
                    'tokens_total': stats['tokens_total'] or 0,
                    'taxa_contexto': (gpt / total * 100) if total > 0 else 0,
                    'chunks_medio': stats['chunks_medio'],
                }
            )
    
    def _agregar_totais(self, data):
        """Agrega totais gerais do dia."""
        
        mensagens = ChatMessage.objects.filter(
            message_type='user',
            created_at__date=data
        )
        
        total = mensagens.count()
        gpt = mensagens.filter(had_context=True).count()
        faq = mensagens.filter(had_context=False).count()
        
        sessoes = ChatSession.objects.filter(started_at__date=data)
        total_sessoes = sessoes.count()
        usuarios_unicos = sessoes.values('user').distinct().count()
        
        metricas = ChatMetrics.objects.filter(
            message__created_at__date=data
        )
        
        stats = metricas.aggregate(
            tempo_medio=Avg('total_latency'),
            custo_total=Sum('total_cost'),
            tokens_total=Sum('total_tokens'),
            chunks_medio=Avg('chunks_retrieved')
        )
        
        # Total geral (convenio=None, area=None)
        MetricasAgregadas.objects.update_or_create(
            data=data,
            convenio=None,
            area=None,
            defaults={
                'total_perguntas': total,
                'perguntas_gpt': gpt,
                'perguntas_faq': faq,
                'total_sessoes': total_sessoes,
                'usuarios_unicos': usuarios_unicos,
                'tempo_resposta_medio': stats['tempo_medio'],
                'custo_total': stats['custo_total'] or 0,
                'tokens_total': stats['tokens_total'] or 0,
                'taxa_contexto': (gpt / total * 100) if total > 0 else 0,
                'chunks_medio': stats['chunks_medio'],
            }
        )
```

---

## 🗑️ PROCESSO DE LIMPEZA

### 2. Comando Django: `limpar_historico`

```python
# management/commands/limpar_historico.py

from django.core.management.base import BaseCommand
from apps.core.models import ChatMessage, ChatSession, ChatMetrics
from datetime import datetime, timedelta

class Command(BaseCommand):
    help = 'Remove histórico detalhado de mensagens e métricas antigas'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--dias',
            type=int,
            default=90,  # 3 meses
            help='Manter últimos N dias (padrão: 90)'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Simular sem deletar'
        )
    
    def handle(self, *args, **options):
        dias = options['dias']
        dry_run = options['dry_run']
        
        data_limite = datetime.now() - timedelta(days=dias)
        
        self.stdout.write(f'Removendo dados anteriores a {data_limite.date()}...')
        
        # 1. Contar registros a deletar
        mensagens = ChatMessage.objects.filter(created_at__lt=data_limite)
        sessoes = ChatSession.objects.filter(started_at__lt=data_limite)
        metricas = ChatMetrics.objects.filter(message__created_at__lt=data_limite)
        
        total_mensagens = mensagens.count()
        total_sessoes = sessoes.count()
        total_metricas = metricas.count()
        
        self.stdout.write(f'  - Mensagens: {total_mensagens}')
        self.stdout.write(f'  - Sessões: {total_sessoes}')
        self.stdout.write(f'  - Métricas: {total_metricas}')
        
        if dry_run:
            self.stdout.write(self.style.WARNING('🔍 DRY RUN - Nada foi deletado'))
            return
        
        # 2. Deletar (cascade automático)
        mensagens.delete()
        sessoes.delete()
        
        self.stdout.write(self.style.SUCCESS(f'✅ Histórico limpo (mantidos últimos {dias} dias)'))
```

---

## ⏰ AUTOMAÇÃO COM CELERY

### Celery Beat Tasks

```python
# apps/core/tasks.py

from celery import shared_task
from django.core.management import call_command
from datetime import datetime, timedelta

@shared_task
def agregar_metricas_diarias():
    """
    Agrega métricas do dia anterior.
    
    Executa diariamente às 02:00 AM.
    """
    ontem = (datetime.now() - timedelta(days=1)).date()
    call_command('agregar_metricas', data=str(ontem))
    return f'Métricas agregadas para {ontem}'

@shared_task
def limpar_historico_antigo():
    """
    Remove histórico detalhado > 90 dias.
    
    Executa mensalmente (dia 1 às 03:00 AM).
    """
    call_command('limpar_historico', dias=90)
    return 'Histórico limpo (mantidos últimos 90 dias)'
```

### Configuração Celery Beat

```python
# sistema/celery.py

from celery.schedules import crontab

app.conf.beat_schedule = {
    # Agregar métricas diariamente às 02:00
    'agregar-metricas-diarias': {
        'task': 'apps.core.tasks.agregar_metricas_diarias',
        'schedule': crontab(hour=2, minute=0),
    },
    # Limpar histórico mensalmente (dia 1 às 03:00)
    'limpar-historico-mensal': {
        'task': 'apps.core.tasks.limpar_historico_antigo',
        'schedule': crontab(day_of_month=1, hour=3, minute=0),
    },
}
```

---

## 📊 BENEFÍCIOS DA ESTRATÉGIA

### 1. Armazenamento Otimizado

**Antes (sem agregação):**
- 1 ano de mensagens: ~500k registros
- ChatMetrics: ~500k registros
- Total: ~1M registros

**Depois (com agregação):**
- 3 meses de mensagens: ~125k registros
- 1 ano de agregados: ~365 registros (diários)
- Total: ~125k registros (87% de redução)

### 2. Performance

- Queries de relatórios **10-100x mais rápidas**
- Menos índices para manter
- Backups menores e mais rápidos

### 3. Compliance

- Dados pessoais retidos apenas 3 meses
- Dados agregados (anônimos) mantidos permanentemente
- Facilita LGPD/GDPR

---

## 🔄 FLUXO COMPLETO

```
┌─────────────────────────────────────────────────┐
│ DIA A DIA                                       │
├─────────────────────────────────────────────────┤
│ 1. Usuário faz pergunta                         │
│ 2. ChatMessage criado                           │
│ 3. ChatMetrics criado                           │
└─────────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────────┐
│ DIARIAMENTE (02:00 AM)                          │
├─────────────────────────────────────────────────┤
│ 1. Celery task: agregar_metricas_diarias        │
│ 2. Cria MetricasAgregadas do dia anterior       │
│ 3. Dados consolidados salvos                    │
└─────────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────────┐
│ MENSALMENTE (dia 1, 03:00 AM)                   │
├─────────────────────────────────────────────────┤
│ 1. Celery task: limpar_historico_antigo         │
│ 2. Deleta ChatMessage > 90 dias                 │
│ 3. Deleta ChatMetrics > 90 dias                 │
│ 4. MetricasAgregadas mantidas (permanente)      │
└─────────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────────┐
│ RELATÓRIOS                                      │
├─────────────────────────────────────────────────┤
│ - Últimos 90 dias: Dados detalhados             │
│ - 90 dias - 1 ano: Dados agregados              │
│ - Performance: Rápida (poucos registros)        │
└─────────────────────────────────────────────────┘
```

---

## ✅ RECOMENDAÇÕES FINAIS

### 1. Período de Retenção

**Recomendado: 90 dias (3 meses)**
- ✅ Suficiente para análises detalhadas
- ✅ Compliance LGPD
- ✅ Performance otimizada

**Alternativa: 60 dias (2 meses)**
- Se armazenamento for crítico

### 2. Campo Área

**Recomendado: Opcional (null=True)**
- ✅ Não quebra dados antigos
- ✅ Flexível para casos sem área
- ⚠️ Pode ter "null" nos relatórios

**Alternativa: Obrigatório (null=False)**
- ✅ Dados sempre consistentes
- ❌ Precisa preencher retroativamente
- ❌ Mais complexo de implementar

### 3. Automação

**Essencial:**
- ✅ Celery Beat para agregação diária
- ✅ Celery Beat para limpeza mensal
- ✅ Alertas se tasks falharem

---

## 📋 CHECKLIST DE IMPLEMENTAÇÃO

### Modelos
- [ ] Criar modelo `MetricasAgregadas`
- [ ] Migration
- [ ] Registrar no admin

### Comandos
- [ ] Criar `agregar_metricas.py`
- [ ] Criar `limpar_historico.py`
- [ ] Testar comandos manualmente

### Celery
- [ ] Criar tasks `agregar_metricas_diarias`
- [ ] Criar tasks `limpar_historico_antigo`
- [ ] Configurar beat schedule
- [ ] Testar tasks

### Relatórios
- [ ] Adaptar queries para usar `MetricasAgregadas`
- [ ] Fallback para dados detalhados (< 90 dias)
- [ ] Testar performance

---

**Estratégia aprovada?** Posso iniciar a implementação! 🚀
