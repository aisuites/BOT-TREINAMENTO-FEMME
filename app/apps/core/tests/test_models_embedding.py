"""
Testes para funcionalidades de embedding usando mocks da API OpenAI.

Cobertura:
- KnowledgeChunk.generate_embedding()
- Integração com OpenAI API
"""

from django.test import TestCase
from unittest.mock import patch, MagicMock, Mock
import numpy as np

from apps.core.models import (
    Convenio,
    ChunkTemplate,
    KnowledgeChunk
)


class KnowledgeChunkEmbeddingTestCase(TestCase):
    """Testes para geração de embeddings em KnowledgeChunk."""
    
    def setUp(self):
        """Configuração inicial."""
        self.convenio = Convenio.objects.create(
            name="Convênio Teste",
            code=500,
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
            content="Este é um conteúdo de teste para geração de embedding.",
            active=True
        )
    
    @patch('openai.OpenAI')
    def test_generate_embedding_success(self, mock_openai_class):
        """Testa geração de embedding com sucesso."""
        # Configurar mock
        mock_client = MagicMock()
        mock_openai_class.return_value = mock_client
        
        # Criar mock da resposta
        mock_embedding = np.random.rand(1536).tolist()
        mock_data = Mock()
        mock_data.embedding = mock_embedding
        
        mock_response = Mock()
        mock_response.data = [mock_data]
        
        mock_client.embeddings.create.return_value = mock_response
        
        # Executar
        result = self.chunk.generate_embedding()
        
        # Verificar
        self.assertTrue(result)
        self.assertIsNotNone(self.chunk.embedding)
        self.assertEqual(len(self.chunk.embedding), 1536)
        self.assertIsNotNone(self.chunk.embedding_generated_at)
        
        # Verificar que a API foi chamada corretamente
        mock_client.embeddings.create.assert_called_once()
        call_kwargs = mock_client.embeddings.create.call_args[1]
        self.assertIn('model', call_kwargs)
        self.assertIn('input', call_kwargs)
    
    @patch('openai.OpenAI')
    def test_generate_embedding_without_content(self, mock_openai_class):
        """Testa que não gera embedding sem conteúdo."""
        # Remover conteúdo
        self.chunk.content = ""
        self.chunk.save()
        
        # Executar
        result = self.chunk.generate_embedding()
        
        # Verificar
        self.assertFalse(result)
        self.assertIsNone(self.chunk.embedding)
        
        # Verificar que a API não foi chamada
        mock_openai_class.assert_not_called()
    
    @patch('openai.OpenAI')
    def test_generate_embedding_api_error(self, mock_openai_class):
        """Testa tratamento de erro da API."""
        # Configurar mock para lançar exceção
        mock_client = MagicMock()
        mock_openai_class.return_value = mock_client
        mock_client.embeddings.create.side_effect = Exception("API Error")
        
        # Executar
        result = self.chunk.generate_embedding()
        
        # Verificar que retornou False em caso de erro
        self.assertFalse(result)
        self.assertIsNone(self.chunk.embedding)
    
    def test_increment_retrieval_stats(self):
        """Testa incremento de estatísticas de recuperação."""
        # Estado inicial
        initial_count = self.chunk.retrieval_count
        initial_context_count = self.chunk.used_in_context_count
        
        # Incrementar stats
        self.chunk.increment_retrieval_stats(
            similarity_score=0.85,
            used_in_context=True
        )
        
        # Verificar
        self.assertEqual(self.chunk.retrieval_count, initial_count + 1)
        self.assertEqual(self.chunk.used_in_context_count, initial_context_count + 1)
        self.assertIsNotNone(self.chunk.avg_similarity_score)
        self.assertAlmostEqual(self.chunk.avg_similarity_score, 0.85, places=2)
    
    def test_increment_retrieval_stats_not_in_context(self):
        """Testa incremento quando não usado no contexto."""
        initial_count = self.chunk.retrieval_count
        initial_context_count = self.chunk.used_in_context_count
        
        # Incrementar sem usar no contexto
        self.chunk.increment_retrieval_stats(
            similarity_score=0.65,
            used_in_context=False
        )
        
        # Verificar
        self.assertEqual(self.chunk.retrieval_count, initial_count + 1)
        self.assertEqual(self.chunk.used_in_context_count, initial_context_count)
    
    def test_increment_retrieval_stats_avg_calculation(self):
        """Testa cálculo da média móvel de similaridade."""
        # Primeira chamada
        self.chunk.increment_retrieval_stats(0.8, True)
        self.assertAlmostEqual(self.chunk.avg_similarity_score, 0.8, places=2)
        
        # Segunda chamada
        self.chunk.increment_retrieval_stats(0.9, True)
        expected_avg = (0.8 + 0.9) / 2
        self.assertAlmostEqual(self.chunk.avg_similarity_score, expected_avg, places=2)
        
        # Terceira chamada
        self.chunk.increment_retrieval_stats(0.7, False)
        expected_avg = (0.8 + 0.9 + 0.7) / 3
        self.assertAlmostEqual(self.chunk.avg_similarity_score, expected_avg, places=2)
