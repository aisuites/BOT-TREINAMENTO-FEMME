"""
Testes para views da aplicação core.

Cobertura:
- home view
- health_check view
"""

from django.test import TestCase, Client
from django.urls import reverse


class HomeViewTestCase(TestCase):
    """Testes para a view home."""
    
    def setUp(self):
        """Configuração inicial."""
        self.client = Client()
    
    def test_home_view_status_code(self):
        """Testa que a home retorna 200."""
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
    
    def test_home_view_uses_correct_template(self):
        """Testa que usa o template correto."""
        response = self.client.get('/')
        self.assertTemplateUsed(response, 'core/home.html')
    
    def test_home_view_context(self):
        """Testa que o contexto contém as variáveis esperadas."""
        response = self.client.get('/')
        self.assertIn('app_name', response.context)
        self.assertIn('version', response.context)
        self.assertEqual(response.context['app_name'], 'BOT - Sistema de Automação')
        self.assertEqual(response.context['version'], '1.0.0')


class HealthCheckViewTestCase(TestCase):
    """Testes para a view health_check."""
    
    def setUp(self):
        """Configuração inicial."""
        self.client = Client()
    
    def test_health_check_status_code(self):
        """Testa que health check retorna 200."""
        response = self.client.get('/health/')
        self.assertEqual(response.status_code, 200)
    
    def test_health_check_json_response(self):
        """Testa que retorna JSON válido."""
        response = self.client.get('/health/')
        self.assertEqual(response['Content-Type'], 'application/json')
    
    def test_health_check_response_content(self):
        """Testa o conteúdo da resposta."""
        response = self.client.get('/health/')
        data = response.json()
        
        self.assertIn('status', data)
        self.assertIn('service', data)
        self.assertEqual(data['status'], 'healthy')
        self.assertEqual(data['service'], 'bot')
