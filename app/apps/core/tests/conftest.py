"""
Configuração de fixtures para testes.

Configura banco de dados de teste com pgvector habilitado.
"""

import pytest
from django.db import connection
from django.core.management import call_command


@pytest.fixture(scope='session')
def django_db_setup(django_db_setup, django_db_blocker):
    """Configura extensão pgvector no banco de teste."""
    with django_db_blocker.unblock():
        with connection.cursor() as cursor:
            # Habilita extensão pgvector
            cursor.execute('CREATE EXTENSION IF NOT EXISTS vector;')


@pytest.fixture(scope='function')
def django_db_reset_sequences(request, django_db_setup, django_db_blocker):
    """Reset sequences após cada teste."""
    with django_db_blocker.unblock():
        call_command('flush', '--no-input')
