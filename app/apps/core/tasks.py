"""
Celery tasks para automação de métricas e embeddings.

Tasks assíncronas para agregação diária de métricas, limpeza de histórico
e geração de embeddings de convênios.
"""

from celery import shared_task
from django.core.management import call_command
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


@shared_task
def agregar_metricas_diarias():
    """
    Agrega métricas do dia anterior.
    
    Executa diariamente às 02:00 AM via Celery Beat.
    Consolida dados de ChatMessage e ChatMetrics em MetricasAgregadas.
    """
    ontem = (datetime.now() - timedelta(days=1)).date()
    
    logger.info(f'Iniciando agregação de métricas para {ontem}')
    
    try:
        call_command('agregar_metricas', data=str(ontem))
        logger.info(f'✅ Métricas agregadas com sucesso para {ontem}')
        return f'Métricas agregadas para {ontem}'
    except Exception as e:
        logger.error(f'❌ Erro ao agregar métricas para {ontem}: {e}')
        raise


@shared_task
def limpar_historico_antigo(dias=90):
    """
    Remove histórico detalhado > N dias.
    
    Executa mensalmente (dia 1 às 03:00 AM) via Celery Beat.
    Mantém MetricasAgregadas (permanente).
    
    Args:
        dias (int): Número de dias a manter (padrão: 90)
    """
    logger.info(f'Iniciando limpeza de histórico (mantendo últimos {dias} dias)')
    
    try:
        call_command('limpar_historico', dias=dias)
        logger.info(f'✅ Histórico limpo com sucesso (mantidos últimos {dias} dias)')
        return f'Histórico limpo (mantidos últimos {dias} dias)'
    except Exception as e:
        logger.error(f'❌ Erro ao limpar histórico: {e}')
        raise


@shared_task
def gerar_embeddings_convenio_async(convenio_id, chunk_ids=None, force=False):
    """
    Gera embeddings para chunks de um convênio de forma assíncrona.
    
    Args:
        convenio_id (int): ID do convênio
        chunk_ids (list): IDs específicos de chunks (None = todos)
        force (bool): Forçar regeneração mesmo se já existe
        
    Returns:
        dict: Estatísticas da geração
    """
    from .models import Convenio
    from .services import ConvenioService
    
    logger.info(f'Iniciando geração de embeddings para convênio {convenio_id}')
    
    try:
        convenio = Convenio.objects.get(id=convenio_id)
        
        resultado = ConvenioService.gerar_embeddings_convenio(
            convenio=convenio,
            chunk_ids=chunk_ids,
            force=force
        )
        
        logger.info(
            f'✅ Embeddings gerados para convênio {convenio.name}: '
            f'{resultado["sucesso"]} sucesso, {resultado["erro"]} erro'
        )
        
        return resultado
        
    except Convenio.DoesNotExist:
        logger.error(f'❌ Convênio {convenio_id} não encontrado')
        raise
    except Exception as e:
        logger.error(f'❌ Erro ao gerar embeddings para convênio {convenio_id}: {e}')
        raise
