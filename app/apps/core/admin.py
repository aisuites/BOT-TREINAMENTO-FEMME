"""
Django Admin configuration para BOT FEMME INOVA.

Registra todos os models com interfaces customizadas, filtros,
buscas e ações em lote para gestão de conteúdo.
"""

from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from django.contrib import messages
import logging

from .models import (
    SystemPromptTemplate,
    Area, Convenio, Faq,
    ChunkTemplate, KnowledgeChunk,
    ChatSession, ChatMessage, ChatMetrics,
    Video
)

logger = logging.getLogger(__name__)


# ============================================
# SYSTEM PROMPT TEMPLATES
# ============================================

@admin.register(SystemPromptTemplate)
class SystemPromptTemplateAdmin(admin.ModelAdmin):
    """Admin para Templates de System Prompt."""
    
    list_display = ['name', 'version', 'is_default_badge', 'active', 'updated_at']
    list_filter = ['is_default', 'active', 'created_at']
    search_fields = ['name', 'description', 'content']
    list_editable = ['active']
    ordering = ['-is_default', 'name']
    
    fieldsets = (
        ('Identificação', {
            'fields': ('name', 'version', 'description')
        }),
        ('Conteúdo do Prompt', {
            'fields': ('content',),
            'description': (
                'Variáveis disponíveis: {convenio_name}, {portal_url}, '
                '{plans_url}, {contact_email}, {contact_phone}, {updated_at}'
            )
        }),
        ('Configurações de RAG (Retrieval)', {
            'fields': ('retrieval_top_k', 'retrieval_threshold', 'max_context_tokens'),
            'description': 'Parâmetros padrão para busca semântica e geração de respostas'
        }),
        ('Configurações', {
            'fields': ('is_default', 'active')
        }),
        ('Auditoria', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ['created_at', 'updated_at']
    
    def is_default_badge(self, obj):
        """Badge indicando se é o template padrão."""
        if obj.is_default:
            return format_html(
                '<span style="background-color: #2ecc71; color: white; '
                'padding: 3px 8px; border-radius: 3px; font-size: 10px; '
                'font-weight: 600;">PADRÃO</span>'
            )
        return format_html('<span style="color: #95a5a6;">-</span>')
    is_default_badge.short_description = 'Padrão'


# ============================================
# CONVÊNIOS E ÁREAS
# ============================================

@admin.register(Area)
class AreaAdmin(admin.ModelAdmin):
    """Admin para Áreas de atuação."""
    
    list_display = ['name', 'code', 'order', 'active', 'created_at']
    list_filter = ['active', 'created_at']
    search_fields = ['name', 'description']
    list_editable = ['order', 'active']
    ordering = ['order', 'name']
    
    fieldsets = (
        ('Informações Básicas', {
            'fields': ('name', 'code', 'description')
        }),
        ('Configurações', {
            'fields': ('order', 'active')
        }),
        ('Auditoria', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Convenio)
class ConvenioAdmin(admin.ModelAdmin):
    """Admin para Convênios médicos."""
    
    def has_module_permission(self, request):
        """Apenas superuser e grupo TI podem acessar o admin."""
        return request.user.is_superuser or request.user.groups.filter(name='TI').exists()
    
    list_display = [
        'name', 'code', 'active',
        'completion_display', 'embedding_display',
        'total_chunks_display', 'total_faqs_display',
        'knowledge_base_updated_at'
    ]
    list_filter = ['active', 'knowledge_base_updated_at', 'created_at']
    search_fields = ['name', 'description']
    
    fieldsets = (
        ('Informações Básicas', {
            'fields': ('name', 'code', 'description', 'active')
        }),
        ('Contato', {
            'fields': ('contact_email', 'contact_phone')
        }),
        ('URLs e Metadados', {
            'fields': ('portal_url', 'plans_url', 'knowledge_base_updated_at')
        }),
        ('System Prompt e Configurações de IA', {
            'fields': (
                'system_prompt_template', 
                'custom_system_prompt',
                'retrieval_top_k', 
                'retrieval_threshold',
                'max_context_tokens'
            ),
            'classes': ('collapse',),
            'description': (
                'System Prompt - Template: usa um template global (recomendado). '
                'Custom Override: sobrescreve completamente o template (use apenas se necessário). '
                'Variáveis: {convenio_name}, {portal_url}, {plans_url}, {contact_email}, {contact_phone}, {updated_at}\n\n'
                'Configurações RAG (Override): deixe vazio para usar os valores do template selecionado'
            )
        }),
        ('Estatísticas', {
            'fields': ('total_chunks', 'total_faqs'),
            'classes': ('collapse',)
        }),
        ('Auditoria', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ['total_chunks', 'total_faqs', 'created_at', 'updated_at']
    
    actions = ['update_statistics', 'create_14_chunks']
    
    class StandardChunkInline(admin.StackedInline):
        """Chunks padrão baseados em templates (não deletáveis)."""
        model = KnowledgeChunk
        extra = 0
        can_delete = False
        fields = ['template', 'title', 'content', 'tags', 'active', 'embedding_status']
        readonly_fields = ['template', 'embedding_status']
        verbose_name = "Bloco de conhecimento"
        verbose_name_plural = "Blocos de conhecimento"
        
        def embedding_status(self, obj):
            """Mostra status do embedding com botão para gerar."""
            if not obj or not obj.pk:
                return '-'
            
            # Verifica se embedding existe
            has_embedding = obj.embedding is not None and len(obj.embedding) > 0 if obj.embedding is not None else False
            
            if has_embedding:
                # Já tem embedding - mostra botão REGERAR (laranja)
                url = reverse('admin:core_knowledgechunk_change', args=[obj.pk])
                return format_html(
                    '<span style="color: green; font-weight: bold;">✓ Gerado em {}</span> '
                    '<a href="{}?generate_embedding=1" class="button" style="margin-left: 10px; background-color: #f39c12; border-color: #e67e22;">'
                    '🔁 Regerar</a>',
                    obj.embedding_generated_at.strftime('%d/%m/%Y %H:%M') if obj.embedding_generated_at else 'N/A',
                    url
                )
            else:
                # Não tem embedding - mostra botão GERAR (azul)
                if not obj.content:
                    return format_html('<span style="color: #95a5a6;">⚠️ Sem conteúdo</span>')
                
                url = reverse('admin:core_knowledgechunk_change', args=[obj.pk])
                return format_html(
                    '<span style="color: red; font-weight: bold;">✗ Não gerado</span> '
                    '<a href="{}?generate_embedding=1" class="button" style="margin-left: 10px;">'
                    '🔄 Gerar</a>',
                    url
                )
        embedding_status.short_description = 'Embedding'
        
        class Meta:
            verbose_name = "Bloco de conhecimento"
            verbose_name_plural = "Blocos de conhecimento"
        
        def get_queryset(self, request):
            """Retorna apenas chunks com template, ordenados por template.order."""
            qs = super().get_queryset(request)
            return qs.filter(template__isnull=False).select_related('template').order_by('template__order')
        
        def has_add_permission(self, request, obj=None):
            """Não permite adicionar - usa action 'Criar 14 chunks padrão'."""
            return False
    
    class CustomChunkInline(admin.StackedInline):
        """Chunks específicos do convênio (sem template, deletáveis)."""
        model = KnowledgeChunk
        extra = 1
        can_delete = True
        fields = ['title', 'content', 'tags', 'area', 'active', 'embedding_status']
        readonly_fields = ['embedding_status']
        verbose_name = 'Bloco Específico'
        verbose_name_plural = '✨ Blocos de Conhecimento Específicos (exclusivos deste convênio)'
        
        def embedding_status(self, obj):
            """Mostra status do embedding com botão para gerar."""
            if not obj or not obj.pk:
                return '-'
            
            # Verifica se embedding existe
            has_embedding = obj.embedding is not None and len(obj.embedding) > 0 if obj.embedding is not None else False
            
            if has_embedding:
                # Já tem embedding - mostra botão REGERAR (laranja)
                url = reverse('admin:core_knowledgechunk_change', args=[obj.pk])
                return format_html(
                    '<span style="color: green; font-weight: bold;">✓ Gerado em {}</span> '
                    '<a href="{}?generate_embedding=1" class="button" style="margin-left: 10px; background-color: #f39c12; border-color: #e67e22;">'
                    '🔁 Regerar</a>',
                    obj.embedding_generated_at.strftime('%d/%m/%Y %H:%M') if obj.embedding_generated_at else 'N/A',
                    url
                )
            else:
                # Não tem embedding - mostra botão GERAR (azul)
                if not obj.content:
                    return format_html('<span style="color: #95a5a6;">⚠️ Sem conteúdo</span>')
                
                url = reverse('admin:core_knowledgechunk_change', args=[obj.pk])
                return format_html(
                    '<span style="color: red; font-weight: bold;">✗ Não gerado</span> '
                    '<a href="{}?generate_embedding=1" class="button" style="margin-left: 10px;">'
                    '🔄 Gerar</a>',
                    url
                )
        embedding_status.short_description = 'Embedding'
        
        def get_queryset(self, request):
            """Retorna apenas chunks sem template (específicos)."""
            qs = super().get_queryset(request)
            return qs.filter(template__isnull=True).order_by('-created_at')
        
        def has_add_permission(self, request, obj=None):
            """Permite adicionar chunks específicos."""
            return True
    
    inlines = [StandardChunkInline, CustomChunkInline]
    
    def get_form(self, request, obj=None, **kwargs):
        """Sincroniza chunks ao abrir convênio."""
        if obj:
            templates = ChunkTemplate.objects.filter(active=True).order_by('order')
            for template in templates:
                KnowledgeChunk.objects.get_or_create(
                    convenio=obj,
                    template=template,
                    defaults={
                        'title': template.title,
                        'content': template.placeholder_content or '',
                        'tags': template.category,
                        'active': False
                    }
                )
        return super().get_form(request, obj, **kwargs)
    
    def save_model(self, request, obj, form, change):
        """Cria chunks padrão ao salvar."""
        super().save_model(request, obj, form, change)
        
        # Criar chunks padrão baseados nos templates ativos
        templates = ChunkTemplate.objects.filter(active=True).order_by('order')
        for template in templates:
            KnowledgeChunk.objects.get_or_create(
                convenio=obj,
                template=template,
                defaults={
                    'title': template.title,
                    'content': template.placeholder_content or '',
                    'tags': template.category,
                    'active': False
                }
            )
    
    def completion_display(self, obj):
        """Percentual de conclusão."""
        percentage = obj.get_completion_percentage()
        if percentage == 100:
            color = '#4CAF50'
        elif percentage > 0:
            color = '#f39c12'
        else:
            color = '#e74c3c'
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}%</span>',
            color, percentage
        )
    completion_display.short_description = 'Conclusão'
    
    def embedding_display(self, obj):
        """Exibe contagem de embeddings gerados (ex: 5/6)."""
        # Conta TODOS os chunks (ativos e inativos)
        chunks = obj.knowledge_chunks.all()
        total = chunks.count()
        
        if total == 0:
            return format_html('<span style="color: #95a5a6;">-</span>')
        
        # Conta chunks com embedding (independente de estar ativo)
        with_embedding = sum(
            1 for chunk in chunks 
            if chunk.embedding is not None and len(chunk.embedding) > 0
        )
        
        # Define cor baseado no progresso
        if with_embedding == total:
            color = '#4CAF50'  # Verde - completo
            icon = '✓'
        elif with_embedding > 0:
            color = '#f39c12'  # Laranja - parcial
            icon = '◐'
        else:
            color = '#e74c3c'  # Vermelho - nenhum
            icon = '✗'
        
        return format_html(
            '<span style="color: {}; font-weight: bold;">{} {}/{}</span>',
            color, icon, with_embedding, total
        )
    embedding_display.short_description = 'Embedding'
    
    def total_chunks_display(self, obj):
        """Exibe total de chunks com link e badges por categoria."""
        count = obj.total_chunks
        if count == 0:
            return format_html('<span style="color: #95a5a6;">0 chunks</span>')
        
        url = reverse('admin:core_knowledgechunk_changelist') + f'?convenio__id__exact={obj.id}'
        
        # Buscar distribuição por categoria
        from django.db.models import Count
        chunks_by_cat = obj.knowledge_chunks.values('template__category').annotate(
            count=Count('id')
        ).order_by('template__category')
        
        colors = {
            'definicoes': '#3498db',
            'exames': '#2ecc71',
            'autorizacao': '#f39c12',
            'regras': '#e74c3c',
            'unidades': '#9b59b6',
            'planos': '#1abc9c',
        }
        
        badges = []
        for chunk in chunks_by_cat:
            cat = chunk['template__category']
            cat_count = chunk['count']
            if cat:  # Ignora chunks sem template
                color = colors.get(cat, '#95a5a6')
                # Primeira letra da categoria
                cat_short = cat[0].upper()
                badges.append(
                    f'<span style="background-color: {color}; color: white; '
                    f'padding: 1px 5px; border-radius: 2px; font-size: 9px; '
                    f'margin-left: 2px; font-weight: 600;">{cat_short}:{cat_count}</span>'
                )
        
        badges_html = ''.join(badges)
        return format_html(
            '<a href="{}" style="text-decoration: none;">{} chunks</a> {}',
            url, count, badges_html
        )
    total_chunks_display.short_description = 'Chunks'
    
    def total_faqs_display(self, obj):
        """Exibe total de FAQs com link."""
        count = obj.total_faqs
        if count > 0:
            url = reverse('admin:core_faq_changelist') + f'?convenio__id__exact={obj.id}'
            return format_html('<a href="{}">{} FAQs</a>', url, count)
        return '0 FAQs'
    total_faqs_display.short_description = 'FAQs'
    
    def update_statistics(self, request, queryset):
        """Atualiza estatísticas dos convênios selecionados."""
        count = 0
        for convenio in queryset:
            convenio.update_stats()
            count += 1
        self.message_user(request, f'{count} convênio(s) atualizado(s).')
    update_statistics.short_description = 'Atualizar estatísticas'
    
    def create_14_chunks(self, request, queryset):
        """Cria os 14 chunks padrão para os convênios selecionados."""
        from django.contrib import messages
        
        templates = ChunkTemplate.objects.filter(active=True).order_by('order')
        if templates.count() < 14:
            self.message_user(
                request, 
                'Erro: Menos de 14 templates ativos encontrados. Crie os templates primeiro.',
                level=messages.ERROR
            )
            return
        
        created_count = 0
        for convenio in queryset:
            for template in templates:
                # Verifica se já existe
                if not KnowledgeChunk.objects.filter(
                    convenio=convenio, 
                    template=template
                ).exists():
                    KnowledgeChunk.objects.create(
                        convenio=convenio,
                        template=template,
                        title=template.title,
                        content=template.placeholder_content or f'[Preencher: {template.description}]',
                        tags=template.category,
                        active=False  # Inativo até ser preenchido
                    )
                    created_count += 1
        
        self.message_user(request, f'{created_count} chunk(s) criado(s).')
    create_14_chunks.short_description = 'Criar 14 chunks padrão'


@admin.register(Faq)
class FaqAdmin(admin.ModelAdmin):
    """Admin para FAQs."""
    
    list_display = [
        'question_short', 'convenio', 'area', 
        'category', 'order', 'view_count', 'active', 'created_at'
    ]
    list_filter = ['convenio', 'area', 'category', 'active', 'created_at']
    search_fields = ['question', 'answer', 'keywords']
    list_editable = ['order', 'active']
    ordering = ['convenio', 'order', 'question']
    
    fieldsets = (
        ('Classificação', {
            'fields': ('convenio', 'area', 'category')
        }),
        ('Conteúdo', {
            'fields': ('question', 'answer', 'keywords')
        }),
        ('Configurações', {
            'fields': ('order', 'active')
        }),
        ('Métricas', {
            'fields': ('view_count',),
            'classes': ('collapse',)
        }),
        ('Auditoria', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ['view_count', 'created_at', 'updated_at']
    
    def question_short(self, obj):
        """Exibe pergunta truncada."""
        return obj.question[:60] + '...' if len(obj.question) > 60 else obj.question
    question_short.short_description = 'Pergunta'


# ============================================
# BASE DE CONHECIMENTO
# ============================================

class DerivedChunkInline(admin.TabularInline):
    """Inline para chunks derivados automaticamente."""
    model = KnowledgeChunk
    fk_name = 'source_chunk'
    extra = 0
    can_delete = False
    fields = ['chunk_index', 'title', 'content_preview', 'active']
    readonly_fields = ['chunk_index', 'title', 'content_preview']
    verbose_name = 'Chunk Derivado'
    verbose_name_plural = 'Chunks Derivados (Auto-chunking)'
    
    def content_preview(self, obj):
        """Preview do conteúdo do chunk derivado."""
        if not obj.content:
            return '-'
        preview = obj.content[:100] + '...' if len(obj.content) > 100 else obj.content
        return preview
    content_preview.short_description = 'Prévia do Conteúdo'
    
    def has_add_permission(self, request, obj=None):
        """Derivados são criados automaticamente."""
        return False


@admin.register(ChunkTemplate)
class ChunkTemplateAdmin(admin.ModelAdmin):
    """Admin para Templates de Chunks."""
    
    list_display = ['order', 'title', 'category_badge', 'is_required', 'active']
    list_filter = ['category', 'is_required', 'active']
    search_fields = ['title', 'description']
    list_editable = ['active']
    ordering = ['order']
    
    fieldsets = (
        ('Identificação', {
            'fields': ('order', 'title', 'category')
        }),
        ('Orientações', {
            'fields': ('description', 'placeholder_content', 'expected_tokens')
        }),
        ('Configurações', {
            'fields': ('is_required', 'active')
        }),
        ('Auditoria', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ['created_at', 'updated_at']
    
    def category_badge(self, obj):
        """Exibe categoria com badge colorida."""
        colors = {
            'definicoes': '#3498db',    # Azul
            'exames': '#2ecc71',        # Verde
            'autorizacao': '#f39c12',   # Laranja
            'regras': '#e74c3c',        # Vermelho
            'unidades': '#9b59b6',      # Roxo
            'planos': '#1abc9c',        # Turquesa
        }
        color = colors.get(obj.category, '#95a5a6')
        return format_html(
            '<span style="background-color: {}; color: white; '
            'padding: 3px 10px; border-radius: 3px; font-size: 11px; '
            'font-weight: 500;">{}</span>',
            color, obj.get_category_display()
        )
    category_badge.short_description = 'Categoria'


@admin.register(KnowledgeChunk)
class KnowledgeChunkAdmin(admin.ModelAdmin):
    """Admin para Chunks de Conhecimento."""
    
    change_list_template = 'admin/core/knowledgechunk_change_list.html'
    inlines = [DerivedChunkInline]
    
    list_display = [
        'title', 'convenio', 'template_badge', 'area',
        'embedding_badge', 'active', 'retrieval_count'
    ]
    list_filter = ['active', 'convenio', 'area', 'template__category', 'is_source']
    search_fields = ['title', 'content', 'tags']
    actions = ['generate_embeddings', 'regenerate_embeddings']
    
    def change_view(self, request, object_id, form_url='', extra_context=None):
        """Processa geração de embedding via GET parameter."""
        if request.GET.get('generate_embedding') == '1':
            try:
                chunk = self.get_object(request, object_id)
                if chunk and chunk.generate_embedding():
                    self.message_user(
                        request,
                        f'✅ Embedding gerado com sucesso para "{chunk.title}"!',
                        messages.SUCCESS
                    )
                else:
                    self.message_user(
                        request,
                        f'⚠️ Não foi possível gerar embedding. Verifique se o chunk tem conteúdo.',
                        messages.WARNING
                    )
            except Exception as e:
                self.message_user(
                    request,
                    f'❌ Erro ao gerar embedding: {str(e)}',
                    messages.ERROR
                )
            # Redireciona de volta para a página do convênio
            from django.shortcuts import redirect
            return redirect(f'/admin/core/convenio/{chunk.convenio.id}/change/')
        
        return super().change_view(request, object_id, form_url, extra_context)
    
    def template_badge(self, obj):
        """Exibe badge do template."""
        if not obj.template:
            return format_html('<span style="color: #95a5a6;">Específico</span>')
        
        colors = {
            'definicoes': '#3498db',
            'cobertura': '#2ecc71',
            'procedimentos': '#9b59b6',
            'atendimento': '#e67e22',
            'documentacao': '#e74c3c',
            'outros': '#95a5a6'
        }
        color = colors.get(obj.template.category, '#95a5a6')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 2px 8px; '
            'border-radius: 3px; font-size: 11px;">[{}] {}</span>',
            color, obj.template.order, obj.template.title
        )
    template_badge.short_description = 'Template'
    
    def embedding_badge(self, obj):
        """Exibe status do embedding com badge colorido."""
        # Verifica se embedding existe e não é None
        has_embedding = obj.embedding is not None and len(obj.embedding) > 0 if obj.embedding is not None else False
        
        if has_embedding:
            return format_html(
                '<span style="color: green; font-weight: bold;">✓ Gerado</span>'
            )
        else:
            return format_html(
                '<span style="color: red; font-weight: bold;">✗ Pendente</span>'
            )
    embedding_badge.short_description = 'Embedding'
    
    @admin.action(description='🔄 Gerar embeddings (apenas sem embedding)')
    def generate_embeddings_action(self, request, queryset):
        """Gera embeddings apenas para chunks que não têm."""
        import time
        
        # Filtra apenas chunks sem embedding e com conteúdo
        chunks_to_process = []
        for chunk in queryset:
            # Verifica se não tem embedding
            has_embedding = chunk.embedding is not None and len(chunk.embedding) > 0 if chunk.embedding is not None else False
            if not has_embedding and chunk.content:
                chunks_to_process.append(chunk)
        
        if not chunks_to_process:
            self.message_user(
                request,
                '⚠️ Nenhum chunk sem embedding encontrado (ou todos sem conteúdo).',
                messages.WARNING
            )
            return
        
        # Gera embeddings
        success_count = 0
        error_count = 0
        total = len(chunks_to_process)
        
        for chunk in chunks_to_process:
            try:
                if chunk.generate_embedding():
                    success_count += 1
                else:
                    error_count += 1
                # Rate limiting
                time.sleep(0.2)
            except Exception as e:
                error_count += 1
                import logging
                logger = logging.getLogger(__name__)
                logger.error(f'Erro ao gerar embedding para chunk {chunk.id}: {e}')
        
        # Mensagens de feedback
        if success_count > 0:
            self.message_user(
                request,
                f'✅ {success_count} embedding(s) gerado(s) com sucesso!',
                messages.SUCCESS
            )
        if error_count > 0:
            self.message_user(
                request,
                f'⚠️ {error_count} erro(s) ao gerar embeddings.',
                messages.WARNING
            )
        
        skipped = queryset.count() - total
        if skipped > 0:
            self.message_user(
                request,
                f'ℹ️ {skipped} chunk(s) pulado(s) (já tinham embedding ou sem conteúdo).',
                messages.INFO
            )
    
    fieldsets = (
        ('Informações Básicas', {
            'fields': ('convenio', 'area', 'template', 'title', 'content', 'tags', 'active')
        }),
        ('Auto-Chunking', {
            'fields': ('disable_auto_chunking', 'is_source', 'source_chunk', 'chunk_index'),
            'classes': ('collapse',)
        }),
        ('Embedding', {
            'fields': ('embedding_model', 'embedding_generated_at'),
            'classes': ('collapse',)
        }),
        ('Estatísticas', {
            'fields': ('retrieval_count', 'used_in_context_count', 'avg_similarity_score'),
            'classes': ('collapse',)
        }),
        ('Auditoria', {
            'fields': ('content_hash', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = [
        'is_source', 'content_hash', 'embedding_generated_at',
        'retrieval_count', 'used_in_context_count', 'avg_similarity_score',
        'created_at', 'updated_at'
    ]
    
    list_editable = ['active']
    ordering = ['convenio__name', 'template__order', 'title']
    
    def get_form(self, request, obj=None, **kwargs):
        """
        Sincroniza chunks ao abrir página de edição.
        
        Quando o admin abre um chunk para editar/visualizar, verifica se o convênio
        tem todos os chunks padrão criados. Se faltar algum (ex: novo template foi
        cadastrado), cria automaticamente.
        """
        if obj and obj.convenio:
            templates = ChunkTemplate.objects.filter(active=True).order_by('order')
            for template in templates:
                KnowledgeChunk.objects.get_or_create(
                    convenio=obj.convenio,
                    template=template,
                    defaults={
                        'title': template.title,
                        'content': template.placeholder_content or '',
                        'tags': template.category,
                        'active': False
                    }
                )
        return super().get_form(request, obj, **kwargs)
    
    fieldsets = (
        ('Classificação', {
            'fields': ('convenio', 'area', 'template')
        }),
        ('Conteúdo', {
            'fields': ('title', 'content', 'tags')
        }),
        ('Configurações', {
            'fields': ('active', 'disable_auto_chunking')
        }),
        ('Embeddings', {
            'fields': (
                'embedding_model',
                'embedding_generated_at',
                'embedding_cost_cents'
            ),
            'classes': ('collapse',)
        }),
        ('Métricas de Uso', {
            'fields': (
                'retrieval_count',
                'used_in_context_count',
                'avg_similarity_score'
            ),
            'classes': ('collapse',)
        }),
        ('Auto-chunking (Avançado)', {
            'fields': ('source_chunk', 'chunk_index'),
            'classes': ('collapse',),
            'description': 'Campos para chunks derivados de documentos maiores'
        }),
        ('Auditoria', {
            'fields': ('content_hash', 'is_source', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = [
        'content_hash', 'embedding_generated_at', 'embedding_cost_cents',
        'retrieval_count', 'used_in_context_count', 'avg_similarity_score',
        'is_source', 'created_at', 'updated_at'
    ]
    
    actions = ['generate_embeddings', 'activate_chunks', 'deactivate_chunks']
    
    def title_short(self, obj):
        """Exibe título truncado."""
        return obj.title[:50] + '...' if len(obj.title) > 50 else obj.title
    title_short.short_description = 'Título'
    
    def template_badge(self, obj):
        """Exibe template com badge colorida."""
        if not obj.template:
            return format_html('<span style="color: #95a5a6;">-</span>')
        
        colors = {
            'definicoes': '#3498db',
            'exames': '#2ecc71',
            'autorizacao': '#f39c12',
            'regras': '#e74c3c',
            'unidades': '#9b59b6',
            'planos': '#1abc9c',
        }
        color = colors.get(obj.template.category, '#95a5a6')
        return format_html(
            '<span style="background-color: {}; color: white; '
            'padding: 2px 8px; border-radius: 3px; font-size: 10px; '
            'font-weight: 500; margin-right: 4px;">#{}</span>'
            '<span style="color: #7f8c8d; font-size: 11px;">{}</span>',
            color, obj.template.order, obj.template.title[:30]
        )
    template_badge.short_description = 'Template'
    
    def has_embedding_display(self, obj):
        """Exibe status do embedding."""
        if obj.has_embedding:
            return format_html('<span style="color: green;">✓</span>')
        return format_html('<span style="color: red;">✗</span>')
    has_embedding_display.short_description = 'Embedding'
    
    def generate_embeddings(self, request, queryset):
        """Gera embeddings para os chunks selecionados."""
        import time
        
        # Filtra apenas chunks sem embedding e com conteúdo
        chunks_to_process = []
        for chunk in queryset:
            # Verifica se não tem embedding
            has_embedding = chunk.embedding is not None and len(chunk.embedding) > 0 if chunk.embedding is not None else False
            if not has_embedding and chunk.content:
                chunks_to_process.append(chunk)
        
        if not chunks_to_process:
            self.message_user(
                request,
                '⚠️ Nenhum chunk sem embedding encontrado (ou todos sem conteúdo).',
                messages.WARNING
            )
            return
        
        # Gera embeddings
        success_count = 0
        error_count = 0
        total = len(chunks_to_process)
        
        for chunk in chunks_to_process:
            try:
                if chunk.generate_embedding():
                    success_count += 1
                else:
                    error_count += 1
                # Rate limiting
                time.sleep(0.2)
            except Exception as e:
                error_count += 1
                import logging
                logger = logging.getLogger(__name__)
                logger.error(f'Erro ao gerar embedding para chunk {chunk.id}: {e}')
        
        # Mensagens de feedback
        if success_count > 0:
            self.message_user(
                request,
                f'✅ {success_count} embedding(s) gerado(s) com sucesso!',
                messages.SUCCESS
            )
        if error_count > 0:
            self.message_user(
                request,
                f'⚠️ {error_count} erro(s) ao gerar embeddings.',
                messages.WARNING
            )
        
        skipped = queryset.count() - total
        if skipped > 0:
            self.message_user(
                request,
                f'ℹ️ {skipped} chunk(s) pulado(s) (já tinham embedding ou sem conteúdo).',
                messages.INFO
            )
    generate_embeddings.short_description = '🔄 Gerar embeddings'
    
    def activate_chunks(self, request, queryset):
        """Ativa chunks selecionados."""
        count = queryset.update(active=True)
        self.message_user(request, f'{count} chunk(s) ativado(s).')
    activate_chunks.short_description = 'Ativar chunks'
    
    def deactivate_chunks(self, request, queryset):
        """Desativa chunks selecionados."""
        count = queryset.update(active=False)
        self.message_user(request, f'{count} chunk(s) desativado(s).')
    deactivate_chunks.short_description = 'Desativar chunks'


# ============================================
# CHAT E MÉTRICAS
# ============================================

@admin.register(ChatSession)
class ChatSessionAdmin(admin.ModelAdmin):
    """Admin para Sessões de Chat."""
    
    list_display = [
        'id', 'user', 'convenio', 'area',
        'message_count_display', 'duration_display',
        'started_at', 'is_active'
    ]
    list_filter = ['convenio', 'area', 'is_active', 'started_at']
    search_fields = ['user__username', 'user__email', 'session_id']
    ordering = ['-started_at']
    
    fieldsets = (
        ('Identificação', {
            'fields': ('session_id', 'user', 'convenio', 'area')
        }),
        ('Status', {
            'fields': ('is_active', 'started_at', 'ended_at', 'last_activity_at')
        }),
        ('Rastreamento', {
            'fields': ('user_agent', 'ip_address'),
            'classes': ('collapse',)
        }),
        ('Auditoria', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = [
        'session_id', 'started_at', 'ended_at', 
        'last_activity_at', 'created_at', 'updated_at'
    ]
    
    def message_count_display(self, obj):
        """Exibe contagem de mensagens com link."""
        count = obj.message_count
        if count > 0:
            url = reverse('admin:core_chatmessage_changelist') + f'?session__id__exact={obj.id}'
            return format_html('<a href="{}">{} msgs</a>', url, count)
        return '0 msgs'
    message_count_display.short_description = 'Mensagens'
    
    def duration_display(self, obj):
        """Exibe duração da sessão."""
        seconds = int(obj.duration)
        if seconds < 60:
            return f'{seconds}s'
        minutes = seconds // 60
        return f'{minutes}min'
    duration_display.short_description = 'Duração'


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    """Admin para Mensagens de Chat."""
    
    list_display = [
        'id', 'session_link', 'message_type',
        'content_preview', 'had_context',
        'error_occurred', 'created_at'
    ]
    list_filter = [
        'message_type', 'had_context', 
        'used_default_answer', 'error_occurred',
        'created_at'
    ]
    search_fields = ['content', 'error_message']
    ordering = ['-created_at']
    
    fieldsets = (
        ('Identificação', {
            'fields': ('session', 'message_type', 'parent_message')
        }),
        ('Conteúdo', {
            'fields': ('content',)
        }),
        ('Modelo e Tokens', {
            'fields': ('model_name', 'total_tokens')
        }),
        ('Flags', {
            'fields': ('had_context', 'used_default_answer', 'error_occurred')
        }),
        ('Erro', {
            'fields': ('error_message',),
            'classes': ('collapse',)
        }),
        ('Auditoria', {
            'fields': ('content_length', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ['content_length', 'created_at', 'updated_at']
    
    def session_link(self, obj):
        """Link para a sessão."""
        url = reverse('admin:core_chatsession_change', args=[obj.session.id])
        return format_html('<a href="{}">Sessão #{}</a>', url, obj.session.id)
    session_link.short_description = 'Sessão'
    
    def content_preview(self, obj):
        """Preview do conteúdo."""
        preview = obj.content[:60] + '...' if len(obj.content) > 60 else obj.content
        return preview
    content_preview.short_description = 'Conteúdo'


@admin.register(ChatMetrics)
class ChatMetricsAdmin(admin.ModelAdmin):
    """Admin para Métricas de Chat."""
    
    list_display = [
        'message', 'total_latency_display', 'total_cost_cents',
        'llm_total_tokens', 'chunks_retrieved', 'created_at'
    ]
    list_filter = [
        'model_version', 'user_feedback',
        'created_at'
    ]
    search_fields = ['message__content']
    ordering = ['-created_at']
    
    fieldsets = (
        ('Mensagem', {
            'fields': ('message',)
        }),
        ('Latência (ms)', {
            'fields': (
                'embedding_latency_ms',
                'search_latency_ms',
                'context_build_latency_ms',
                'llm_latency_ms',
                'total_latency_ms'
            )
        }),
        ('Custos (centavos USD)', {
            'fields': (
                'embedding_cost_cents',
                'llm_cost_cents',
                'total_cost_cents'
            )
        }),
        ('Tokens', {
            'fields': (
                'llm_prompt_tokens',
                'llm_completion_tokens',
                'llm_total_tokens'
            )
        }),
        ('Retrieval', {
            'fields': (
                'chunks_retrieved',
                'chunks_in_context',
                'retrieval_top_k',
                'retrieval_threshold',
                'avg_similarity_score',
                'max_similarity_score',
                'min_similarity_score'
            )
        }),
        ('Modelos', {
            'fields': (
                'model_version',
                'embedding_model_version',
                'temperature',
                'max_tokens'
            )
        }),
        ('Qualidade', {
            'fields': ('user_feedback',)
        }),
    )
    
    readonly_fields = [
        'embedding_latency_ms', 'search_latency_ms',
        'context_build_latency_ms', 'llm_latency_ms',
        'total_latency_ms', 'embedding_cost_cents',
        'llm_cost_cents', 'total_cost_cents',
        'created_at'
    ]
    
    def total_latency_display(self, obj):
        """Exibe latência com cor."""
        latency = obj.total_latency_ms or 0
        if latency < 2000:
            color = 'green'
        elif latency < 5000:
            color = 'orange'
        else:
            color = 'red'
        return format_html(
            '<span style="color: {};">{} ms</span>',
            color, latency
        )
    total_latency_display.short_description = 'Latência Total'
    


# ============================================
# VÍDEOS
# ============================================

@admin.register(Video)
class VideoAdmin(admin.ModelAdmin):
    """Admin para gerenciamento de vídeos."""
    
    list_display = ['title', 'video_type_display', 'order', 'active', 'created_at']
    list_filter = ['active', 'created_at']
    search_fields = ['title', 'description']
    list_editable = ['order', 'active']
    ordering = ['order', '-created_at']
    
    fieldsets = (
        ('Informações Básicas', {
            'fields': ('title', 'description', 'order', 'active')
        }),
        ('Vídeo', {
            'fields': ('video_file', 'video_url'),
            'description': 'Forneça UM dos dois: arquivo de vídeo OU URL (não ambos)'
        }),
        ('Miniatura (Opcional)', {
            'fields': ('thumbnail',),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = []
    
    def video_type_display(self, obj):
        """Exibe tipo de vídeo."""
        if obj.video_file:
            return format_html('<span style="color: blue;">📁 Upload</span>')
        elif obj.video_url:
            return format_html('<span style="color: green;">🔗 URL</span>')
        return format_html('<span style="color: gray;">-</span>')
    video_type_display.short_description = 'Tipo'
    
    def active_badge(self, obj):
        """Badge de status ativo/inativo."""
        if obj.active:
            return format_html('<span style="color: green;">✓ Ativo</span>')
        return format_html('<span style="color: red;">✗ Inativo</span>')
    active_badge.short_description = 'Status'
    
    def save_model(self, request, obj, form, change):
        """Validação ao salvar."""
        try:
            obj.full_clean()
            super().save_model(request, obj, form, change)
            messages.success(request, f'Vídeo "{obj.title}" salvo com sucesso!')
        except Exception as e:
            messages.error(request, f'Erro ao salvar: {str(e)}')
            raise


# ============================================
# CUSTOMIZAÇÃO DO ADMIN SITE
# ============================================

admin.site.site_header = 'BOT FEMME INOVA - Administração'
admin.site.site_title = 'BOT FEMME Admin'
admin.site.index_title = 'Central de Conhecimento com IA'
