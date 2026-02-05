"""
Testes unitários para models da aplicação core.

Cobertura:
- SystemPromptTemplate
- Area
- Convenio
- ChunkTemplate
- KnowledgeChunk
- ChatSession
- ChatMessage
- ChatMetrics
"""

from django.test import TestCase
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
from unittest.mock import patch, MagicMock
import numpy as np
import uuid

from apps.core.models import (
    SystemPromptTemplate,
    Area,
    Convenio,
    ChunkTemplate,
    KnowledgeChunk,
    ChatSession,
    ChatMessage,
    ChatMetrics,
    Faq
)

User = get_user_model()


class SystemPromptTemplateTestCase(TestCase):
    """Testes para SystemPromptTemplate."""
    
    def setUp(self):
        """Configuração inicial para cada teste."""
        self.template = SystemPromptTemplate.objects.create(
            name="Template Teste",
            version="1.0",
            content="Você é um assistente de {convenio_name}",
            is_default=True,
            active=True
        )
    
    def test_create_template(self):
        """Testa criação de template."""
        self.assertEqual(self.template.name, "Template Teste")
        self.assertTrue(self.template.is_default)
        self.assertTrue(self.template.active)
    
    def test_str_representation(self):
        """Testa representação em string."""
        # O __str__ inclui [PADRÃO] quando is_default=True
        self.assertIn("Template Teste", str(self.template))
    
    def test_only_one_default(self):
        """Testa que apenas um template pode ser padrão."""
        new_template = SystemPromptTemplate.objects.create(
            name="Novo Template",
            version="2.0",
            content="Novo conteúdo",
            is_default=True,
            active=True
        )
        
        self.template.refresh_from_db()
        self.assertFalse(self.template.is_default)
        self.assertTrue(new_template.is_default)
    
    def test_get_default_template(self):
        """Testa busca de template padrão."""
        default = SystemPromptTemplate.objects.filter(is_default=True).first()
        self.assertEqual(default, self.template)


class AreaTestCase(TestCase):
    """Testes para Area."""
    
    def setUp(self):
        """Configuração inicial."""
        self.area = Area.objects.create(
            name="Área Teste",
            code=1,
            active=True
        )
    
    def test_create_area(self):
        """Testa criação de área."""
        self.assertEqual(self.area.name, "Área Teste")
        self.assertTrue(self.area.active)
    
    def test_str_representation(self):
        """Testa representação em string."""
        self.assertEqual(str(self.area), "Área Teste")


class ConvenioTestCase(TestCase):
    """Testes para Convenio."""
    
    def setUp(self):
        """Configuração inicial."""
        self.convenio = Convenio.objects.create(
            name="Convênio Teste",
            code=1,
            active=False
        )
    
    def test_create_convenio(self):
        """Testa criação de convênio."""
        self.assertEqual(self.convenio.name, "Convênio Teste")
        self.assertFalse(self.convenio.active)
    
    def test_str_representation(self):
        """Testa representação em string."""
        self.assertEqual(str(self.convenio), "Convênio Teste")
    
    def test_get_completion_percentage_empty(self):
        """Testa percentual de conclusão sem chunks."""
        percentage = self.convenio.get_completion_percentage()
        self.assertEqual(percentage, 0)
    
    def test_get_completion_percentage_with_chunks(self):
        """Testa percentual de conclusão com chunks."""
        template = ChunkTemplate.objects.create(
            title="Template 1",
            category="definicoes",
            order=1
        )
        
        KnowledgeChunk.objects.create(
            convenio=self.convenio,
            template=template,
            title="Chunk 1",
            content="Conteúdo do chunk",
            active=True
        )
        
        percentage = self.convenio.get_completion_percentage()
        self.assertGreater(percentage, 0)
    
    def test_clean_activation_without_chunks(self):
        """Testa validação ao ativar sem chunks."""
        self.convenio.active = True
        
        with self.assertRaises(ValidationError) as context:
            self.convenio.clean()
        
        self.assertIn('active', context.exception.message_dict)
    
    def test_clean_activation_with_empty_chunks(self):
        """Testa validação ao ativar com chunks vazios."""
        template = ChunkTemplate.objects.create(
            title="Template 1",
            category="definicoes",
            order=1
        )
        
        KnowledgeChunk.objects.create(
            convenio=self.convenio,
            template=template,
            title="Chunk 1",
            content="",
            active=True
        )
        
        self.convenio.active = True
        
        with self.assertRaises(ValidationError) as context:
            self.convenio.clean()
        
        self.assertIn('active', context.exception.message_dict)
    
    def test_clean_allows_inactive_with_empty_chunks(self):
        """Testa que permite salvar inativo com chunks vazios."""
        template = ChunkTemplate.objects.create(
            title="Template 1",
            category="definicoes",
            order=1
        )
        
        KnowledgeChunk.objects.create(
            convenio=self.convenio,
            template=template,
            title="Chunk 1",
            content="",
            active=True
        )
        
        self.convenio.active = False
        
        try:
            self.convenio.clean()
        except ValidationError:
            self.fail("clean() raised ValidationError unexpectedly for inactive convenio")


class ChunkTemplateTestCase(TestCase):
    """Testes para ChunkTemplate."""
    
    def setUp(self):
        """Configuração inicial."""
        self.template = ChunkTemplate.objects.create(
            title="Template Teste",
            category="definicoes",
            order=1,
            placeholder_content="Conteúdo placeholder"
        )
    
    def test_create_template(self):
        """Testa criação de template."""
        self.assertEqual(self.template.title, "Template Teste")
        self.assertEqual(self.template.category, "definicoes")
        self.assertEqual(self.template.order, 1)
    
    def test_str_representation(self):
        """Testa representação em string."""
        # Verifica que contém os elementos principais
        str_repr = str(self.template)
        self.assertIn("Template Teste", str_repr)
    
    def test_ordering(self):
        """Testa ordenação por order."""
        template2 = ChunkTemplate.objects.create(
            title="Template 2",
            category="exames",
            order=2
        )
        
        templates = list(ChunkTemplate.objects.all())
        self.assertEqual(templates[0], self.template)
        self.assertEqual(templates[1], template2)


class KnowledgeChunkTestCase(TestCase):
    """Testes para KnowledgeChunk."""
    
    def setUp(self):
        """Configuração inicial."""
        self.convenio = Convenio.objects.create(
            name="Convênio Teste",
            code=100,
            active=False
        )
        self.template = ChunkTemplate.objects.create(
            title="Template Teste",
            category="definicoes",
            order=1
        )
        self.chunk = KnowledgeChunk.objects.create(
            convenio=self.convenio,
            template=self.template,
            title="Chunk Teste",
            content="Conteúdo do chunk de teste",
            active=True
        )
    
    def test_create_chunk(self):
        """Testa criação de chunk."""
        self.assertEqual(self.chunk.title, "Chunk Teste")
        self.assertEqual(self.chunk.convenio, self.convenio)
        self.assertEqual(self.chunk.template, self.template)
        self.assertTrue(self.chunk.active)
    
    def test_str_representation(self):
        """Testa representação em string."""
        str_repr = str(self.chunk)
        self.assertIn("Convênio Teste", str_repr)
        self.assertIn("Chunk Teste", str_repr)
    
    def test_has_embedding_property(self):
        """Testa propriedade has_embedding."""
        self.assertFalse(self.chunk.has_embedding)
        
        self.chunk.embedding = np.random.rand(1536).tolist()
        self.chunk.save()
        
        self.assertTrue(self.chunk.has_embedding)
    
    def test_token_count_property(self):
        """Testa propriedade token_count."""
        token_count = self.chunk.token_count
        self.assertGreater(token_count, 0)


class ChatSessionTestCase(TestCase):
    """Testes para ChatSession."""
    
    def setUp(self):
        """Configuração inicial."""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.convenio = Convenio.objects.create(
            name="Convênio Teste",
            code=300,
            active=False
        )
        self.session = ChatSession.objects.create(
            user=self.user,
            convenio=self.convenio,
            session_id=uuid.uuid4()
        )
    
    def test_create_session(self):
        """Testa criação de sessão."""
        self.assertEqual(self.session.user, self.user)
        self.assertEqual(self.session.convenio, self.convenio)
        self.assertIsInstance(self.session.session_id, uuid.UUID)
    
    def test_str_representation(self):
        """Testa representação em string."""
        self.assertIn("testuser", str(self.session))
        self.assertIn("Convênio Teste", str(self.session))


class ChatMessageTestCase(TestCase):
    """Testes para ChatMessage."""
    
    def setUp(self):
        """Configuração inicial."""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.convenio = Convenio.objects.create(
            name="Convênio Teste",
            code=300,
            active=False
        )
        self.session = ChatSession.objects.create(
            user=self.user,
            convenio=self.convenio,
            session_id=uuid.uuid4()
        )
        self.message = ChatMessage.objects.create(
            session=self.session,
            message_type="user",
            content="Mensagem de teste"
        )
    
    def test_create_message(self):
        """Testa criação de mensagem."""
        self.assertEqual(self.message.session, self.session)
        self.assertEqual(self.message.message_type, "user")
        self.assertEqual(self.message.content, "Mensagem de teste")
    
    def test_str_representation(self):
        """Testa representação em string."""
        # O __str__ retorna "[Usuário] Mensagem..."
        self.assertIn("Usuário", str(self.message))


class ChatMetricsTestCase(TestCase):
    """Testes para ChatMetrics."""
    
    def setUp(self):
        """Configuração inicial."""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.convenio = Convenio.objects.create(
            name="Convênio Teste",
            code=300,
            active=False
        )
        self.session = ChatSession.objects.create(
            user=self.user,
            convenio=self.convenio,
            session_id=uuid.uuid4()
        )
        self.message = ChatMessage.objects.create(
            session=self.session,
            message_type="assistant",
            content="Resposta de teste"
        )
        self.metrics = ChatMetrics.objects.create(
            message=self.message,
            chunks_retrieved=5,
            embedding_latency_ms=100,
            context_build_latency_ms=50,
            llm_latency_ms=500,
            total_latency_ms=650,
            embedding_cost_cents=0.001,
            llm_cost_cents=0.01,
            total_cost_cents=0.011
        )
    
    def test_create_metrics(self):
        """Testa criação de métricas."""
        self.assertEqual(self.metrics.message, self.message)
        self.assertEqual(self.metrics.chunks_retrieved, 5)
        self.assertEqual(self.metrics.total_latency_ms, 650)
    
    def test_total_cost_usd_property(self):
        """Testa propriedade total_cost_usd."""
        expected_cost = 0.011 / 100
        self.assertAlmostEqual(self.metrics.total_cost_usd, expected_cost, places=6)
    
    def test_str_representation(self):
        """Testa representação em string."""
        str_repr = str(self.metrics)
        # Verifica que contém informações relevantes
        self.assertTrue(len(str_repr) > 0)
