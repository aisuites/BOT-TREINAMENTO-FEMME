"""
Views para página de métricas para gestores.

Visualização de métricas agregadas com gráficos interativos,
filtros de período e exportação em PDF.
"""

from django.shortcuts import render
from django.contrib.auth.decorators import login_required, user_passes_test
from django.http import JsonResponse
from django.db.models import Sum, Count, Avg, Q
from django.db.models.functions import TruncDate
from datetime import datetime, timedelta
from django.utils import timezone
from apps.core.models import ChatMessage, ChatSession, ChatMetrics
from apps.core.models_metricas import MetricasAgregadas
import logging

logger = logging.getLogger(__name__)


def is_gestor(user):
    """Verifica se usuário é gestor ou admin."""
    return user.groups.filter(name='Gestores').exists() or user.is_superuser


@login_required
def metricas_view(request):
    """Página principal de métricas."""
    
    # Verificar permissão
    if not is_gestor(request.user):
        from django.http import HttpResponseForbidden
        return HttpResponseForbidden(
            '<h1>Acesso Negado</h1>'
            '<p>Você não tem permissão para acessar esta página.</p>'
            '<p>Apenas usuários do grupo "Gestores" podem visualizar métricas.</p>'
            '<p><a href="/">Voltar para a página inicial</a></p>'
        )
    
    return render(request, 'core/metricas.html')


@login_required
def metricas_api_dados(request):
    """API JSON para dados dos gráficos."""
    
    # Verificar permissão
    if not is_gestor(request.user):
        return JsonResponse({
            'error': 'Acesso negado. Apenas gestores podem acessar esta API.'
        }, status=403)
    
    try:
        # Parsear datas
        data_inicio_str = request.GET.get('data_inicio')
        data_fim_str = request.GET.get('data_fim')
        
        if not data_inicio_str or not data_fim_str:
            return JsonResponse({
                'error': 'Parâmetros data_inicio e data_fim são obrigatórios'
            }, status=400)
        
        data_inicio = datetime.strptime(data_inicio_str, '%Y-%m-%d').date()
        data_fim = datetime.strptime(data_fim_str, '%Y-%m-%d').date()
        
        # Validar período (máximo 1 ano)
        if (data_fim - data_inicio).days > 365:
            return JsonResponse({
                'error': 'Período máximo é de 1 ano'
            }, status=400)
        
        # Determinar se usa dados detalhados ou agregados
        hoje = timezone.now().date()
        limite_detalhado = hoje - timedelta(days=90)
        
        # 1. PERGUNTAS POR DIA
        perguntas_por_dia = _get_perguntas_por_dia(data_inicio, data_fim, limite_detalhado)
        
        # 2. PERGUNTAS POR ÁREA
        perguntas_por_area = _get_perguntas_por_area(data_inicio, data_fim, limite_detalhado)
        
        # 3. PERGUNTAS POR CONVÊNIO
        perguntas_por_convenio = _get_perguntas_por_convenio(data_inicio, data_fim, limite_detalhado)
        
        # 4. TOTAIS
        totais = _get_totais(data_inicio, data_fim, limite_detalhado)
        
        return JsonResponse({
            'perguntas_por_dia': perguntas_por_dia,
            'perguntas_por_area': perguntas_por_area,
            'perguntas_por_convenio': perguntas_por_convenio,
            'totais': totais,
            'periodo': {
                'inicio': data_inicio_str,
                'fim': data_fim_str,
                'dias': (data_fim - data_inicio).days + 1
            }
        })
        
    except ValueError as e:
        return JsonResponse({
            'error': f'Formato de data inválido: {e}'
        }, status=400)
    except Exception as e:
        logger.error(f'Erro ao buscar dados de métricas: {e}', exc_info=True)
        return JsonResponse({
            'error': 'Erro ao buscar dados'
        }, status=500)


def _get_perguntas_por_dia(data_inicio, data_fim, limite_detalhado):
    """Retorna perguntas agrupadas por dia."""
    
    # Se todo período está dentro dos últimos 90 dias, usar dados detalhados
    if data_inicio >= limite_detalhado:
        # Dados detalhados
        from django.db.models.functions import TruncDate
        
        dados = ChatMessage.objects.filter(
            message_type='user',
            created_at__date__range=[data_inicio, data_fim]
        ).annotate(
            data=TruncDate('created_at')
        ).values('data').annotate(
            total=Count('id')
        ).order_by('data')
        
        # Processar dados para separar GPT e FAQ
        resultado = []
        for item in dados:
            data_item = item['data']
            msgs_dia = ChatMessage.objects.filter(
                message_type='user',
                created_at__date=data_item
            )
            resultado.append({
                'data': data_item.strftime('%Y-%m-%d'),
                'total': item['total'],
                'gpt': msgs_dia.filter(had_context=True).count(),
                'faq': msgs_dia.filter(had_context=False).count()
            })
        
        return resultado
        
    else:
        # Dados agregados
        dados = MetricasAgregadas.objects.filter(
            data__range=[data_inicio, data_fim],
            convenio__isnull=True,  # Total geral
            area__isnull=True
        ).values(
            'data', 'total_perguntas', 'perguntas_gpt', 'perguntas_faq'
        ).order_by('data')
        
        return [
            {
                'data': item['data'].strftime('%Y-%m-%d'),
                'total': item['total_perguntas'],
                'gpt': item['perguntas_gpt'],
                'faq': item['perguntas_faq']
            }
            for item in dados
        ]


def _get_perguntas_por_area(data_inicio, data_fim, limite_detalhado):
    """Retorna perguntas agrupadas por área."""
    
    if data_inicio >= limite_detalhado:
        # Dados detalhados - buscar área da própria mensagem
        dados = ChatMessage.objects.filter(
            message_type='user',
            created_at__date__range=[data_inicio, data_fim],
            area__isnull=False
        ).values(
            'area__name'
        ).annotate(
            total=Count('id')
        ).order_by('-total')[:10]  # Top 10
        
        return [
            {
                'area': item['area__name'],
                'total': item['total']
            }
            for item in dados
        ]
    else:
        # Dados agregados
        dados = MetricasAgregadas.objects.filter(
            data__range=[data_inicio, data_fim],
            area__isnull=False
        ).values(
            'area__name'
        ).annotate(
            total=Sum('total_perguntas')
        ).order_by('-total')[:10]
        
        return [
            {
                'area': item['area__name'],
                'total': item['total']
            }
            for item in dados
        ]


def _get_perguntas_por_convenio(data_inicio, data_fim, limite_detalhado):
    """Retorna perguntas agrupadas por convênio."""
    
    if data_inicio >= limite_detalhado:
        # Dados detalhados
        dados = ChatMessage.objects.filter(
            message_type='user',
            created_at__date__range=[data_inicio, data_fim]
        ).values(
            'session__convenio__name'
        ).annotate(
            total=Count('id')
        ).order_by('-total')[:10]
        
        return [
            {
                'convenio': item['session__convenio__name'],
                'total': item['total']
            }
            for item in dados
        ]
    else:
        # Dados agregados
        dados = MetricasAgregadas.objects.filter(
            data__range=[data_inicio, data_fim],
            convenio__isnull=False
        ).values(
            'convenio__name'
        ).annotate(
            total=Sum('total_perguntas')
        ).order_by('-total')[:10]
        
        return [
            {
                'convenio': item['convenio__name'],
                'total': item['total']
            }
            for item in dados
        ]


def _get_totais(data_inicio, data_fim, limite_detalhado):
    """Retorna totais do período."""
    
    if data_inicio >= limite_detalhado:
        # Dados detalhados
        perguntas = ChatMessage.objects.filter(
            message_type='user',
            created_at__date__range=[data_inicio, data_fim]
        )
        
        # Métricas são associadas às mensagens do bot, não do usuário
        mensagens_bot = ChatMessage.objects.filter(
            message_type='bot',
            created_at__date__range=[data_inicio, data_fim]
        )
        
        metricas = ChatMetrics.objects.filter(
            message__in=mensagens_bot
        ).aggregate(
            custo_embedding=Sum('embedding_cost_cents'),
            custo_llm=Sum('llm_cost_cents'),
            custo_total=Sum('total_cost_cents'),
            tokens_total=Sum('llm_total_tokens')
        )
        
        # Converter centavos para reais
        custo_embedding = float((metricas['custo_embedding'] or 0)) / 100
        custo_llm = float((metricas['custo_llm'] or 0)) / 100
        custo_total = float((metricas['custo_total'] or 0)) / 100
        
        return {
            'total_perguntas': perguntas.count(),
            'perguntas_gpt': perguntas.filter(had_context=True).count(),
            'perguntas_faq': perguntas.filter(had_context=False).count(),
            'usuarios_unicos': perguntas.values('session__user').distinct().count(),
            'custo_embedding': float(round(custo_embedding, 6)),
            'custo_llm': float(round(custo_llm, 6)),
            'custo_total': float(round(custo_total, 6)),
            'tokens_total': int(metricas['tokens_total'] or 0)
        }
    else:
        # Dados agregados
        agregados = MetricasAgregadas.objects.filter(
            data__range=[data_inicio, data_fim],
            convenio__isnull=True,
            area__isnull=True
        ).aggregate(
            total_perguntas=Sum('total_perguntas'),
            perguntas_gpt=Sum('perguntas_gpt'),
            perguntas_faq=Sum('perguntas_faq'),
            total_sessoes=Sum('total_sessoes'),
            usuarios_unicos=Sum('usuarios_unicos'),
            custo_embedding=Sum('custo_embedding_cents'),
            custo_llm=Sum('custo_llm_cents'),
            custo_total=Sum('custo_total_cents'),
            tokens_total=Sum('tokens_total')
        )
        
        total_perguntas = int(agregados['total_perguntas'] or 0)
        perguntas_gpt = int(agregados['perguntas_gpt'] or 0)
        perguntas_faq = int(agregados['perguntas_faq'] or 0)
        usuarios_unicos = int(agregados['usuarios_unicos'] or 0)
        
        # Converter centavos para reais
        custo_embedding = float(agregados['custo_embedding'] or 0) / 100
        custo_llm = float(agregados['custo_llm'] or 0) / 100
        custo_total = float(agregados['custo_total'] or 0) / 100
        tokens_total = int(agregados['tokens_total'] or 0)
        
        return {
            'total_perguntas': total_perguntas,
            'perguntas_gpt': perguntas_gpt,
            'perguntas_faq': perguntas_faq,
            'usuarios_unicos': usuarios_unicos,
            'custo_embedding': float(round(custo_embedding, 6)),
            'custo_llm': float(round(custo_llm, 6)),
            'custo_total': float(round(custo_total, 6)),
            'tokens_total': tokens_total
        }
