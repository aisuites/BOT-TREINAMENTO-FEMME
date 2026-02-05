"""
Management command para auditoria rápida de código.

Executa verificações de segurança, performance e conformidade.

Uso:
    python manage.py audit_code
    python manage.py audit_code --full  # Auditoria completa
"""

import os
import re
from pathlib import Path
from django.core.management.base import BaseCommand
from django.conf import settings


class Command(BaseCommand):
    help = 'Executa auditoria rápida de código e segurança'

    def add_arguments(self, parser):
        parser.add_argument(
            '--full',
            action='store_true',
            help='Executa auditoria completa (mais lenta)',
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('🔍 AUDITORIA DE CÓDIGO - BOT FEMME INOVA'))
        self.stdout.write('=' * 60)
        
        full_audit = options['full']
        issues_found = 0
        
        # 1. Verificar segurança
        self.stdout.write('\n📋 1. VERIFICAÇÕES DE SEGURANÇA')
        issues_found += self.check_security()
        
        # 2. Verificar performance
        self.stdout.write('\n⚡ 2. VERIFICAÇÕES DE PERFORMANCE')
        issues_found += self.check_performance()
        
        # 3. Verificar código limpo
        self.stdout.write('\n🧹 3. CÓDIGO LIMPO')
        issues_found += self.check_clean_code()
        
        # 4. Verificar estrutura
        self.stdout.write('\n📁 4. ESTRUTURA DE ARQUIVOS')
        issues_found += self.check_structure()
        
        if full_audit:
            # 5. Verificar testes
            self.stdout.write('\n🧪 5. COBERTURA DE TESTES')
            issues_found += self.check_tests()
        
        # Resultado final
        self.stdout.write('\n' + '=' * 60)
        if issues_found == 0:
            self.stdout.write(self.style.SUCCESS('✅ AUDITORIA APROVADA - Nenhum problema encontrado!'))
        else:
            self.stdout.write(self.style.WARNING(f'⚠️  {issues_found} problema(s) encontrado(s)'))
        
        # Retorna 0 para sucesso (Django management command)
        return

    def check_security(self):
        """Verifica problemas de segurança."""
        issues = 0
        base_dir = settings.BASE_DIR
        
        # Verificar SECRET_KEY
        if settings.SECRET_KEY == 'django-insecure-CHANGE-ME':
            self.stdout.write(self.style.ERROR('   ❌ SECRET_KEY padrão detectada'))
            issues += 1
        else:
            self.stdout.write(self.style.SUCCESS('   ✅ SECRET_KEY configurada'))
        
        # Verificar DEBUG em produção
        if not settings.DEBUG:
            self.stdout.write(self.style.SUCCESS('   ✅ DEBUG = False'))
        else:
            self.stdout.write(self.style.WARNING('   ⚠️  DEBUG = True (apenas para desenvolvimento)'))
        
        # Verificar ALLOWED_HOSTS
        if settings.ALLOWED_HOSTS and settings.ALLOWED_HOSTS != ['*']:
            self.stdout.write(self.style.SUCCESS('   ✅ ALLOWED_HOSTS configurado'))
        else:
            self.stdout.write(self.style.WARNING('   ⚠️  ALLOWED_HOSTS não restritivo'))
        
        # Buscar eval(), exec(), __import__
        dangerous_patterns = [r'\beval\(', r'\bexec\(', r'\b__import__\(']
        for pattern in dangerous_patterns:
            if self._search_in_files(base_dir / 'apps', pattern):
                self.stdout.write(self.style.ERROR(f'   ❌ Padrão perigoso encontrado: {pattern}'))
                issues += 1
        
        if issues == 0:
            self.stdout.write(self.style.SUCCESS('   ✅ Nenhum problema de segurança detectado'))
        
        return issues

    def check_performance(self):
        """Verifica otimizações de performance."""
        issues = 0
        base_dir = settings.BASE_DIR
        
        # Verificar uso de select_related/prefetch_related
        admin_file = base_dir / 'apps' / 'core' / 'admin.py'
        if admin_file.exists():
            content = admin_file.read_text()
            if 'select_related' in content or 'prefetch_related' in content:
                self.stdout.write(self.style.SUCCESS('   ✅ Otimizações de query encontradas'))
            else:
                self.stdout.write(self.style.WARNING('   ⚠️  Considere usar select_related/prefetch_related'))
                issues += 1
        
        # Verificar cache configurado
        if hasattr(settings, 'CACHES') and settings.CACHES.get('default'):
            self.stdout.write(self.style.SUCCESS('   ✅ Cache configurado'))
        else:
            self.stdout.write(self.style.WARNING('   ⚠️  Cache não configurado'))
            issues += 1
        
        return issues

    def check_clean_code(self):
        """Verifica código limpo."""
        issues = 0
        base_dir = settings.BASE_DIR
        
        # Verificar imports com wildcard
        if self._search_in_files(base_dir / 'apps', r'from .* import \*'):
            self.stdout.write(self.style.WARNING('   ⚠️  Import wildcard encontrado'))
            issues += 1
        else:
            self.stdout.write(self.style.SUCCESS('   ✅ Sem imports wildcard'))
        
        # Verificar print() statements
        print_count = self._count_pattern(base_dir / 'apps', r'\bprint\(')
        if print_count > 0:
            self.stdout.write(self.style.WARNING(f'   ⚠️  {print_count} print() encontrado(s) (use logging)'))
            issues += 1
        else:
            self.stdout.write(self.style.SUCCESS('   ✅ Sem print() statements'))
        
        # Verificar TODOs
        todo_count = self._count_pattern(base_dir / 'apps', r'#\s*(TODO|FIXME|XXX|HACK)')
        if todo_count > 0:
            self.stdout.write(self.style.WARNING(f'   ⚠️  {todo_count} TODO/FIXME encontrado(s)'))
        else:
            self.stdout.write(self.style.SUCCESS('   ✅ Sem TODOs pendentes'))
        
        return issues

    def check_structure(self):
        """Verifica estrutura de arquivos."""
        issues = 0
        base_dir = settings.BASE_DIR
        
        required_files = [
            'apps/__init__.py',
            'apps/core/__init__.py',
            'apps/core/models.py',
            'apps/core/admin.py',
            'apps/core/views.py',
            'sistema/settings/base.py',
        ]
        
        for file_path in required_files:
            if (base_dir / file_path).exists():
                self.stdout.write(self.style.SUCCESS(f'   ✅ {file_path}'))
            else:
                self.stdout.write(self.style.ERROR(f'   ❌ {file_path} não encontrado'))
                issues += 1
        
        return issues

    def check_tests(self):
        """Verifica cobertura de testes."""
        issues = 0
        base_dir = settings.BASE_DIR
        
        test_dir = base_dir / 'apps' / 'core' / 'tests'
        if test_dir.exists():
            test_files = list(test_dir.glob('test_*.py'))
            self.stdout.write(self.style.SUCCESS(f'   ✅ {len(test_files)} arquivo(s) de teste encontrado(s)'))
        else:
            self.stdout.write(self.style.ERROR('   ❌ Diretório de testes não encontrado'))
            issues += 1
        
        return issues

    def _search_in_files(self, directory, pattern):
        """Busca padrão em arquivos Python."""
        regex = re.compile(pattern)
        for py_file in Path(directory).rglob('*.py'):
            try:
                content = py_file.read_text()
                if regex.search(content):
                    return True
            except:
                pass
        return False

    def _count_pattern(self, directory, pattern):
        """Conta ocorrências de padrão em arquivos Python."""
        regex = re.compile(pattern)
        count = 0
        for py_file in Path(directory).rglob('*.py'):
            try:
                content = py_file.read_text()
                count += len(regex.findall(content))
            except:
                pass
        return count
