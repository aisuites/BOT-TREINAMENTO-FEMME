"""
Testes unitários simplificados para models (sem dependência de pgvector).

Estes testes não testam funcionalidades que dependem de embeddings.
Para testes completos com embeddings, use o banco de desenvolvimento.
"""

from django.test import TestCase
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
import uuid

from apps.core.models import (
    SystemPromptTemplate,
    Area,
    Convenio,
    ChunkTemplate,
    KnowledgeChunk,
    ChatSession,
    ChatMessage,
    Faq
)

User = get_user_model()


class SystemPromptTemplateTestCase(TestCase):
    """Testes para SystemPromptTemplate."""
    
    def test_create_template(self):
        """Testa criação de template."""
        template = SystemPromptTemplate.objects.create(
            name="Template Teste",
            version="1.0",
            content="Você é um assistente de {convenio_name}",
            is_default=True,
            active=True
        )
        self.assertEqual(template.name, "Template Teste")
        self.assertTrue(template.is_default)
    
    def test_str_representation(self):
        """Testa representação em string."""
        template = SystemPromptTemplate.objects.create(
            name="Template Teste",
            version="1.0",
            content="Conteúdo",
            is_default=True
        )
        # O __str__ inclui [PADRÃO] quando is_default=True
        self.assertIn("Template Teste", str(template))
    
    def test_only_one_default(self):
        """Testa que apenas um template pode ser padrão."""
        template1 = SystemPromptTemplate.objects.create(
            name="Template 1",
            version="1.0",
            content="Conteúdo 1",
            is_default=True
        )
        
        template2 = SystemPromptTemplate.objects.create(
            name="Template 2",
            version="2.0",
            content="Conteúdo 2",
            is_default=True
        )
        
        template1.refresh_from_db()
        self.assertFalse(template1.is_default)
        self.assertTrue(template2.is_default)


class AreaTestCase(TestCase):
    """Testes para Area."""
    
    def test_create_area(self):
        """Testa criação de área."""
        area = Area.objects.create(
            name="Área Teste",
            code=1,
            description="Descrição",
            active=True
        )
        self.assertEqual(area.name, "Área Teste")
        self.assertTrue(area.active)
    
    def test_str_representation(self):
        """Testa representação em string."""
        area = Area.objects.create(name="Área Teste", code=1)
        self.assertEqual(str(area), "Área Teste")


class ConvenioTestCase(TestCase):
    """Testes para Convenio."""
    
    def test_create_convenio(self):
        """Testa criação de convênio."""
        convenio = Convenio.objects.create(
            name="Convênio Teste",
            code=1,
            description="Descrição",
            active=False
        )
        self.assertEqual(convenio.name, "Convênio Teste")
    
    def test_str_representation(self):
        """Testa representação em string."""
        convenio = Convenio.objects.create(
            name="Convênio Teste",
            code=2
        )
        self.assertEqual(str(convenio), "Convênio Teste")
    
    def test_validation_activation_without_chunks(self):
        """Testa validação ao ativar sem chunks."""
        convenio = Convenio.objects.create(
            name="Convênio Teste",
            code=3,
            active=False
        )
        convenio.active = True
        
        with self.assertRaises(ValidationError) as context:
            convenio.clean()
        
        self.assertIn('active', context.exception.message_dict)
    
    def test_allows_inactive_without_chunks(self):
        """Testa que permite salvar inativo sem chunks."""
        convenio = Convenio.objects.create(
            name="Convênio Teste",
            code=4,
            active=False
        )
        
        try:
            convenio.clean()
        except ValidationError:
            self.fail("clean() raised ValidationError for inactive convenio")


class ChunkTemplateTestCase(TestCase):
    """Testes para ChunkTemplate."""
    
    def test_create_template(self):
        """Testa criação de template."""
        template = ChunkTemplate.objects.create(
            title="Template Teste",
            category="definicoes",
            order=1
        )
        self.assertEqual(template.title, "Template Teste")
        self.assertEqual(template.order, 1)
    
    def test_str_representation(self):
        """Testa representação em string."""
        template = ChunkTemplate.objects.create(
            title="Template Teste",
            category="definicoes",
            order=1
        )
        # O __str__ usa formato "1. Template Teste"
        self.assertEqual(str(template), "1. Template Teste")
    
    def test_ordering(self):
        """Testa ordenação por order."""
        template1 = ChunkTemplate.objects.create(
            title="Template 1",
            category="definicoes",
            order=1
        )
        template2 = ChunkTemplate.objects.create(
            title="Template 2",
            category="exames",
            order=2
        )
        
        templates = list(ChunkTemplate.objects.all())
        self.assertEqual(templates[0], template1)
        self.assertEqual(templates[1], template2)


class KnowledgeChunkTestCase(TestCase):
    """Testes para KnowledgeChunk (sem embeddings)."""
    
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
    
    def test_create_chunk(self):
        """Testa criação de chunk."""
        chunk = KnowledgeChunk.objects.create(
            convenio=self.convenio,
            template=self.template,
            title="Chunk Teste",
            content="Conteúdo do chunk",
            active=True
        )
        self.assertEqual(chunk.title, "Chunk Teste")
        self.assertEqual(chunk.convenio, self.convenio)
    
    def test_str_representation(self):
        """Testa representação em string."""
        chunk = KnowledgeChunk.objects.create(
            convenio=self.convenio,
            template=self.template,
            title="Chunk Teste",
            content="Conteúdo"
        )
        # O __str__ inclui o número do template: "Convênio - [N] Chunk"
        self.assertIn("Convênio Teste", str(chunk))
        self.assertIn("Chunk Teste", str(chunk))
    
    def test_has_embedding_property_false(self):
        """Testa propriedade has_embedding quando não tem embedding."""
        chunk = KnowledgeChunk.objects.create(
            convenio=self.convenio,
            template=self.template,
            title="Chunk Teste",
            content="Conteúdo"
        )
        self.assertFalse(chunk.has_embedding)
    
    def test_token_count_property(self):
        """Testa propriedade token_count."""
        chunk = KnowledgeChunk.objects.create(
            convenio=self.convenio,
            template=self.template,
            title="Chunk Teste",
            content="Conteúdo do chunk de teste"
        )
        token_count = chunk.token_count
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
            code=200,
            active=False
        )
    
    def test_create_session(self):
        """Testa criação de sessão."""
        session = ChatSession.objects.create(
            user=self.user,
            convenio=self.convenio,
            session_id=uuid.uuid4()
        )
        self.assertEqual(session.user, self.user)
        self.assertEqual(session.convenio, self.convenio)
    
    def test_str_representation(self):
        """Testa representação em string."""
        session = ChatSession.objects.create(
            user=self.user,
            convenio=self.convenio,
            session_id=uuid.uuid4()
        )
        self.assertIn("testuser", str(session))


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
    
    def test_create_message(self):
        """Testa criação de mensagem."""
        message = ChatMessage.objects.create(
            session=self.session,
            message_type="user",
            content="Mensagem de teste"
        )
        self.assertEqual(message.session, self.session)
        self.assertEqual(message.message_type, "user")
    
    def test_str_representation(self):
        """Testa representação em string."""
        message = ChatMessage.objects.create(
            session=self.session,
            message_type="user",
            content="Mensagem de teste"
        )
        # O __str__ retorna "[Usuário] Mensagem..."
        self.assertIn("Usuário", str(message))


class FaqTestCase(TestCase):
    """Testes para FAQ."""
    
    def setUp(self):
        """Configuração inicial."""
        self.convenio = Convenio.objects.create(
            name="Convênio Teste",
            code=100,
            active=False
        )
    
    def test_create_faq(self):
        """Testa criação de FAQ."""
        faq = Faq.objects.create(
            convenio=self.convenio,
            question="Pergunta teste?",
            answer="Resposta teste",
            active=True
        )
        self.assertEqual(faq.question, "Pergunta teste?")
        self.assertTrue(faq.active)
    
    def test_str_representation(self):
        """Testa representação em string."""
        faq = Faq.objects.create(
            convenio=self.convenio,
            question="Pergunta teste?",
            answer="Resposta teste"
        )
        self.assertIn("Pergunta teste?", str(faq))
