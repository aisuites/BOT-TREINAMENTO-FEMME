from django.conf import settings
from django.db import models


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class ChatSession(TimeStampedModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="chat_sessions",
    )
    convenio = models.ForeignKey(
        "convenios.Convenio",
        on_delete=models.PROTECT,
        related_name="chat_sessions",
    )
    area = models.ForeignKey(
        "convenios.Area",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="chat_sessions",
    )
    started_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Sessão de chat"
        verbose_name_plural = "Sessões de chat"
        ordering = ["-started_at"]

    def __str__(self) -> str:
        return f"Sessão #{self.pk} - {self.user}"
    
    def get_metrics_summary(self):
        """Retorna métricas agregadas da sessão"""
        from django.db.models import Count, Sum, Avg
        
        metrics = ChatMetrics.objects.filter(
            message__session=self
        ).aggregate(
            total_messages=Count('message'),
            total_cost_cents=Sum('total_cost_cents'),
            avg_latency_ms=Avg('total_latency_ms'),
            total_tokens=Sum('llm_total_tokens'),
            total_chunks_retrieved=Sum('chunks_retrieved'),
        )
        
        return {
            'total_messages': metrics['total_messages'] or 0,
            'total_cost_usd': float(metrics['total_cost_cents'] or 0) / 100,
            'avg_latency_ms': int(metrics['avg_latency_ms'] or 0),
            'total_tokens': metrics['total_tokens'] or 0,
            'total_chunks_retrieved': metrics['total_chunks_retrieved'] or 0,
        }


class ChatMessage(TimeStampedModel):
    USER = "user"
    BOT = "bot"
    MESSAGE_TYPES = [
        (USER, "Usuário"),
        (BOT, "Assistente"),
    ]

    session = models.ForeignKey(
        ChatSession,
        on_delete=models.CASCADE,
        related_name="messages",
    )
    message_type = models.CharField(max_length=10, choices=MESSAGE_TYPES)
    content = models.TextField()
    model_name = models.CharField(max_length=100, blank=True)
    total_tokens = models.PositiveIntegerField(null=True, blank=True)
    had_context = models.BooleanField(default=False)
    used_default_answer = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Mensagem de chat"
        verbose_name_plural = "Mensagens de chat"
        ordering = ["created_at"]

    def __str__(self) -> str:
        return f"[{self.get_message_type_display()}] {self.content[:40]}"


class ChatMetrics(models.Model):
    """Métricas detalhadas por mensagem (rastreamento de custos e performance)"""
    message = models.OneToOneField(
        ChatMessage,
        on_delete=models.CASCADE,
        related_name='metrics',
        primary_key=True
    )
    
    # === LATÊNCIA (em milissegundos) ===
    embedding_latency_ms = models.PositiveIntegerField(
        null=True,
        help_text="Tempo para gerar embedding da query"
    )
    search_latency_ms = models.PositiveIntegerField(
        null=True,
        help_text="Tempo de busca vetorial no PostgreSQL"
    )
    context_build_latency_ms = models.PositiveIntegerField(
        null=True,
        help_text="Tempo para montar contexto dos chunks"
    )
    llm_latency_ms = models.PositiveIntegerField(
        null=True,
        help_text="Tempo de resposta da API OpenAI (GPT)"
    )
    total_latency_ms = models.PositiveIntegerField(
        null=True,
        help_text="Tempo total da requisição"
    )
    
    # === CUSTOS (em centavos de USD) ===
    embedding_cost_cents = models.DecimalField(
        max_digits=10,
        decimal_places=6,
        null=True,
        help_text="Custo do embedding (text-embedding-3-small)"
    )
    llm_prompt_tokens = models.PositiveIntegerField(
        null=True,
        help_text="Tokens enviados para o modelo"
    )
    llm_completion_tokens = models.PositiveIntegerField(
        null=True,
        help_text="Tokens gerados pelo modelo"
    )
    llm_total_tokens = models.PositiveIntegerField(
        null=True,
        help_text="Total de tokens (prompt + completion)"
    )
    llm_cost_cents = models.DecimalField(
        max_digits=10,
        decimal_places=6,
        null=True,
        help_text="Custo da chamada LLM"
    )
    total_cost_cents = models.DecimalField(
        max_digits=10,
        decimal_places=6,
        null=True,
        help_text="Custo total (embedding + LLM)"
    )
    
    # === METADADOS ===
    chunks_retrieved = models.PositiveIntegerField(
        default=0,
        help_text="Número de chunks retornados pela busca"
    )
    chunks_in_context = models.PositiveIntegerField(
        default=0,
        help_text="Chunks efetivamente usados no contexto"
    )
    model_version = models.CharField(
        max_length=50,
        blank=True,
        help_text="Versão do modelo (ex: gpt-4o-mini)"
    )
    embedding_model_version = models.CharField(
        max_length=50,
        default='text-embedding-3-small'
    )
    
    # Metadados de retrieval
    retrieval_top_k = models.PositiveIntegerField(default=10)
    retrieval_threshold = models.FloatField(default=0.7)
    avg_similarity_score = models.FloatField(
        null=True,
        help_text="Média de similaridade dos chunks retornados"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Métrica de Chat"
        verbose_name_plural = "Métricas de Chat"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Metrics for Message {self.message_id}"
    
    @property
    def total_cost_usd(self):
        """Retorna custo total em USD"""
        if self.total_cost_cents:
            return float(self.total_cost_cents) / 100
        return 0.0
