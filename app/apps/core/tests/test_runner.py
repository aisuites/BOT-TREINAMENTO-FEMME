"""
Custom test runner para habilitar pgvector no banco de teste.
"""

from django.test.runner import DiscoverRunner
from django.db import connections


class PgVectorTestRunner(DiscoverRunner):
    """Test runner que habilita pgvector no banco de teste."""
    
    def setup_databases(self, **kwargs):
        """Setup databases e habilita pgvector ANTES das migrations."""
        # Primeiro cria o banco de teste
        from django.test.utils import setup_databases
        
        # Habilita pgvector em todos os bancos de teste
        for alias in connections:
            connection = connections[alias]
            # Cria o banco mas não roda migrations ainda
            connection.creation.create_test_db(
                verbosity=self.verbosity,
                autoclobber=not self.interactive,
                keepdb=self.keepdb,
                serialize=self.serialize,
            )
            
            # Habilita pgvector
            with connection.cursor() as cursor:
                try:
                    cursor.execute('CREATE EXTENSION IF NOT EXISTS vector;')
                    connection.commit()
                except Exception as e:
                    if self.verbosity >= 1:
                        print(f"Warning: Could not enable pgvector: {e}")
        
        # Agora roda as migrations
        from django.core.management import call_command
        for alias in connections:
            call_command(
                'migrate',
                verbosity=max(self.verbosity - 1, 0),
                interactive=False,
                database=alias,
                run_syncdb=True,
            )
        
        return [(alias, False) for alias in connections]
