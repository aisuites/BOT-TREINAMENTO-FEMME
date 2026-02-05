"""
Modelos para métricas agregadas e relatórios.

Este arquivo contém modelos para armazenar dados consolidados de métricas,
permitindo análises históricas sem manter dados detalhados indefinidamente.
"""

from django.db import models
from django.utils import timezone


class MetricasAgregadas(models.Model):
    """
    Métricas agregadas por dia para relatórios históricos.
    
    Mantém dados consolidados após limpeza de histórico detalhado.
    Permite análises de até 1 ano sem manter mensagens individuais.
    """
    
    # ========================================
    # PERÍODO E AGRUPAMENTO
    # ========================================
    
    data = models.DateField(
        'data',
        db_index=True,
        help_text='Data do agregado (diário)'
    )
    
    convenio = models.ForeignKey(
        'Convenio',
        on_delete=models.CASCADE,
        related_name='metricas_agregadas',
        null=True,
        blank=True,
        verbose_name='convênio',
        help_text='Convênio (null = total geral)'
    )
    
    area = models.ForeignKey(
        'Area',
        on_delete=models.SET_NULL,
        related_name='metricas_agregadas',
        null=True,
        blank=True,
        verbose_name='área',
        help_text='Área (null = total geral ou sem área)'
    )
    
    # ========================================
    # CONTADORES DE ATIVIDADE
    # ========================================
    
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
    
    # ========================================
    # MÉTRICAS DE PERFORMANCE
    # ========================================
    
    tempo_resposta_medio = models.FloatField(
        'tempo de resposta médio',
        null=True,
        blank=True,
        help_text='Tempo médio de resposta em milissegundos'
    )
    
    tempo_resposta_p95 = models.FloatField(
        'tempo de resposta P95',
        null=True,
        blank=True,
        help_text='Percentil 95 do tempo de resposta em milissegundos'
    )
    
    # ========================================
    # MÉTRICAS DE CUSTO
    # ========================================
    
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
        help_text='Total de tokens consumidos (input + output)'
    )
    
    tokens_input = models.IntegerField(
        'tokens input',
        default=0,
        help_text='Total de tokens de entrada'
    )
    
    tokens_output = models.IntegerField(
        'tokens output',
        default=0,
        help_text='Total de tokens de saída'
    )
    
    # ========================================
    # MÉTRICAS DE QUALIDADE
    # ========================================
    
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
    
    taxa_erro = models.FloatField(
        'taxa de erro',
        null=True,
        blank=True,
        help_text='% de mensagens com erro (0-100)'
    )
    
    # ========================================
    # METADADOS
    # ========================================
    
    criado_em = models.DateTimeField(
        'criado em',
        auto_now_add=True,
        help_text='Data/hora de criação do registro'
    )
    
    atualizado_em = models.DateTimeField(
        'atualizado em',
        auto_now=True,
        help_text='Data/hora da última atualização'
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
        permissions = [
            ("view_metrics", "Pode visualizar métricas"),
            ("export_metrics", "Pode exportar métricas"),
        ]
    
    def __str__(self):
        parts = [self.data.strftime('%Y-%m-%d')]
        if self.convenio:
            parts.append(self.convenio.name)
        if self.area:
            parts.append(self.area.name)
        return ' - '.join(parts)
    
    @property
    def taxa_gpt(self):
        """Retorna % de perguntas GPT."""
        if self.total_perguntas == 0:
            return 0
        return (self.perguntas_gpt / self.total_perguntas) * 100
    
    @property
    def taxa_faq_prop(self):
        """Retorna % de perguntas FAQ."""
        if self.total_perguntas == 0:
            return 0
        return (self.perguntas_faq / self.total_perguntas) * 100
    
    @property
    def custo_por_pergunta(self):
        """Retorna custo médio por pergunta."""
        if self.total_perguntas == 0:
            return 0
        return float(self.custo_total) / self.total_perguntas
    
    @property
    def mensagens_por_sessao(self):
        """Retorna média de mensagens por sessão."""
        if self.total_sessoes == 0:
            return 0
        return self.total_perguntas / self.total_sessoes
