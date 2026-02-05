from django.db import models
from pgvector.django import VectorField


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class ChunkTemplate(models.Model):
    """Templates dos 14 chunks padrão obrigatórios"""
    order = models.PositiveIntegerField(unique=True, help_text="Ordem do chunk (1-14)")
    title = models.CharField(max_length=200)
    category = models.CharField(
        max_length=100,
        choices=[
            ('definicoes', 'Definições'),
            ('exames', 'Exames'),
            ('autorizacao', 'Autorização'),
            ('regras', 'Regras'),
            ('unidades', 'Unidades'),
            ('planos', 'Planos'),
        ]
    )
    description = models.TextField(
        help_text="Orientação para preenchimento do chunk"
    )
    placeholder_content = models.TextField(
        blank=True,
        help_text="Exemplo/template de conteúdo"
    )
    is_required = models.BooleanField(default=True)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Template de Chunk"
        verbose_name_plural = "Templates de Chunks"
        ordering = ['order']
    
    def __str__(self):
        return f"{self.order}. {self.title}"


class KnowledgeChunk(TimeStampedModel):
    convenio = models.ForeignKey(
        'convenios.Convenio',
        on_delete=models.CASCADE,
        related_name='knowledge_chunks',
    )
    area = models.ForeignKey(
        'convenios.Area',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='knowledge_chunks',
    )
    
    # Vínculo com template padrão
    template = models.ForeignKey(
        'ChunkTemplate',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        help_text="Template base (chunks padrão 1-14)",
        related_name='chunks'
    )
    
    title = models.CharField(max_length=200)
    content = models.TextField()
    tags = models.CharField(
        max_length=255,
        blank=True,
        help_text="Separadas por vírgula para auxiliar buscas",
    )
    active = models.BooleanField(default=True)
    
    # Controle de auto-chunking
    disable_auto_chunking = models.BooleanField(
        default=True,
        help_text="Se marcado, não divide automaticamente em chunks menores"
    )
    
    # Campos para chunking automático (manter para compatibilidade)
    is_source = models.BooleanField(
        default=False,
        help_text="Indica se este é um documento fonte que foi dividido em chunks"
    )
    source_chunk = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='derived_chunks',
        help_text="Chunk fonte do qual este foi derivado"
    )
    chunk_index = models.PositiveIntegerField(
        default=0,
        help_text="Ordem do chunk derivado"
    )
    
    # Campos de embedding
    embedding = VectorField(dimensions=1536, null=True, blank=True)
    embedding_model = models.CharField(
        max_length=100,
        blank=True,
        help_text="Modelo utilizado para gerar o embedding",
    )
    embedding_generated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Bloco de conhecimento"
        verbose_name_plural = "Blocos de conhecimento"
        ordering = ["convenio__name", "template__order", "title"]
        indexes = [
            models.Index(fields=["convenio", "area"]),
            models.Index(fields=["active"]),
            models.Index(fields=["template"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['convenio', 'template'],
                name='unique_chunk_per_template_per_convenio',
                condition=models.Q(template__isnull=False)
            )
        ]

    def __str__(self) -> str:
        if self.template:
            return f"{self.convenio.name} - [{self.template.order}] {self.title}"
        return f"{self.convenio.name} - {self.title}"
