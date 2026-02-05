"""
Comando para criar grupos de permissões do sistema.

Grupos:
- Admin: Acesso total (superuser)
- Gestores: Acesso a métricas e relatórios
- Operacional: Acesso ao chat e FAQ (uso normal)
"""

from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType


class Command(BaseCommand):
    help = 'Cria grupos de permissões do sistema'

    def handle(self, *args, **options):
        self.stdout.write('Criando grupos de permissões...\n')

        # ========================================
        # 1. GRUPO OPERACIONAL
        # ========================================
        operacional, created = Group.objects.get_or_create(name='Operacional')
        
        if created:
            self.stdout.write(self.style.SUCCESS('✅ Grupo "Operacional" criado'))
        else:
            self.stdout.write('ℹ️  Grupo "Operacional" já existe')
        
        # Permissões básicas: usar chat e FAQ
        operacional_perms = [
            # Chat
            'view_chatsession',
            'add_chatsession',
            'view_chatmessage',
            'add_chatmessage',
            # FAQ
            'view_faq',
            'view_faqarea',
            # Convênios (visualizar)
            'view_convenio',
        ]
        
        perms = Permission.objects.filter(codename__in=operacional_perms)
        operacional.permissions.set(perms)
        self.stdout.write(f'   → {perms.count()} permissões atribuídas')

        # ========================================
        # 2. GRUPO GESTORES
        # ========================================
        gestores, created = Group.objects.get_or_create(name='Gestores')
        
        if created:
            self.stdout.write(self.style.SUCCESS('✅ Grupo "Gestores" criado'))
        else:
            self.stdout.write('ℹ️  Grupo "Gestores" já existe')
        
        # Permissões: tudo do Operacional + métricas e relatórios
        gestores_perms = operacional_perms + [
            # Métricas (visualizar)
            'view_chatmetrics',
            'view_metricasagregadas',
            # Convênios (editar)
            'change_convenio',
            # FAQ (editar)
            'change_faq',
            'add_faq',
            'change_faqarea',
            'add_faqarea',
            # Knowledge base (visualizar)
            'view_knowledgechunk',
        ]
        
        perms = Permission.objects.filter(codename__in=gestores_perms)
        gestores.permissions.set(perms)
        self.stdout.write(f'   → {perms.count()} permissões atribuídas')

        # ========================================
        # 3. GRUPO ADMIN
        # ========================================
        # Admin = superuser, não precisa de grupo específico
        # Mas vamos criar para organização
        admin, created = Group.objects.get_or_create(name='Admin')
        
        if created:
            self.stdout.write(self.style.SUCCESS('✅ Grupo "Admin" criado'))
        else:
            self.stdout.write('ℹ️  Grupo "Admin" já existe')
        
        # Admin tem todas as permissões
        all_perms = Permission.objects.all()
        admin.permissions.set(all_perms)
        self.stdout.write(f'   → {all_perms.count()} permissões atribuídas (todas)')

        # ========================================
        # RESUMO
        # ========================================
        self.stdout.write('\n' + '='*50)
        self.stdout.write(self.style.SUCCESS('✅ GRUPOS CRIADOS COM SUCESSO'))
        self.stdout.write('='*50)
        self.stdout.write(f'\n📊 Resumo:')
        self.stdout.write(f'   • Operacional: {operacional.permissions.count()} permissões')
        self.stdout.write(f'   • Gestores: {gestores.permissions.count()} permissões')
        self.stdout.write(f'   • Admin: {admin.permissions.count()} permissões')
        self.stdout.write(f'\n💡 Para adicionar usuário a um grupo:')
        self.stdout.write(f'   python manage.py shell -c "from django.contrib.auth import get_user_model; User = get_user_model(); u = User.objects.get(username=\'SEU_USER\'); u.groups.add(Group.objects.get(name=\'Gestores\'))"')
