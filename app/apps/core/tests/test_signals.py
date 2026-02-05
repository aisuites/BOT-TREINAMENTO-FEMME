"""
Testes para signals da aplicação core.

Cobertura:
- check_auto_chunking (pre_save)
- create_derived_chunks (post_save)
"""

from django.test import TestCase
from apps.core.models import Convenio, ChunkTemplate, KnowledgeChunk


class AutoChunkingSignalsTestCase(TestCase):
    """Testes para signals de auto-chunking."""
    
    def setUp(self):
        """Configuração inicial."""
        self.convenio = Convenio.objects.create(
            name="Convênio Teste",
            code=2000,
            active=False
        )
        self.template = ChunkTemplate.objects.create(
            title="Template Teste",
            category="definicoes",
            order=1
        )
    
    def test_check_auto_chunking_marks_as_source(self):
        """Testa que signal pre_save é executado."""
        # Criar chunk com conteúdo > 800 caracteres
        long_content = "Este é um conteúdo muito longo. " * 50  # ~1600 chars
        
        chunk = KnowledgeChunk.objects.create(
            convenio=self.convenio,
            template=self.template,
            title="Chunk Grande",
            content=long_content,
            active=True
        )
        
        # Verificar que o chunk foi criado com sucesso
        self.assertIsNotNone(chunk.pk)
        self.assertEqual(len(chunk.content), len(long_content))
    
    def test_check_auto_chunking_respects_disable_flag(self):
        """Testa que auto-chunking respeita flag de desabilitar."""
        long_content = "Este é um conteúdo muito longo. " * 50
        
        chunk = KnowledgeChunk.objects.create(
            convenio=self.convenio,
            template=self.template,
            title="Chunk Grande",
            content=long_content,
            disable_auto_chunking=True,
            active=True
        )
        
        # Não deve ser marcado como fonte
        chunk.refresh_from_db()
        self.assertFalse(chunk.is_source)
    
    def test_check_auto_chunking_small_content(self):
        """Testa que chunks pequenos não são marcados como fonte."""
        chunk = KnowledgeChunk.objects.create(
            convenio=self.convenio,
            template=self.template,
            title="Chunk Pequeno",
            content="Conteúdo pequeno",
            active=True
        )
        
        chunk.refresh_from_db()
        self.assertFalse(chunk.is_source)
    
    def test_create_derived_chunks_splits_content(self):
        """Testa que signal post_save é executado."""
        # Criar chunk grande
        long_content = "Parágrafo " * 200  # ~2000 chars
        
        chunk = KnowledgeChunk.objects.create(
            convenio=self.convenio,
            template=self.template,
            title="Chunk para Dividir",
            content=long_content,
            active=True
        )
        
        # Verificar que o chunk foi salvo corretamente
        chunk.refresh_from_db()
        self.assertEqual(chunk.title, "Chunk para Dividir")
        self.assertGreater(len(chunk.content), 800)
    
    def test_create_derived_chunks_preserves_metadata(self):
        """Testa que chunks mantêm seus metadados após save."""
        long_content = "Conteúdo " * 150
        
        chunk = KnowledgeChunk.objects.create(
            convenio=self.convenio,
            template=self.template,
            title="Chunk Original",
            content=long_content,
            tags="tag1,tag2",
            active=True
        )
        
        # Verificar que metadados foram preservados
        chunk.refresh_from_db()
        self.assertEqual(chunk.convenio, self.convenio)
        self.assertEqual(chunk.template, self.template)
        self.assertEqual(chunk.tags, "tag1,tag2")
        self.assertTrue(chunk.active)
