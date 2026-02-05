# 🧪 GUIA DE TESTES - BOT FEMME INOVA

## 📋 VISÃO GERAL

Este documento descreve como executar e manter os testes automatizados da aplicação.

---

## 🚨 LIMITAÇÃO CONHECIDA: PGVECTOR EM TESTES

### Problema
O banco de dados de teste do Django não tem a extensão `pgvector` instalada por padrão, causando erros ao rodar testes que dependem de `VectorField`.

### Solução Temporária
Criamos dois conjuntos de testes:

1. **`test_models_simple.py`** - Testes sem dependência de pgvector ✅
2. **`test_models.py`** - Testes completos (requerem setup especial) ⚠️

### Como Executar Testes

#### Opção 1: Testes Simplificados (Recomendado)
```bash
# Testes que funcionam sem pgvector
docker compose exec bot_web python manage.py test apps.core.tests.test_models_simple --verbosity=2
```

#### Opção 2: Testes Completos (Requer Setup)
```bash
# 1. Instalar pgvector no template do PostgreSQL
docker compose exec bot_postgres psql -U postgres -d template1 -c "CREATE EXTENSION IF NOT EXISTS vector;"

# 2. Rodar testes
docker compose exec bot_web python manage.py test apps.core.tests --verbosity=2
```

#### Opção 3: Usar Banco de Desenvolvimento
```bash
# Rodar testes no banco principal (não cria banco de teste)
docker compose exec bot_web python manage.py test --keepdb apps.core.tests.test_models_simple
```

---

## 📊 COBERTURA DE TESTES

### Testes Implementados

#### Models (test_models_simple.py) - 20 testes ✅
- **SystemPromptTemplate**: 3 testes
  - Criação
  - String representation
  - Validação de template padrão único
  
- **Area**: 2 testes
  - Criação
  - String representation
  
- **Convenio**: 4 testes
  - Criação
  - String representation
  - Validação de ativação sem chunks
  - Permite salvar inativo sem chunks
  
- **ChunkTemplate**: 3 testes
  - Criação
  - String representation
  - Ordenação
  
- **KnowledgeChunk**: 4 testes
  - Criação
  - String representation
  - Propriedade has_embedding
  - Propriedade token_count
  
- **ChatSession**: 2 testes
  - Criação
  - String representation
  
- **ChatMessage**: 2 testes
  - Criação
  - String representation
  
- **Faq**: 2 testes
  - Criação
  - String representation

#### Admin (test_admin.py) - 15 testes ⚠️
- Requerem setup de pgvector
- Testes de integração para interface admin
- Testes de actions em lote

---

## 🎯 META DE COBERTURA

**Objetivo:** > 80% de cobertura de código

**Status Atual:**
- Testes básicos: ✅ 20 testes implementados
- Testes de admin: ⚠️ 15 testes (requerem pgvector)
- Testes de embeddings: ⏳ Pendente (requerem mock da API OpenAI)

---

## 🔧 EXECUTANDO TESTES

### Comando Básico
```bash
docker compose exec bot_web python manage.py test apps.core.tests.test_models_simple
```

### Com Verbosidade
```bash
docker compose exec bot_web python manage.py test apps.core.tests.test_models_simple --verbosity=2
```

### Teste Específico
```bash
docker compose exec bot_web python manage.py test apps.core.tests.test_models_simple.SystemPromptTemplateTestCase
```

### Teste Único
```bash
docker compose exec bot_web python manage.py test apps.core.tests.test_models_simple.SystemPromptTemplateTestCase.test_create_template
```

---

## 📈 GERANDO RELATÓRIO DE COBERTURA

### Usando Coverage.py
```bash
# 1. Instalar coverage (já está em requirements.txt)
docker compose exec bot_web pip install coverage

# 2. Rodar testes com coverage
docker compose exec bot_web coverage run --source='apps' manage.py test apps.core.tests.test_models_simple

# 3. Gerar relatório
docker compose exec bot_web coverage report

# 4. Gerar relatório HTML
docker compose exec bot_web coverage html
```

### Visualizar Relatório HTML
O relatório será gerado em `/app/htmlcov/index.html`

---

## ✍️ ESCREVENDO NOVOS TESTES

### Estrutura de Teste
```python
from django.test import TestCase
from apps.core.models import MyModel

class MyModelTestCase(TestCase):
    """Testes para MyModel."""
    
    def setUp(self):
        """Configuração executada antes de cada teste."""
        self.obj = MyModel.objects.create(name="Test")
    
    def test_create(self):
        """Testa criação do objeto."""
        self.assertEqual(self.obj.name, "Test")
    
    def test_str_representation(self):
        """Testa representação em string."""
        self.assertEqual(str(self.obj), "Test")
```

### Boas Práticas
1. **Um teste por método** - Cada teste deve verificar uma única funcionalidade
2. **Nomes descritivos** - Use `test_` + descrição clara
3. **Docstrings** - Documente o que cada teste verifica
4. **setUp/tearDown** - Use para configuração/limpeza comum
5. **Assertions claras** - Use o assertion mais específico possível

### Assertions Comuns
```python
self.assertEqual(a, b)          # a == b
self.assertNotEqual(a, b)       # a != b
self.assertTrue(x)              # bool(x) is True
self.assertFalse(x)             # bool(x) is False
self.assertIsNone(x)            # x is None
self.assertIsNotNone(x)         # x is not None
self.assertIn(a, b)             # a in b
self.assertNotIn(a, b)          # a not in b
self.assertIsInstance(a, b)     # isinstance(a, b)
self.assertRaises(exc)          # Verifica se exceção é lançada
```

---

## 🐛 DEBUGGING TESTES

### Rodar com PDB
```bash
docker compose exec bot_web python manage.py test apps.core.tests.test_models_simple --pdb
```

### Ver Output Completo
```bash
docker compose exec bot_web python manage.py test apps.core.tests.test_models_simple --verbosity=3
```

### Manter Banco de Teste
```bash
docker compose exec bot_web python manage.py test apps.core.tests.test_models_simple --keepdb
```

---

## 🔄 CI/CD

### GitHub Actions (Futuro)
```yaml
name: Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Run tests
        run: |
          docker compose up -d
          docker compose exec bot_web python manage.py test
```

---

## 📚 REFERÊNCIAS

- [Django Testing](https://docs.djangoproject.com/en/stable/topics/testing/)
- [Coverage.py](https://coverage.readthedocs.io/)
- [pytest-django](https://pytest-django.readthedocs.io/)

---

**Última atualização:** 09/01/2026  
**Status:** ✅ 20 testes básicos funcionando  
**Próximos passos:** Resolver limitação pgvector para testes completos
