"""
Signals para BOT FEMME INOVA.

Implementa auto-chunking: divide automaticamente chunks grandes (>800 chars)
em blocos menores para otimizar embeddings e retrieval.
"""

from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver
from .models import KnowledgeChunk


@receiver(pre_save, sender=KnowledgeChunk)
def check_auto_chunking(sender, instance, **kwargs):
    """
    Verifica se o chunk precisa ser dividido automaticamente.
    
    Se o conteúdo excede 800 caracteres e auto-chunking está habilitado,
    marca o chunk como fonte para posterior divisão.
    """
    if instance.disable_auto_chunking:
        return
    
    if instance.pk:
        try:
            old_instance = KnowledgeChunk.objects.get(pk=instance.pk)
            content_changed = old_instance.content != instance.content
        except KnowledgeChunk.DoesNotExist:
            content_changed = True
    else:
        content_changed = True
    
    if content_changed and len(instance.content) > 800 and not instance.is_source:
        instance.is_source = True


@receiver(post_save, sender=KnowledgeChunk)
def create_derived_chunks(sender, instance, created, **kwargs):
    """
    Cria chunks derivados automaticamente para chunks fonte.
    
    Divide o conteúdo em blocos de ~800 caracteres, preservando
    palavras completas quando possível.
    """
    if not instance.is_source or instance.disable_auto_chunking:
        return
    
    if len(instance.content) <= 800:
        return
    
    content = instance.content
    chunk_size = 800
    overlap = 50
    
    instance.knowledge_chunks.all().delete()
    
    chunks_created = 0
    start = 0
    
    while start < len(content):
        end = start + chunk_size
        
        if end < len(content):
            last_space = content.rfind(' ', start, end)
            if last_space > start + chunk_size // 2:
                end = last_space
        
        chunk_content = content[start:end].strip()
        
        if chunk_content:
            KnowledgeChunk.objects.create(
                convenio=instance.convenio,
                area=instance.area,
                template=instance.template,
                title=f"{instance.title} - Parte {chunks_created + 1}",
                content=chunk_content,
                tags=instance.tags,
                source_chunk=instance,
                chunk_index=chunks_created,
                active=instance.active,
                disable_auto_chunking=True
            )
            chunks_created += 1
        
        start = end - overlap if end < len(content) else end
        
        if start >= len(content):
            break
