"""
Testes de integração para Django Admin.

Cobertura:
- SystemPromptTemplateAdmin
- ConvenioAdmin
- ChunkTemplateAdmin
- KnowledgeChunkAdmin
- Admin actions (batch operations)
"""

from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from unittest.mock import patch, MagicMock
import numpy as np

from apps.core.models import (
    SystemPromptTemplate,
    Area,
    Convenio,
    ChunkTemplate,
    KnowledgeChunk
)
import uuid

User = get_user_model()


class AdminTestCase(TestCase):
    """Classe base para testes de admin."""
    
    def setUp(self):
        """Configuração inicial para testes de admin."""
        self.client = Client()
        self.admin_user = User.objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='admin123'
        )
        self.client.force_login(self.admin_user)


class SystemPromptTemplateAdminTestCase(AdminTestCase):
    """Testes para SystemPromptTemplateAdmin."""
    
    def setUp(self):
        """Configuração inicial."""
        super().setUp()
        self.template = SystemPromptTemplate.objects.create(
            name="Template Teste",
            version="1.0",
            content="Conteúdo teste",
            is_default=True,
            active=True
        )
    
    def test_list_view(self):
        """Testa visualização da lista."""
        url = reverse('admin:core_systemprompttemplate_changelist')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Template Teste")
    
    def test_detail_view(self):
        """Testa visualização de detalhes."""
        url = reverse('admin:core_systemprompttemplate_change', args=[self.template.pk])
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Template Teste")
    
    def test_create_view(self):
        """Testa acesso à página de criação via admin."""
        url = reverse('admin:core_systemprompttemplate_add')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name')
        self.assertContains(response, 'version')


class ConvenioAdminTestCase(AdminTestCase):
    """Testes para ConvenioAdmin."""
    
    def setUp(self):
        """Configuração inicial."""
        super().setUp()
        self.convenio = Convenio.objects.create(
            name="Convênio Teste",
            code=1001,
            description="Descrição",
            active=False
        )
    
    def test_list_view(self):
        """Testa visualização da lista."""
        url = reverse('admin:core_convenio_changelist')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Convênio Teste")
    
    def test_detail_view_with_inlines(self):
        """Testa visualização com inlines."""
        url = reverse('admin:core_convenio_change', args=[self.convenio.pk])
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Convênio Teste")
    
    def test_create_14_chunks_action(self):
        """Testa action de criar 14 chunks padrão."""
        url = reverse('admin:core_convenio_changelist')
        data = {
            'action': 'create_14_chunks',
            '_selected_action': [self.convenio.pk]
        }
        response = self.client.post(url, data, follow=True)
        
        self.assertEqual(response.status_code, 200)
        
        chunks_count = KnowledgeChunk.objects.filter(convenio=self.convenio).count()
        self.assertEqual(chunks_count, 14)
    
    def test_validation_on_activation(self):
        """Testa validação ao tentar ativar convênio sem chunks completos."""
        url = reverse('admin:core_convenio_change', args=[self.convenio.pk])
        data = {
            'name': 'Convênio Teste',
            'code': 1001,
            'description': 'Descrição',
            'active': True,
            '_save': 'Save'
        }
        response = self.client.post(url, data)
        
        # Verifica que há erro de validação
        self.assertEqual(response.status_code, 200)


class ChunkTemplateAdminTestCase(AdminTestCase):
    """Testes para ChunkTemplateAdmin."""
    
    def setUp(self):
        """Configuração inicial."""
        super().setUp()
        self.template = ChunkTemplate.objects.create(
            title="Template Teste",
            category="definicoes",
            order=1
        )
    
    def test_list_view(self):
        """Testa visualização da lista."""
        url = reverse('admin:core_chunktemplate_changelist')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Template Teste")
    
    def test_ordering_by_order_field(self):
        """Testa ordenação por campo order."""
        template2 = ChunkTemplate.objects.create(
            title="Template 2",
            category="exames",
            order=2
        )
        
        url = reverse('admin:core_chunktemplate_changelist')
        response = self.client.get(url)
        
        content = response.content.decode()
        pos1 = content.find("Template Teste")
        pos2 = content.find("Template 2")
        
        self.assertLess(pos1, pos2)


class KnowledgeChunkAdminTestCase(AdminTestCase):
    """Testes para KnowledgeChunkAdmin."""
    
    def setUp(self):
        """Configuração inicial."""
        super().setUp()
        self.convenio = Convenio.objects.create(
            name="Convênio Teste",
            code=1000,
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
            content="Conteúdo do chunk",
            active=True
        )
    
    def test_list_view(self):
        """Testa visualização da lista."""
        url = reverse('admin:core_knowledgechunk_changelist')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Chunk Teste")
    
    def test_detail_view(self):
        """Testa visualização de detalhes."""
        url = reverse('admin:core_knowledgechunk_change', args=[self.chunk.pk])
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Chunk Teste")
    
    @patch('apps.core.models.OpenAI')
    def test_generate_embedding_via_url(self, mock_openai):
        """Testa geração de embedding via parâmetro GET."""
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.data = [MagicMock(embedding=np.random.rand(1536).tolist())]
        mock_client.embeddings.create.return_value = mock_response
        mock_openai.return_value = mock_client
        
        url = reverse('admin:core_knowledgechunk_change', args=[self.chunk.pk])
        response = self.client.get(f"{url}?generate_embedding=1", follow=True)
        
        self.assertEqual(response.status_code, 200)
        
        self.chunk.refresh_from_db()
        self.assertIsNotNone(self.chunk.embedding)
    
    @patch('apps.core.models.OpenAI')
    def test_generate_embeddings_action(self, mock_openai):
        """Testa action de gerar embeddings em lote."""
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.data = [MagicMock(embedding=np.random.rand(1536).tolist())]
        mock_client.embeddings.create.return_value = mock_response
        mock_openai.return_value = mock_client
        
        chunk2 = KnowledgeChunk.objects.create(
            convenio=self.convenio,
            template=self.template,
            title="Chunk 2",
            content="Conteúdo do chunk 2",
            active=True
        )
        
        url = reverse('admin:core_knowledgechunk_changelist')
        data = {
            'action': 'generate_embeddings_action',
            '_selected_action': [self.chunk.pk, chunk2.pk]
        }
        response = self.client.post(url, data, follow=True)
        
        self.assertEqual(response.status_code, 200)
        
        self.chunk.refresh_from_db()
        chunk2.refresh_from_db()
        
        self.assertIsNotNone(self.chunk.embedding)
        self.assertIsNotNone(chunk2.embedding)
    
    def test_filter_by_convenio(self):
        """Testa filtro por convênio."""
        url = reverse('admin:core_knowledgechunk_changelist')
        response = self.client.get(f"{url}?convenio__id__exact={self.convenio.pk}")
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Chunk Teste")
    
    def test_filter_by_template_category(self):
        """Testa filtro por categoria de template."""
        url = reverse('admin:core_knowledgechunk_changelist')
        response = self.client.get(f"{url}?template__category=definicoes")
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Chunk Teste")
    
    def test_search_by_content(self):
        """Testa busca por conteúdo."""
        url = reverse('admin:core_knowledgechunk_changelist')
        response = self.client.get(f"{url}?q=Conteúdo")
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Chunk Teste")


class AdminActionsTestCase(AdminTestCase):
    """Testes para actions do admin."""
    
    def setUp(self):
        """Configuração inicial."""
        super().setUp()
        self.convenio = Convenio.objects.create(
            name="Convênio Teste",
            code=1000,
            active=False
        )
    
    def test_update_statistics_action(self):
        """Testa action de atualizar estatísticas."""
        url = reverse('admin:core_convenio_changelist')
        data = {
            'action': 'update_statistics',
            '_selected_action': [self.convenio.pk]
        }
        response = self.client.post(url, data, follow=True)
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Estatísticas atualizadas")
