"""
Comando para agregar métricas diárias.

Consolida dados detalhados de ChatMessage e ChatMetrics em MetricasAgregadas
para permitir análises históricas sem manter dados detalhados indefinidamente.
"""

from django.core.management.base import BaseCommand
from django.db.models import Count, Avg, Sum, Q, Max
from django.db.models.functions import TruncDate
from apps.core.models import ChatMessage, ChatSession, ChatMetrics
from apps.core.models_metricas import MetricasAgregadas
from datetime import datetime, timedelta
import numpy as np


class Command(BaseCommand):
    help = 'Agrega métricas diárias para relatórios históricos'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--data',
            type=str,
            help='Data específica (YYYY-MM-DD). Padrão: ontem'
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='Sobrescrever agregados existentes'
        )
    
    def handle(self, *args, **options):
        # Data a agregar (padrão: ontem)
        if options['data']:
            data = datetime.strptime(options['data'], '%Y-%m-%d').date()
        else:
            data = (datetime.now() - timedelta(days=1)).date()
        
        force = options['force']
        
        self.stdout.write(f'\n{"="*60}')
        self.stdout.write(f'📊 AGREGANDO MÉTRICAS PARA {data}')
        self.stdout.write(f'{"="*60}\n')
        
        # Verificar se já existe
        if not force and MetricasAgregadas.objects.filter(data=data).exists():
            self.stdout.write(self.style.WARNING(
                f'⚠️  Métricas para {data} já existem. Use --force para sobrescrever.'
            ))
            return
        
        # 1. Agregar por convênio + área
        total_agregados = self._agregar_por_convenio_area(data, force)
        
        # 2. Agregar totais gerais
        self._agregar_totais(data, force)
        total_agregados += 1
        
        self.stdout.write(f'\n{"="*60}')
        self.stdout.write(self.style.SUCCESS(
            f'✅ {total_agregados} agregados criados/atualizados para {data}'
        ))
        self.stdout.write(f'{"="*60}\n')
    
    def _agregar_por_convenio_area(self, data, force):
        """Agrega métricas por convênio e área."""
        
        self.stdout.write('1️⃣  Agregando por convênio + área...')
        
        # Buscar todas as combinações de convênio + área do dia
        combinacoes = ChatMessage.objects.filter(
            message_type='user',
            created_at__date=data
        ).values(
            'session__convenio',
            'session__area'
        ).distinct()
        
        total = 0
        
        for comb in combinacoes:
            convenio_id = comb['session__convenio']
            area_id = comb['session__area']
            
            # Filtrar mensagens
            mensagens = ChatMessage.objects.filter(
                message_type='user',
                created_at__date=data,
                session__convenio_id=convenio_id
            )
            
            if area_id:
                mensagens = mensagens.filter(session__area_id=area_id)
            
            # Calcular contadores
            total_perguntas = mensagens.count()
            perguntas_gpt = mensagens.filter(had_context=True).count()
            perguntas_faq = mensagens.filter(had_context=False).count()
            
            # Sessões
            sessoes = ChatSession.objects.filter(
                started_at__date=data,
                convenio_id=convenio_id
            )
            if area_id:
                sessoes = sessoes.filter(area_id=area_id)
            
            total_sessoes = sessoes.count()
            usuarios_unicos = sessoes.values('user').distinct().count()
            
            # Métricas de performance e custo (via ChatMetrics)
            metricas = ChatMetrics.objects.filter(
                message__created_at__date=data,
                message__session__convenio_id=convenio_id
            )
            if area_id:
                metricas = metricas.filter(message__session__area_id=area_id)
            
            stats = metricas.aggregate(
                tempo_medio=Avg('total_latency'),
                custo_total=Sum('total_cost'),
                tokens_total=Sum('total_tokens'),
                tokens_input=Sum('input_tokens'),
                tokens_output=Sum('output_tokens'),
                chunks_medio=Avg('chunks_retrieved')
            )
            
            # Calcular P95 do tempo de resposta
            tempos = list(metricas.values_list('total_latency', flat=True))
            tempo_p95 = np.percentile(tempos, 95) if tempos else None
            
            # Taxa de erro
            total_msgs = mensagens.count()
            msgs_erro = mensagens.filter(error_occurred=True).count()
            taxa_erro = (msgs_erro / total_msgs * 100) if total_msgs > 0 else 0
            
            # Taxa de contexto
            taxa_contexto = (perguntas_gpt / total_perguntas * 100) if total_perguntas > 0 else 0
            
            # Criar ou atualizar agregado
            MetricasAgregadas.objects.update_or_create(
                data=data,
                convenio_id=convenio_id,
                area_id=area_id,
                defaults={
                    'total_perguntas': total_perguntas,
                    'perguntas_gpt': perguntas_gpt,
                    'perguntas_faq': perguntas_faq,
                    'total_sessoes': total_sessoes,
                    'usuarios_unicos': usuarios_unicos,
                    'tempo_resposta_medio': stats['tempo_medio'],
                    'tempo_resposta_p95': tempo_p95,
                    'custo_total': stats['custo_total'] or 0,
                    'tokens_total': stats['tokens_total'] or 0,
                    'tokens_input': stats['tokens_input'] or 0,
                    'tokens_output': stats['tokens_output'] or 0,
                    'taxa_contexto': taxa_contexto,
                    'chunks_medio': stats['chunks_medio'],
                    'taxa_erro': taxa_erro,
                }
            )
            
            total += 1
        
        self.stdout.write(f'   ✅ {total} agregados por convênio/área')
        return total
    
    def _agregar_totais(self, data, force):
        """Agrega totais gerais do dia."""
        
        self.stdout.write('2️⃣  Agregando totais gerais...')
        
        mensagens = ChatMessage.objects.filter(
            message_type='user',
            created_at__date=data
        )
        
        total_perguntas = mensagens.count()
        perguntas_gpt = mensagens.filter(had_context=True).count()
        perguntas_faq = mensagens.filter(had_context=False).count()
        
        sessoes = ChatSession.objects.filter(started_at__date=data)
        total_sessoes = sessoes.count()
        usuarios_unicos = sessoes.values('user').distinct().count()
        
        metricas = ChatMetrics.objects.filter(
            message__created_at__date=data
        )
        
        stats = metricas.aggregate(
            tempo_medio=Avg('total_latency'),
            custo_total=Sum('total_cost'),
            tokens_total=Sum('total_tokens'),
            tokens_input=Sum('input_tokens'),
            tokens_output=Sum('output_tokens'),
            chunks_medio=Avg('chunks_retrieved')
        )
        
        # P95
        tempos = list(metricas.values_list('total_latency', flat=True))
        tempo_p95 = np.percentile(tempos, 95) if tempos else None
        
        # Taxa de erro
        msgs_erro = mensagens.filter(error_occurred=True).count()
        taxa_erro = (msgs_erro / total_perguntas * 100) if total_perguntas > 0 else 0
        
        # Taxa de contexto
        taxa_contexto = (perguntas_gpt / total_perguntas * 100) if total_perguntas > 0 else 0
        
        # Total geral (convenio=None, area=None)
        MetricasAgregadas.objects.update_or_create(
            data=data,
            convenio=None,
            area=None,
            defaults={
                'total_perguntas': total_perguntas,
                'perguntas_gpt': perguntas_gpt,
                'perguntas_faq': perguntas_faq,
                'total_sessoes': total_sessoes,
                'usuarios_unicos': usuarios_unicos,
                'tempo_resposta_medio': stats['tempo_medio'],
                'tempo_resposta_p95': tempo_p95,
                'custo_total': stats['custo_total'] or 0,
                'tokens_total': stats['tokens_total'] or 0,
                'tokens_input': stats['tokens_input'] or 0,
                'tokens_output': stats['tokens_output'] or 0,
                'taxa_contexto': taxa_contexto,
                'chunks_medio': stats['chunks_medio'],
                'taxa_erro': taxa_erro,
            }
        )
        
        self.stdout.write(f'   ✅ Total geral agregado')
        self.stdout.write(f'      • {total_perguntas} perguntas')
        self.stdout.write(f'      • {total_sessoes} sessões')
        self.stdout.write(f'      • {usuarios_unicos} usuários únicos')
