"""
Mixins para Django Admin - BOT FEMME INOVA.
"""
Mixins para Django Admin.

Fornece funcionalidades reutilizáveis para classes Admin.
"""

from django.utils.html import format_html
from django.urls import reverse


class ReadOnlyAdminMixin:
    """
    Mixin que torna o admin read-only.
    
    Útil para models que devem ser visualizados mas não editados via admin.
    """
    
    def has_add_permission(self, request):
        """Desabilita adição."""
        return False
    
    def has_change_permission(self, request, obj=None):
        """Permite visualização mas não edição."""
        return True
    
    def has_delete_permission(self, request, obj=None):
        """Desabilita exclusão."""
        return False


class EmbeddingStatusMixin:
    """
    Mixin para exibir status de embedding com botões de ação.
    
    Reutilizável em inlines de KnowledgeChunk.
    """
    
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
            # Não tem embedding - mostra botão GERAR
            if not obj.content:
                return format_html('<span class="status-muted">⚠️ Sem conteúdo</span>')
            
            url = reverse('admin:core_knowledgechunk_change', args=[obj.pk])
            return format_html(
                '<span class="status-error">✗ Não gerado</span> '
                '<a href="{}?generate_embedding=1" class="button btn-generate">'
                '🔄 Gerar</a>',
                url
            )
    
    embedding_status.short_description = 'Embedding'
