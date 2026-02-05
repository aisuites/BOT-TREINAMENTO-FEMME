import os
import logging
from celery import Celery

logger = logging.getLogger(__name__)

# Set the default Django settings module for the 'celery' program.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema.settings.development')

app = Celery('sistema')

# Using a string here means the worker doesn't have to serialize
# the configuration object to child processes.
# - namespace='CELERY' means all celery-related configuration keys
#   should have a `CELERY_` prefix.
app.config_from_object('django.conf:settings', namespace='CELERY')

# Load task modules from all registered Django apps.
app.autodiscover_tasks()

# ============================================
# CELERY BEAT SCHEDULE
# ============================================

from celery.schedules import crontab

app.conf.beat_schedule = {
    # Agregar métricas diariamente às 02:00
    'agregar-metricas-diarias': {
        'task': 'apps.core.tasks.agregar_metricas_diarias',
        'schedule': crontab(hour=2, minute=0),
        'options': {'expires': 3600}  # Expira em 1h se não executar
    },
    # Limpar histórico mensalmente (dia 1 às 03:00)
    'limpar-historico-mensal': {
        'task': 'apps.core.tasks.limpar_historico_antigo',
        'schedule': crontab(day_of_month=1, hour=3, minute=0),
        'options': {'expires': 7200}  # Expira em 2h se não executar
    },
}

@app.task(bind=True, ignore_result=True)
def debug_task(self):
    logger.info(f'Request: {self.request!r}')

if __name__ == '__main__':
    app.start()
