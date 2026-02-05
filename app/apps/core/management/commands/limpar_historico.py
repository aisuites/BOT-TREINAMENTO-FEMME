"""
Comando para limpar histórico detalhado antigo.

Remove mensagens, sessões e métricas detalhadas mais antigas que N dias,
mantendo apenas os dados agregados em MetricasAgregadas.
"""

from django.core.management.base import BaseCommand
from apps.core.models import ChatMessage, ChatSession, ChatMetrics
from datetime import datetime, timedelta


class Command(BaseCommand):
    help = 'Remove histórico detalhado de mensagens e métricas antigas'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--dias',
            type=int,
            default=90,  # 3 meses
            help='Manter últimos N dias (padrão: 90)'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Simular sem deletar'
        )
    
    def handle(self, *args, **options):
        dias = options['dias']
        dry_run = options['dry_run']
        
        data_limite = datetime.now() - timedelta(days=dias)
        
        self.stdout.write(f'\n{"="*60}')
        self.stdout.write(f'🗑️  LIMPEZA DE HISTÓRICO DETALHADO')
        self.stdout.write(f'{"="*60}\n')
        self.stdout.write(f'Data limite: {data_limite.date()} ({dias} dias atrás)')
        self.stdout.write(f'Modo: {"DRY RUN (simulação)" if dry_run else "PRODUÇÃO"}\n')
        
        # 1. Contar registros a deletar
        self.stdout.write('📊 Contando registros...\n')
        
        mensagens = ChatMessage.objects.filter(created_at__lt=data_limite)
        sessoes = ChatSession.objects.filter(started_at__lt=data_limite)
        metricas = ChatMetrics.objects.filter(message__created_at__lt=data_limite)
        
        total_mensagens = mensagens.count()
        total_sessoes = sessoes.count()
        total_metricas = metricas.count()
        
        self.stdout.write(f'  📝 Mensagens: {total_mensagens:,}')
        self.stdout.write(f'  💬 Sessões: {total_sessoes:,}')
        self.stdout.write(f'  📊 Métricas: {total_metricas:,}')
        self.stdout.write(f'  📦 Total: {total_mensagens + total_sessoes + total_metricas:,}\n')
        
        if total_mensagens == 0 and total_sessoes == 0:
            self.stdout.write(self.style.SUCCESS('✅ Nenhum registro para deletar'))
            return
        
        if dry_run:
            self.stdout.write(self.style.WARNING(
                '\n🔍 DRY RUN - Nada foi deletado\n'
            ))
            self.stdout.write('Para executar a limpeza, rode sem --dry-run')
            return
        
        # 2. Confirmar
        self.stdout.write(self.style.WARNING(
            f'\n⚠️  ATENÇÃO: Isso irá deletar {total_mensagens + total_sessoes:,} registros!'
        ))
        self.stdout.write('Os dados agregados em MetricasAgregadas serão mantidos.\n')
        
        confirmacao = input('Confirmar? (digite "SIM" para continuar): ')
        
        if confirmacao != 'SIM':
            self.stdout.write(self.style.ERROR('❌ Operação cancelada'))
            return
        
        # 3. Deletar
        self.stdout.write('\n🗑️  Deletando registros...\n')
        
        # ChatMetrics (deletar primeiro, tem FK para ChatMessage)
        if total_metricas > 0:
            deleted_metricas = metricas.delete()
            self.stdout.write(f'  ✅ Métricas deletadas: {deleted_metricas[0]:,}')
        
        # ChatMessage (cascade deleta ChatMetrics se ainda houver)
        if total_mensagens > 0:
            deleted_mensagens = mensagens.delete()
            self.stdout.write(f'  ✅ Mensagens deletadas: {deleted_mensagens[0]:,}')
        
        # ChatSession (cascade deleta mensagens relacionadas)
        if total_sessoes > 0:
            deleted_sessoes = sessoes.delete()
            self.stdout.write(f'  ✅ Sessões deletadas: {deleted_sessoes[0]:,}')
        
        self.stdout.write(f'\n{"="*60}')
        self.stdout.write(self.style.SUCCESS(
            f'✅ HISTÓRICO LIMPO (mantidos últimos {dias} dias)'
        ))
        self.stdout.write(f'{"="*60}\n')
        self.stdout.write('💡 Dados agregados em MetricasAgregadas foram preservados')
