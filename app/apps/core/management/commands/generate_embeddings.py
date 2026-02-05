"""
Management command para gerar embeddings em lote.

Uso:
    python manage.py generate_embeddings                    # Gera para todos sem embedding
    python manage.py generate_embeddings --convenio=amil     # Apenas um convênio
    python manage.py generate_embeddings --force             # Regera todos
    python manage.py generate_embeddings --limit=50          # Limita quantidade
"""

from django.core.management.base import BaseCommand
from django.db.models import Q
from apps.core.models import KnowledgeChunk
import time


class Command(BaseCommand):
    help = 'Gera embeddings para chunks de conhecimento'

    def add_arguments(self, parser):
        parser.add_argument(
            '--convenio',
            type=str,
            help='Slug do convênio (ex: amil, unimed)',
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='Força regerar embeddings mesmo se já existirem',
        )
        parser.add_argument(
            '--limit',
            type=int,
            default=None,
            help='Limita quantidade de chunks a processar',
        )
        parser.add_argument(
            '--sleep',
            type=float,
            default=0.2,
            help='Tempo de espera entre chamadas (rate limiting)',
        )

    def handle(self, *args, **options):
        convenio_slug = options.get('convenio')
        force = options.get('force')
        limit = options.get('limit')
        sleep_time = options.get('sleep')

        # Filtra chunks
        queryset = KnowledgeChunk.objects.filter(active=True)
        
        if convenio_slug:
            queryset = queryset.filter(convenio__code=convenio_slug)
            self.stdout.write(f'🔍 Filtrando por convênio: {convenio_slug}')
        
        if not force:
            queryset = queryset.filter(embedding__isnull=True)
            self.stdout.write('🔍 Apenas chunks sem embedding')
        else:
            self.stdout.write('⚠️  Modo FORCE: regerando todos os embeddings')
        
        # Exclui chunks sem conteúdo
        queryset = queryset.exclude(content='')
        
        if limit:
            queryset = queryset[:limit]
            self.stdout.write(f'🔍 Limitando a {limit} chunks')
        
        total = queryset.count()
        
        if total == 0:
            self.stdout.write(self.style.WARNING('⚠️  Nenhum chunk para processar'))
            return
        
        self.stdout.write(f'\n📊 Total de chunks a processar: {total}\n')
        
        success_count = 0
        error_count = 0
        
        for i, chunk in enumerate(queryset, 1):
            try:
                self.stdout.write(f'[{i}/{total}] Processando: {chunk.title[:50]}...', ending='')
                
                if chunk.generate_embedding():
                    success_count += 1
                    self.stdout.write(self.style.SUCCESS(' ✓'))
                else:
                    error_count += 1
                    self.stdout.write(self.style.ERROR(' ✗'))
                
                # Rate limiting
                if i < total:
                    time.sleep(sleep_time)
                    
            except KeyboardInterrupt:
                self.stdout.write(self.style.WARNING('\n\n⚠️  Interrompido pelo usuário'))
                break
            except Exception as e:
                error_count += 1
                self.stdout.write(self.style.ERROR(f' ✗ Erro: {str(e)}'))
        
        # Resumo
        self.stdout.write('\n' + '='*60)
        self.stdout.write(self.style.SUCCESS(f'✅ Sucesso: {success_count}'))
        if error_count > 0:
            self.stdout.write(self.style.ERROR(f'❌ Erros: {error_count}'))
        self.stdout.write('='*60 + '\n')
