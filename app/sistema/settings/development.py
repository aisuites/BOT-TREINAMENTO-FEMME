from .base import *

# Em desenvolvimento, usamos configurações menos restritivas
# mas mantemos a estrutura próxima da produção

# Remover WhiteNoise middleware em desenvolvimento
# Django runserver serve arquivos estáticos diretamente via staticfiles_urlpatterns()
MIDDLEWARE = [m for m in MIDDLEWARE if 'whitenoise' not in m.lower()]
