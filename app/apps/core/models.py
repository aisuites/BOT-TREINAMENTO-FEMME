"""
Models da aplicação BOT FEMME INOVA.

Estrutura de dados para central de conhecimento com IA:
- Convênios e Áreas
- Base de Conhecimento (chunks com embeddings)
- FAQs
- Chat com IA e Métricas
"""

from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from django.utils import timezone
from ckeditor.fields import RichTextField
from pgvector.django import VectorField
import uuid
import hashlib
import logging

from .constants import (
    OPENAI_EMBEDDING_MODEL,
    OPENAI_EMBEDDING_DIMENSIONS,
    DEFAULT_RETRIEVAL_TOP_K,
    DEFAULT_RETRIEVAL_THRESHOLD,
    DEFAULT_MAX_CONTEXT_TOKENS,
    MIN_CONTENT_LENGTH_FOR_EMBEDDING
)

logger = logging.getLogger(__name__)


# ============================================
# ABSTRACT BASE MODEL
# ============================================

class TimeStampedModel(models.Model):
    """
    Modelo abstrato base com timestamps automáticos.
    
    Fornece campos de auditoria temporal para todos os models que herdam.
    """
    created_at = models.DateTimeField(
        'criado em',
        auto_now_add=True,
        db_index=True,
        help_text='Data e hora de criação do registro'
    )
    updated_at = models.DateTimeField(
        'atualizado em',
        auto_now=True,
        db_index=True,
        help_text='Data e hora da última atualização'
    )

    class Meta:
        abstract = True
        ordering = ['-created_at']


# ============================================
# SYSTEM PROMPT TEMPLATES
# ============================================

class SystemPromptTemplate(models.Model):
    """
    Templates de system prompt para assistentes de IA.
    
    Permite gerenciar prompts globais via admin, com suporte a múltiplos
    templates e versionamento. Convênios podem usar um template ou
    sobrescrever completamente com custom_system_prompt.
    """
    name = models.CharField(
        'nome',
        max_length=100,
        unique=True,
        help_text='Nome identificador do template (ex: Padrão FEMME, Urgência)'
    )
    description = models.TextField(
        'descrição',
        blank=True,
        help_text='Descrição do propósito e uso deste template'
    )
    content = models.TextField(
        'conteúdo',
        help_text=(
            'Template do system prompt.\n'
            'Variáveis disponíveis: {convenio_name}, {portal_url}, '
            '{plans_url}, {contact_email}, {contact_phone}, {updated_at}'
        )
    )
    is_default = models.BooleanField(
        'padrão',
        default=False,
        db_index=True,
        help_text='Template padrão usado quando convênio não especifica'
    )
    active = models.BooleanField(
        'ativo',
        default=True,
        db_index=True,
        help_text='Desmarque para desativar sem excluir'
    )
    version = models.CharField(
        'versão',
        max_length=20,
        default='1.0',
        help_text='Versão do template (ex: 1.0, 2.1)'
    )
    
    # === CONFIGURAÇÕES DE RETRIEVAL (RAG) ===
    retrieval_top_k = models.PositiveIntegerField(
        'top K',
        default=DEFAULT_RETRIEVAL_TOP_K,
        validators=[
            MinValueValidator(1),
            MaxValueValidator(50)
        ],
        help_text='Chunks a buscar (1-50, padrão: 10)'
    )
    retrieval_threshold = models.FloatField(
        'threshold',
        default=DEFAULT_RETRIEVAL_THRESHOLD,
        validators=[
            MinValueValidator(0.0),
            MaxValueValidator(1.0)
        ],
        help_text='Similaridade mínima (0.0-1.0, padrão: 0.7)'
    )
    max_context_tokens = models.PositiveIntegerField(
        'tokens máximos de contexto',
        default=DEFAULT_MAX_CONTEXT_TOKENS,
        validators=[
            MinValueValidator(100),
            MaxValueValidator(2000)
        ],
        help_text='Limite de tokens para contexto RAG (100-2000)'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Template de System Prompt"
        verbose_name_plural = "Templates de System Prompt"
        ordering = ['-is_default', 'name']
        indexes = [
            models.Index(fields=['is_default', 'active']),
        ]
    
    def __str__(self) -> str:
        default_badge = " [PADRÃO]" if self.is_default else ""
        return f"{self.name}{default_badge}"
    
    def save(self, *args, **kwargs):
        """Garante que apenas um template seja padrão."""
        if self.is_default:
            SystemPromptTemplate.objects.filter(is_default=True).update(is_default=False)
        super().save(*args, **kwargs)


# ============================================
# CONVÊNIOS E ÁREAS
# ============================================

class Area(TimeStampedModel):
    """
    Áreas de atuação dos colaboradores.
    
    Exemplos: Atendimento, Comercial, Enfermagem, Corpo Clínico.
    Utilizado para filtrar FAQs e conhecimento específico por departamento.
    """
    name = models.CharField(
        'nome',
        max_length=100,
        unique=True,
        help_text='Nome da área (ex: Atendimento, Comercial)'
    )
    code = models.PositiveIntegerField(
        'código',
        unique=True,
        db_index=True,
        validators=[
            MinValueValidator(1),
            MaxValueValidator(99999)
        ],
        help_text='Código numérico de 1 a 5 dígitos (ex: 1, 100, 10001)'
    )
    description = models.TextField(
        'descrição',
        blank=True,
        help_text='Descrição detalhada da área e suas responsabilidades'
    )
    active = models.BooleanField(
        'ativo',
        default=True,
        db_index=True,
        help_text='Desmarque para desativar sem excluir'
    )
    order = models.PositiveIntegerField(
        'ordem',
        default=0,
        help_text='Ordem de exibição (menor = primeiro)'
    )

    class Meta:
        verbose_name = "Área"
        verbose_name_plural = "Áreas"
        ordering = ["order", "name"]
        indexes = [
            models.Index(fields=['active', 'order']),
        ]

    def __str__(self) -> str:
        return self.name


class Convenio(TimeStampedModel):
    """
    Convênios médicos atendidos pelo FEMME.
    
    Centraliza informações, configurações de IA e metadados de cada convênio.
    """
    # === INFORMAÇÕES BÁSICAS ===
    name = models.CharField(
        'nome',
        max_length=150,
        unique=True,
        help_text='Nome oficial do convênio (ex: Unimed, Bradesco Saúde)'
    )
    code = models.PositiveIntegerField(
        'código',
        unique=True,
        db_index=True,
        validators=[
            MinValueValidator(1),
            MaxValueValidator(99999)
        ],
        help_text='Código numérico de 1 a 5 dígitos (ex: 1, 100, 10001)'
    )
    description = models.TextField(
        'descrição',
        blank=True,
        help_text='Descrição geral do convênio'
    )
    contact_email = models.EmailField(
        'e-mail de contato',
        blank=True,
        help_text='E-mail para dúvidas sobre este convênio'
    )
    contact_phone = models.CharField(
        'telefone de contato',
        max_length=20,
        blank=True,
        help_text='Telefone do convênio (ex: 0800 123 4567)'
    )
    active = models.BooleanField(
        'ativo',
        default=True,
        db_index=True,
        help_text='Desmarque para desativar sem excluir'
    )
    
    # === SYSTEM PROMPT E IA ===
    system_prompt_template = models.ForeignKey(
        SystemPromptTemplate,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='convenios',
        verbose_name='template de prompt',
        help_text='Template de system prompt (deixe vazio para usar o padrão)'
    )
    custom_system_prompt = models.TextField(
        'prompt customizado (override)',
        blank=True,
        help_text=(
            "Sobrescreve completamente o template.\n"
            "Use apenas se este convênio precisa de um prompt totalmente diferente.\n"
            "Variáveis: {convenio_name}, {portal_url}, {plans_url}, "
            "{contact_email}, {contact_phone}, {updated_at}"
        )
    )
    
    # === URLS E METADADOS ===
    portal_url = models.URLField(
        'URL do portal',
        blank=True,
        max_length=500,
        help_text='Portal do credenciado (ex: https://credenciado.amil.com.br)'
    )
    plans_url = models.URLField(
        'URL de planos',
        blank=True,
        max_length=500,
        help_text='Página com informações de planos'
    )
    knowledge_base_updated_at = models.DateField(
        'base atualizada em',
        null=True,
        blank=True,
        db_index=True,
        help_text='Data da última atualização da base de conhecimento'
    )
    
    # === CONFIGURAÇÕES DE RETRIEVAL (OVERRIDE) ===
    retrieval_top_k = models.PositiveIntegerField(
        'top K (override)',
        null=True,
        blank=True,
        validators=[
            MinValueValidator(1),
            MaxValueValidator(50)
        ],
        help_text='Chunks a buscar (1-50). Deixe vazio para usar o valor do template'
    )
    retrieval_threshold = models.FloatField(
        'threshold (override)',
        null=True,
        blank=True,
        validators=[
            MinValueValidator(0.0),
            MaxValueValidator(1.0)
        ],
        help_text='Similaridade mínima (0.0-1.0). Deixe vazio para usar o valor do template'
    )
    max_context_tokens = models.PositiveIntegerField(
        'tokens máximos de contexto (override)',
        null=True,
        blank=True,
        validators=[
            MinValueValidator(100),
            MaxValueValidator(2000)
        ],
        help_text='Limite de tokens para contexto RAG (100-2000). Deixe vazio para usar o valor do template'
    )
    
    # === ESTATÍSTICAS (denormalizadas para performance) ===
    total_chunks = models.PositiveIntegerField(
        'total de chunks',
        default=0,
        editable=False,
        help_text='Total de chunks de conhecimento (atualizado automaticamente)'
    )
    total_faqs = models.PositiveIntegerField(
        'total de FAQs',
        default=0,
        editable=False,
        help_text='Total de FAQs ativas (atualizado automaticamente)'
    )

    class Meta:
        verbose_name = "Convênio"
        verbose_name_plural = "Convênios"
        ordering = ["name"]
        indexes = [
            models.Index(fields=['active', 'name']),
            models.Index(fields=['-knowledge_base_updated_at']),
        ]

    def __str__(self) -> str:
        return self.name
    
    def clean(self):
        """Validação customizada antes de salvar."""
        from django.core.exceptions import ValidationError
        
        # IMPORTANTE: Só valida se está TENTANDO ATIVAR
        # Permite salvar inativo com chunks vazios (trabalho em progresso)
        if not self.active:
            return  # Permite salvar inativo sem validação
        
        # Se está tentando ativar, valida se está completo
        if self.pk:
            chunks = self.knowledge_chunks.all()
            total_chunks = chunks.count()
            
            if total_chunks == 0:
                raise ValidationError({
                    'active': 'Não é possível ativar: nenhum chunk de conhecimento cadastrado.'
                })
            
            # Verifica chunks vazios
            empty_chunks = [chunk for chunk in chunks if not chunk.content]
            if empty_chunks:
                raise ValidationError({
                    'active': f'Não é possível ativar: {len(empty_chunks)} chunk(s) sem conteúdo. '
                              f'Preencha todos os chunks antes de ativar.'
                })
            
            # Verifica chunks sem embedding
            chunks_without_embedding = [
                chunk for chunk in chunks 
                if chunk.embedding is None or (chunk.embedding is not None and len(chunk.embedding) == 0)
            ]
            if chunks_without_embedding:
                raise ValidationError({
                    'active': f'Não é possível ativar: {len(chunks_without_embedding)} chunk(s) sem embedding gerado. '
                              f'Gere os embeddings de todos os chunks antes de ativar.'
                })
    
    def get_system_prompt(self) -> str:
        """
        Retorna system prompt com variáveis interpoladas.
        
        Variáveis disponíveis:
        - {convenio_name}: Nome do convênio
        - {portal_url}: URL do portal
        - {plans_url}: URL de planos
        - {contact_email}: E-mail de contato
        - {contact_phone}: Telefone de contato
        - {updated_at}: Data de atualização (DD/MM/YYYY)
        
        Returns:
            str: Prompt formatado (customizado ou padrão)
        """
        variables = {
            'convenio_name': self.name,
            'portal_url': self.portal_url or 'não disponível',
            'plans_url': self.plans_url or 'não disponível',
            'contact_email': self.contact_email or 'não disponível',
            'contact_phone': self.contact_phone or 'não disponível',
            'updated_at': (
                self.knowledge_base_updated_at.strftime('%d/%m/%Y')
                if self.knowledge_base_updated_at
                else 'não informada'
            ),
        }
        
        # Prioridade: custom_system_prompt > system_prompt_template > template padrão
        if self.custom_system_prompt:
            try:
                return self.custom_system_prompt.format(**variables)
            except KeyError as e:
                logger.warning(
                    f"Variável {e} não encontrada no custom_system_prompt do convênio {self.name}"
                )
                return self.custom_system_prompt
        
        # Usa template específico do convênio
        if self.system_prompt_template and self.system_prompt_template.active:
            try:
                return self.system_prompt_template.content.format(**variables)
            except KeyError as e:
                logger.warning(
                    f"Variável {e} não encontrada no template {self.system_prompt_template.name}"
                )
                return self.system_prompt_template.content
        
        # Usa template padrão
        try:
            default_template = SystemPromptTemplate.objects.filter(
                is_default=True, 
                active=True
            ).first()
            if default_template:
                return default_template.content.format(**variables)
        except Exception as e:
            logger.warning(f"Erro ao buscar template padrão: {e}")
        
        # Fallback se nenhum template existir
        return (
            f"Você é um assistente virtual do FEMME - Laboratório da Mulher.\n"
            f"Você está ajudando com dúvidas sobre o convênio {self.name}.\n\n"
            f"REGRAS IMPORTANTES:\n"
            f"1. Use APENAS o contexto fornecido para responder\n"
            f"2. Se a informação não estiver no contexto, diga claramente que não tem essa informação\n"
            f"3. Seja clara, objetiva e profissional\n"
            f"4. Cite as fontes quando relevante (ex: 'Segundo as regras do {self.name}...')\n"
            f"5. Para dúvidas complexas, sugira contato com o setor responsável\n"
            f"6. Nunca invente informações ou faça suposições\n"
        )
    
    def update_stats(self):
        """Atualiza contadores denormalizados (total_chunks, total_faqs)."""
        self.total_chunks = self.knowledge_chunks.filter(active=True).count()
        self.total_faqs = self.faqs.filter(active=True).count()
        self.save(update_fields=['total_chunks', 'total_faqs', 'updated_at'])
    
    def get_completion_percentage(self) -> int:
        """Retorna percentual de chunks padrão preenchidos."""
        chunks = self.knowledge_chunks.filter(template__isnull=False)
        total = chunks.count()
        if total == 0:
            return 0
        filled = chunks.filter(content__isnull=False).exclude(content='').count()
        return int((filled / total) * 100)
    
    def has_all_embeddings(self) -> bool:
        """Verifica se todos os chunks ativos têm embeddings."""
        chunks = self.knowledge_chunks.filter(active=True)
        if not chunks.exists():
            return False
        return all(chunk.has_embedding for chunk in chunks)
    
    def get_retrieval_top_k(self) -> int:
        """Retorna top_k (override ou do template)."""
        if self.retrieval_top_k is not None:
            return self.retrieval_top_k
        if self.system_prompt_template:
            return self.system_prompt_template.retrieval_top_k
        return 10  # Fallback padrão
    
    def get_retrieval_threshold(self) -> float:
        """Retorna threshold (override ou do template)."""
        if self.retrieval_threshold is not None:
            return self.retrieval_threshold
        if self.system_prompt_template:
            return self.system_prompt_template.retrieval_threshold
        return 0.7  # Fallback padrão
    
    def get_max_context_tokens(self) -> int:
        """Retorna max_context_tokens (override ou do template)."""
        if self.max_context_tokens is not None:
            return self.max_context_tokens
        if self.system_prompt_template:
            return self.system_prompt_template.max_context_tokens
        return 800  # Fallback padrão


class Faq(TimeStampedModel):
    """
    Perguntas frequentes por convênio.
    
    FAQs são respostas pré-cadastradas para dúvidas comuns,
    oferecendo resposta mais rápida que o chat IA.
    """
    convenio = models.ForeignKey(
        Convenio,
        on_delete=models.CASCADE,
        related_name="faqs",
        verbose_name='convênio',
        help_text='Convênio ao qual esta FAQ pertence'
    )
    area = models.ForeignKey(
        Area,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="faqs",
        verbose_name='área',
        help_text='Área específica (deixe vazio para todas as áreas)'
    )
    category = models.CharField(
        'categoria',
        max_length=50,
        blank=True,
        choices=[
            ('cobertura', 'Cobertura de Exames'),
            ('autorizacao', 'Autorização'),
            ('documentos', 'Documentos'),
            ('prazos', 'Prazos e Validades'),
            ('planos', 'Planos'),
            ('outros', 'Outros'),
        ],
        help_text='Categoria para organização'
    )
    question = models.CharField(
        'pergunta',
        max_length=255,
        db_index=True,
        help_text='Pergunta clara e objetiva'
    )
    answer = RichTextField(
        'resposta',
        help_text='Use as ferramentas para formatar (negrito, listas, links)'
    )
    keywords = models.CharField(
        'palavras-chave',
        max_length=255,
        blank=True,
        help_text='Palavras-chave separadas por vírgula para facilitar busca'
    )
    order = models.PositiveIntegerField(
        'ordem',
        default=0,
        help_text='Ordem de exibição (menor = primeiro)'
    )
    active = models.BooleanField(
        'ativo',
        default=True,
        db_index=True,
        help_text='Desmarque para desativar sem excluir'
    )
    view_count = models.PositiveIntegerField(
        'visualizações',
        default=0,
        editable=False,
        help_text='Número de vezes que esta FAQ foi visualizada'
    )

    class Meta:
        verbose_name = "FAQ"
        verbose_name_plural = "FAQs"
        ordering = ["convenio", "order", "question"]
        indexes = [
            models.Index(fields=['convenio', 'active', 'order']),
            models.Index(fields=['area', 'active']),
            models.Index(fields=['category']),
        ]

    def __str__(self) -> str:
        prefix = f"[{self.area.code}] " if self.area else ""
        return f"{self.convenio.name} - {prefix}{self.question[:40]}"
    
    def increment_view_count(self):
        """Incrementa contador de visualizações."""
        self.view_count += 1
        self.save(update_fields=['view_count'])


# ============================================
# BASE DE CONHECIMENTO
# ============================================

class ChunkTemplate(models.Model):
    """
    Templates dos 14 chunks padrão obrigatórios.
    
    Define a estrutura base de conhecimento que cada convênio deve ter.
    Utilizado para criar chunks iniciais via ação do admin.
    """
    order = models.PositiveIntegerField(
        'ordem',
        unique=True,
        validators=[
            MinValueValidator(1),
            MaxValueValidator(14)
        ],
        help_text='Ordem do chunk (1-14)'
    )
    title = models.CharField(
        'título',
        max_length=200,
        help_text='Título do chunk (ex: Definição do Convênio)'
    )
    category = models.CharField(
        'categoria',
        max_length=100,
        choices=[
            ('definicoes', 'Definições'),
            ('exames', 'Exames'),
            ('autorizacao', 'Autorização'),
            ('regras', 'Regras'),
            ('unidades', 'Unidades'),
            ('planos', 'Planos'),
        ],
        db_index=True,
        help_text='Categoria temática do chunk'
    )
    description = models.TextField(
        'descrição',
        help_text='Orientação sobre o que deve conter este chunk'
    )
    placeholder_content = models.TextField(
        'conteúdo exemplo',
        blank=True,
        help_text='Template/exemplo de preenchimento'
    )
    expected_tokens = models.PositiveIntegerField(
        'tokens esperados',
        default=200,
        help_text='Estimativa de tokens para este chunk (orientativo)'
    )
    is_required = models.BooleanField(
        'obrigatório',
        default=True,
        help_text='Se este chunk é obrigatório para o convênio'
    )
    active = models.BooleanField(
        'ativo',
        default=True,
        help_text='Templates inativos não aparecem na criação automática'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Template de Chunk"
        verbose_name_plural = "Templates de Chunks"
        ordering = ['order']
        indexes = [
            models.Index(fields=['category', 'active']),
        ]
    
    def __str__(self):
        return f"{self.order}. {self.title}"


class KnowledgeChunk(TimeStampedModel):
    """
    Blocos de conhecimento com embeddings vetoriais.
    
    Cada chunk representa uma unidade de informação sobre um convênio,
    vetorizada para busca semântica via RAG.
    """
    # === RELACIONAMENTOS ===
    convenio = models.ForeignKey(
        Convenio,
        on_delete=models.CASCADE,
        related_name='knowledge_chunks',
        verbose_name='convênio',
        help_text='Convênio ao qual este conhecimento pertence'
    )
    area = models.ForeignKey(
        Area,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='knowledge_chunks',
        verbose_name='área',
        help_text='Área específica (opcional, deixe vazio para geral)'
    )
    template = models.ForeignKey(
        ChunkTemplate,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='chunks',
        verbose_name='template',
        help_text='Template base (chunks padrão 1-14)'
    )
    
    # === CONTEÚDO ===
    title = models.CharField(
        'título',
        max_length=200,
        db_index=True,
        help_text='Título descritivo do chunk'
    )
    content = RichTextField(
        'conteúdo',
        blank=True,
        help_text='Conteúdo completo do conhecimento'
    )
    content_hash = models.CharField(
        'hash do conteúdo',
        max_length=64,
        blank=True,
        editable=False,
        help_text='SHA256 do conteúdo (para detectar alterações)'
    )
    tags = models.CharField(
        'tags',
        max_length=255,
        blank=True,
        help_text='Tags separadas por vírgula (ex: cobertura, exames, densitometria)'
    )
    active = models.BooleanField(
        'ativo',
        default=True,
        db_index=True,
        help_text='Chunks inativos não são usados na busca'
    )
    
    # === AUTO-CHUNKING (mantido para compatibilidade) ===
    disable_auto_chunking = models.BooleanField(
        'desabilitar auto-chunking',
        default=True,
        help_text='Se marcado, não divide automaticamente em chunks menores'
    )
    is_source = models.BooleanField(
        'é fonte',
        default=False,
        editable=False,
        help_text='Indica se este é um documento fonte dividido'
    )
    source_chunk = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='derived_chunks',
        verbose_name='chunk fonte',
        help_text='Chunk fonte do qual este foi derivado'
    )
    chunk_index = models.PositiveIntegerField(
        'índice do chunk',
        default=0,
        help_text='Ordem do chunk derivado'
    )
    
    # === EMBEDDINGS ===
    embedding = VectorField(
        dimensions=1536,
        null=True,
        blank=True,
        help_text='Vetor de embedding (text-embedding-3-small)'
    )
    embedding_model = models.CharField(
        'modelo de embedding',
        max_length=100,
        blank=True,
        default=OPENAI_EMBEDDING_MODEL,
        help_text='Modelo utilizado para gerar o embedding'
    )
    embedding_generated_at = models.DateTimeField(
        'embedding gerado em',
        null=True,
        blank=True,
        db_index=True,
        help_text='Data/hora de geração do embedding'
    )
    embedding_cost_cents = models.DecimalField(
        'custo do embedding (centavos)',
        max_digits=10,
        decimal_places=6,
        null=True,
        blank=True,
        editable=False,
        help_text='Custo em centavos de USD para gerar este embedding'
    )
    
    # === MÉTRICAS DE USO ===
    retrieval_count = models.PositiveIntegerField(
        'vezes recuperado',
        default=0,
        editable=False,
        help_text='Quantas vezes este chunk foi retornado em buscas'
    )
    used_in_context_count = models.PositiveIntegerField(
        'vezes usado em contexto',
        default=0,
        editable=False,
        help_text='Quantas vezes foi incluído no contexto da LLM'
    )
    avg_similarity_score = models.FloatField(
        'similaridade média',
        null=True,
        blank=True,
        editable=False,
        help_text='Score médio de similaridade quando recuperado'
    )

    class Meta:
        verbose_name = "Bloco de conhecimento"
        verbose_name_plural = "Blocos de conhecimento"
        ordering = ["convenio__name", "template__order", "title"]
        indexes = [
            models.Index(fields=["convenio", "area"]),
            models.Index(fields=["active"]),
            models.Index(fields=["template"]),
            models.Index(fields=["convenio", "active"]),
            models.Index(fields=["embedding_generated_at"]),
            models.Index(fields=["-retrieval_count"]),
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
    
    def save(self, *args, **kwargs):
        """Override save para gerar hash do conteúdo."""
        self.content_hash = hashlib.sha256(
            self.content.encode('utf-8')
        ).hexdigest()
        super().save(*args, **kwargs)
    
    @property
    def has_embedding(self) -> bool:
        """Verifica se o chunk possui embedding gerado."""
        return self.embedding is not None and len(self.embedding) > 0 if self.embedding is not None else False
    
    @property
    def token_count(self) -> int:
        """Estimativa de tokens do conteúdo (1 token ≈ 4 chars)."""
        return len(self.content) // 4
    
    def increment_retrieval_stats(self, similarity_score: float, used_in_context: bool):
        """
        Incrementa estatísticas de uso do chunk.
        
        Args:
            similarity_score: Score de similaridade da busca (0-1)
            used_in_context: Se foi incluído no contexto da LLM
        """
        self.retrieval_count += 1
        if used_in_context:
            self.used_in_context_count += 1
        
        # Atualiza média de similaridade
        if self.avg_similarity_score is None:
            self.avg_similarity_score = similarity_score
        else:
            # Média móvel
            total = self.retrieval_count
            self.avg_similarity_score = (
                (self.avg_similarity_score * (total - 1) + similarity_score) / total
            )
        
        self.save(update_fields=[
            'retrieval_count',
            'used_in_context_count',
            'avg_similarity_score'
        ])
    
    def generate_embedding(self):
        """
        Gera embedding do chunk usando OpenAI API.
        
        Combina título + conteúdo e gera vetor de 1536 dimensões
        usando text-embedding-3-small.
        """
        from django.conf import settings
        from django.utils import timezone
        import logging
        from openai import OpenAI
        
        logger = logging.getLogger(__name__)
        
        if not self.content:
            logger.warning(f"Chunk {self.id} sem conteúdo, pulando embedding")
            return False
        
        if not settings.OPENAI_API_KEY:
            logger.error("OPENAI_API_KEY não configurada")
            return False
        
        try:
            # Inicializa cliente OpenAI
            client = OpenAI(
                api_key=settings.OPENAI_API_KEY,
                timeout=30.0,
                max_retries=2
            )
            
            # Combina título + conteúdo
            text = f"{self.title}\n\n{self.content}"
            
            # Gera embedding
            response = client.embeddings.create(
                model="text-embedding-3-small",
                input=text,
                encoding_format="float"
            )
            
            # Salva embedding
            self.embedding = response.data[0].embedding
            self.embedding_generated_at = timezone.now()
            self.save(update_fields=['embedding', 'embedding_generated_at'])
            
            logger.info(f"Embedding gerado para chunk {self.id}: {self.title}")
            return True
            
        except Exception as e:
            logger.error(f"Erro ao gerar embedding para chunk {self.id}: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return False


# ============================================
# CHAT E MÉTRICAS
# ============================================

class ChatSession(TimeStampedModel):
    """
    Sessões de conversa com o assistente IA.
    
    Agrupa mensagens de uma conversa contínua entre usuário e bot.
    """
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="chat_sessions",
        verbose_name='usuário',
        help_text='Usuário que iniciou a sessão'
    )
    convenio = models.ForeignKey(
        Convenio,
        on_delete=models.PROTECT,
        related_name="chat_sessions",
        verbose_name='convênio',
        help_text='Convênio selecionado para esta sessão'
    )
    area = models.ForeignKey(
        Area,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="chat_sessions",
        verbose_name='área',
        help_text='Área selecionada (opcional)'
    )
    session_id = models.UUIDField(
        'ID da sessão',
        default=uuid.uuid4,
        unique=True,
        editable=False,
        help_text='Identificador único da sessão (UUID)'
    )
    started_at = models.DateTimeField(
        'iniciada em',
        auto_now_add=True,
        db_index=True,
        help_text='Data/hora de início da sessão'
    )
    ended_at = models.DateTimeField(
        'encerrada em',
        null=True,
        blank=True,
        help_text='Data/hora de encerramento (null = ativa)'
    )
    last_activity_at = models.DateTimeField(
        'última atividade em',
        auto_now=True,
        db_index=True,
        help_text='Data/hora da última mensagem'
    )
    is_active = models.BooleanField(
        'ativa',
        default=True,
        db_index=True,
        help_text='Se a sessão está ativa (timeout após 30min)'
    )
    user_agent = models.CharField(
        'user agent',
        max_length=255,
        blank=True,
        help_text='User agent do navegador'
    )
    ip_address = models.GenericIPAddressField(
        'endereço IP',
        null=True,
        blank=True,
        help_text='IP do usuário (auditoria)'
    )

    class Meta:
        verbose_name = "Sessão de chat"
        verbose_name_plural = "Sessões de chat"
        ordering = ["-started_at"]
        indexes = [
            models.Index(fields=['user', '-started_at']),
            models.Index(fields=['convenio', '-started_at']),
            models.Index(fields=['is_active', '-last_activity_at']),
            models.Index(fields=['session_id']),
        ]

    def __str__(self) -> str:
        return f"Sessão #{self.pk} - {self.user.username} ({self.convenio.name})"
    
    @property
    def duration(self):
        """Retorna duração da sessão em segundos."""
        end = self.ended_at or timezone.now()
        return (end - self.started_at).total_seconds()
    
    @property
    def message_count(self) -> int:
        """Retorna número de mensagens na sessão."""
        return self.messages.count()
    
    def get_metrics_summary(self) -> dict:
        """
        Retorna métricas agregadas da sessão.
        
        Returns:
            dict: Dicionário com métricas agregadas
        """
        from django.db.models import Count, Sum, Avg
        
        metrics = ChatMetrics.objects.filter(
            message__session=self
        ).aggregate(
            total_messages=Count('message'),
            total_cost_cents=Sum('total_cost_cents'),
            avg_latency_ms=Avg('total_latency_ms'),
            total_tokens=Sum('llm_total_tokens'),
            total_chunks_retrieved=Sum('chunks_retrieved'),
            avg_similarity=Avg('avg_similarity_score'),
        )
        
        return {
            'total_messages': metrics['total_messages'] or 0,
            'total_cost_usd': float(metrics['total_cost_cents'] or 0) / 100,
            'avg_latency_ms': int(metrics['avg_latency_ms'] or 0),
            'total_tokens': metrics['total_tokens'] or 0,
            'total_chunks_retrieved': metrics['total_chunks_retrieved'] or 0,
            'avg_similarity': float(metrics['avg_similarity'] or 0),
            'duration_seconds': int(self.duration),
        }
    
    def end_session(self):
        """Marca a sessão como encerrada."""
        self.ended_at = timezone.now()
        self.is_active = False
        self.save(update_fields=['ended_at', 'is_active', 'updated_at'])


class ChatMessage(TimeStampedModel):
    """
    Mensagens individuais em uma sessão de chat.
    
    Representa uma única interação (pergunta do usuário ou resposta do bot).
    """
    # Choices
    USER = "user"
    BOT = "bot"
    SYSTEM = "system"
    MESSAGE_TYPES = [
        (USER, "Usuário"),
        (BOT, "Assistente"),
        (SYSTEM, "Sistema"),
    ]

    session = models.ForeignKey(
        ChatSession,
        on_delete=models.CASCADE,
        related_name="messages",
        verbose_name='sessão',
        help_text='Sessão à qual esta mensagem pertence'
    )
    area = models.ForeignKey(
        'Area',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='messages',
        verbose_name='área',
        db_index=True,
        help_text='Área/unidade específica desta mensagem'
    )
    convenio = models.ForeignKey(
        'Convenio',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='messages',
        verbose_name='convênio',
        db_index=True,
        help_text='Convênio específico desta mensagem'
    )
    message_type = models.CharField(
        'tipo',
        max_length=10,
        choices=MESSAGE_TYPES,
        db_index=True,
        help_text='Tipo da mensagem'
    )
    content = models.TextField(
        'conteúdo',
        help_text='Conteúdo da mensagem'
    )
    content_length = models.PositiveIntegerField(
        'tamanho do conteúdo',
        default=0,
        editable=False,
        help_text='Número de caracteres (cache)'
    )
    model_name = models.CharField(
        'modelo',
        max_length=100,
        blank=True,
        help_text='Modelo usado (ex: gpt-4o-mini)'
    )
    total_tokens = models.PositiveIntegerField(
        'total de tokens',
        null=True,
        blank=True,
        help_text='Total de tokens (prompt + completion)'
    )
    had_context = models.BooleanField(
        'teve contexto',
        default=False,
        db_index=True,
        help_text='Se a resposta utilizou contexto da base'
    )
    used_default_answer = models.BooleanField(
        'usou resposta padrão',
        default=False,
        db_index=True,
        help_text='Se usou resposta padrão (sem contexto relevante)'
    )
    error_occurred = models.BooleanField(
        'erro ocorreu',
        default=False,
        db_index=True,
        help_text='Se houve erro ao processar esta mensagem'
    )
    error_message = models.TextField(
        'mensagem de erro',
        blank=True,
        help_text='Detalhes do erro (se houver)'
    )
    parent_message = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='replies',
        verbose_name='mensagem pai',
        help_text='Mensagem à qual esta é uma resposta (threading)'
    )

    class Meta:
        verbose_name = "Mensagem de chat"
        verbose_name_plural = "Mensagens de chat"
        ordering = ["created_at"]
        indexes = [
            models.Index(fields=['session', 'created_at']),
            models.Index(fields=['message_type', 'created_at']),
            models.Index(fields=['had_context']),
            models.Index(fields=['error_occurred']),
        ]

    def __str__(self) -> str:
        return f"[{self.get_message_type_display()}] {self.content[:40]}"
    
    def save(self, *args, **kwargs):
        """Override save para cachear tamanho do conteúdo."""
        self.content_length = len(self.content)
        super().save(*args, **kwargs)
    
    @property
    def is_user_message(self) -> bool:
        """Retorna True se é mensagem do usuário."""
        return self.message_type == self.USER
    
    @property
    def is_bot_message(self) -> bool:
        """Retorna True se é mensagem do bot."""
        return self.message_type == self.BOT


class ChatMetrics(models.Model):
    """
    Métricas detalhadas por mensagem do bot.
    
    Rastreia performance, custos e qualidade das respostas da IA.
    """
    message = models.OneToOneField(
        ChatMessage,
        on_delete=models.CASCADE,
        related_name='metrics',
        primary_key=True,
        verbose_name='mensagem',
        help_text='Mensagem à qual estas métricas pertencem'
    )
    
    # === LATÊNCIA (milissegundos) ===
    embedding_latency_ms = models.PositiveIntegerField(
        'latência embedding (ms)',
        null=True,
        blank=True,
        help_text='Tempo para gerar embedding da query'
    )
    search_latency_ms = models.PositiveIntegerField(
        'latência busca (ms)',
        null=True,
        blank=True,
        help_text='Tempo de busca vetorial no PostgreSQL'
    )
    context_build_latency_ms = models.PositiveIntegerField(
        'latência contexto (ms)',
        null=True,
        blank=True,
        help_text='Tempo para montar contexto dos chunks'
    )
    llm_latency_ms = models.PositiveIntegerField(
        'latência LLM (ms)',
        null=True,
        blank=True,
        help_text='Tempo de resposta da API OpenAI (GPT)'
    )
    total_latency_ms = models.PositiveIntegerField(
        'latência total (ms)',
        null=True,
        blank=True,
        db_index=True,
        help_text='Tempo total da requisição'
    )
    
    # === CUSTOS (centavos USD) ===
    embedding_cost_cents = models.DecimalField(
        'custo embedding (¢)',
        max_digits=10,
        decimal_places=6,
        null=True,
        blank=True,
        help_text='Custo do embedding (text-embedding-3-small)'
    )
    llm_cost_cents = models.DecimalField(
        'custo LLM (¢)',
        max_digits=10,
        decimal_places=6,
        null=True,
        blank=True,
        help_text='Custo da chamada LLM'
    )
    total_cost_cents = models.DecimalField(
        'custo total (¢)',
        max_digits=10,
        decimal_places=6,
        null=True,
        blank=True,
        db_index=True,
        help_text='Custo total (embedding + LLM)'
    )
    
    # === TOKENS ===
    llm_prompt_tokens = models.PositiveIntegerField(
        'tokens prompt',
        null=True,
        blank=True,
        help_text='Tokens enviados para o modelo'
    )
    llm_completion_tokens = models.PositiveIntegerField(
        'tokens completion',
        null=True,
        blank=True,
        help_text='Tokens gerados pelo modelo'
    )
    llm_total_tokens = models.PositiveIntegerField(
        'tokens total',
        null=True,
        blank=True,
        db_index=True,
        help_text='Total de tokens (prompt + completion)'
    )
    
    # === RETRIEVAL ===
    chunks_retrieved = models.PositiveIntegerField(
        'chunks recuperados',
        default=0,
        help_text='Número de chunks retornados pela busca'
    )
    chunks_in_context = models.PositiveIntegerField(
        'chunks no contexto',
        default=0,
        help_text='Chunks efetivamente usados no contexto'
    )
    retrieval_top_k = models.PositiveIntegerField(
        'top K usado',
        default=DEFAULT_RETRIEVAL_TOP_K,
        help_text='Parâmetro top_k usado na busca'
    )
    retrieval_threshold = models.FloatField(
        'threshold usado',
        default=DEFAULT_RETRIEVAL_THRESHOLD,
        help_text='Threshold de similaridade usado'
    )
    avg_similarity_score = models.FloatField(
        'similaridade média',
        null=True,
        blank=True,
        db_index=True,
        help_text='Média de similaridade dos chunks retornados'
    )
    max_similarity_score = models.FloatField(
        'similaridade máxima',
        null=True,
        blank=True,
        help_text='Maior score de similaridade encontrado'
    )
    min_similarity_score = models.FloatField(
        'similaridade mínima',
        null=True,
        blank=True,
        help_text='Menor score de similaridade dos chunks usados'
    )
    
    # === METADADOS ===
    model_version = models.CharField(
        'versão do modelo',
        max_length=50,
        blank=True,
        db_index=True,
        help_text='Versão do modelo (ex: gpt-4o-mini-2024-07-18)'
    )
    embedding_model_version = models.CharField(
        'versão embedding',
        max_length=50,
        default=OPENAI_EMBEDDING_MODEL,
        help_text='Modelo de embedding usado'
    )
    temperature = models.FloatField(
        'temperatura',
        null=True,
        blank=True,
        help_text='Temperatura usada na geração (0-2)'
    )
    max_tokens = models.PositiveIntegerField(
        'max tokens',
        null=True,
        blank=True,
        help_text='Limite de tokens para completion'
    )
    
    # === QUALIDADE ===
    user_feedback = models.SmallIntegerField(
        'feedback',
        null=True,
        blank=True,
        choices=[
            (-1, 'Negativo 👎'),
            (0, 'Neutro'),
            (1, 'Positivo 👍'),
        ],
        help_text='Feedback do usuário sobre a resposta'
    )
    
    created_at = models.DateTimeField(
        'criado em',
        auto_now_add=True,
        db_index=True
    )
    
    class Meta:
        verbose_name = "Métrica de Chat"
        verbose_name_plural = "Métricas de Chat"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['-total_latency_ms']),
            models.Index(fields=['-total_cost_cents']),
            models.Index(fields=['-llm_total_tokens']),
            models.Index(fields=['model_version', '-created_at']),
            models.Index(fields=['user_feedback']),
        ]
    
    def __str__(self):
        return f"Metrics for Message {self.message_id}"
    
    @property
    def total_cost_usd(self) -> float:
        """Retorna custo total em USD."""
        if self.total_cost_cents:
            return float(self.total_cost_cents) / 100
        return 0.0
    
    @property
    def embedding_cost_usd(self) -> float:
        """Retorna custo de embedding em USD."""
        if self.embedding_cost_cents:
            return float(self.embedding_cost_cents) / 100
        return 0.0
    
    @property
    def llm_cost_usd(self) -> float:
        """Retorna custo LLM em USD."""
        if self.llm_cost_cents:
            return float(self.llm_cost_cents) / 100
        return 0.0
    
    @property
    def latency_breakdown(self) -> dict:
        """Retorna breakdown percentual de latência."""
        if not self.total_latency_ms:
            return {}
        
        total = self.total_latency_ms
        return {
            'embedding_pct': (self.embedding_latency_ms or 0) / total * 100,
            'search_pct': (self.search_latency_ms or 0) / total * 100,
            'context_pct': (self.context_build_latency_ms or 0) / total * 100,
            'llm_pct': (self.llm_latency_ms or 0) / total * 100,
        }
    
    @property
    def is_slow(self) -> bool:
        """Retorna True se a resposta foi lenta (>5s)."""
        return (self.total_latency_ms or 0) > 5000
    
    @property
    def is_expensive(self) -> bool:
        """Retorna True se a resposta foi cara (>$0.01)."""
        return self.total_cost_usd > 0.01


# ============================================
# VÍDEOS
# ============================================

class Video(TimeStampedModel):
    """
    Vídeos gerenciáveis pelo admin para exibição na página de vídeos.
    
    Permite upload de arquivo ou URL externa (YouTube, Vimeo, etc).
    """
    title = models.CharField(
        'título',
        max_length=200,
        help_text='Título do vídeo exibido no card'
    )
    description = models.TextField(
        'descrição',
        blank=True,
        help_text='Descrição opcional do vídeo'
    )
    video_file = models.FileField(
        'arquivo de vídeo',
        upload_to='videos/',
        blank=True,
        null=True,
        help_text='Upload de arquivo de vídeo (MP4, WebM, etc)'
    )
    video_url = models.URLField(
        'URL do vídeo',
        blank=True,
        help_text='URL externa do vídeo (YouTube, Vimeo, etc)'
    )
    thumbnail = models.ImageField(
        'miniatura',
        upload_to='videos/thumbnails/',
        blank=True,
        null=True,
        help_text='Imagem de capa do vídeo (opcional)'
    )
    order = models.PositiveIntegerField(
        'ordem',
        default=0,
        help_text='Ordem de exibição (menor aparece primeiro)'
    )
    active = models.BooleanField(
        'ativo',
        default=True,
        help_text='Se marcado, o vídeo será exibido na página'
    )
    
    class Meta:
        db_table = 'core_video'
        verbose_name = 'vídeo'
        verbose_name_plural = 'vídeos'
        ordering = ['order', '-created_at']
    
    def __str__(self):
        return self.title
    
    def clean(self):
        """Validação: deve ter arquivo OU URL, não ambos."""
        from django.core.exceptions import ValidationError
        
        if not self.video_file and not self.video_url:
            raise ValidationError('Você deve fornecer um arquivo de vídeo OU uma URL.')
        
        if self.video_file and self.video_url:
            raise ValidationError('Forneça apenas um: arquivo de vídeo OU URL (não ambos).')
    
    @property
    def is_external(self):
        """Retorna True se o vídeo é externo (URL)."""
        return bool(self.video_url)
    
    @property
    def embed_url(self):
        """Converte URL do YouTube/Vimeo para formato embed."""
        if not self.video_url:
            return None
        
        url = self.video_url
        
        # YouTube
        if 'youtube.com/watch?v=' in url:
            video_id = url.split('watch?v=')[1].split('&')[0]
            return f'https://www.youtube.com/embed/{video_id}'
        elif 'youtu.be/' in url:
            video_id = url.split('youtu.be/')[1].split('?')[0]
            return f'https://www.youtube.com/embed/{video_id}'
        
        # Vimeo
        elif 'vimeo.com/' in url:
            video_id = url.split('vimeo.com/')[1].split('?')[0]
            return f'https://player.vimeo.com/video/{video_id}'
        
        # Retorna URL original se não for YouTube/Vimeo
        return url


# ============================================
# MÉTRICAS AGREGADAS
# ============================================

# Importar modelo de métricas agregadas
from .models_metricas import MetricasAgregadas
