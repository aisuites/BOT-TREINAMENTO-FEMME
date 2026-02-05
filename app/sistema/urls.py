from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from apps.core import views
from apps.core import views_metricas
from apps.core import views_convenios

urlpatterns = [
    path('admin/', admin.site.urls),
    path('health/', views.health_check, name='health'),
    
    # URLs de métricas (fora do namespace)
    path('metricas/', views_metricas.metricas_view, name='metricas'),
    path('metricas/dados/', views_metricas.metricas_api_dados, name='metricas-dados'),
    
    # URLs de convênios (fora do namespace)
    path('convenios/', views_convenios.convenios_lista, name='convenios'),
    path('convenios/novo/', views_convenios.convenio_criar, name='convenio_criar'),
    path('convenios/<int:convenio_id>/', views_convenios.convenio_editar, name='convenio_editar'),
    path('convenios/<int:convenio_id>/pdf/', views_convenios.convenio_pdf, name='convenio_pdf'),
    path('convenios/<int:convenio_id>/gerar-embeddings/', views_convenios.convenio_gerar_embeddings, name='convenio_gerar_embeddings'),
    path('convenios/<int:convenio_id>/chunks/novo/', views_convenios.chunk_criar, name='chunk_criar'),
    path('chunks/<int:chunk_id>/editar/', views_convenios.chunk_editar, name='chunk_editar'),
    path('chunks/<int:chunk_id>/editar-inline/', views_convenios.chunk_editar_inline, name='chunk_editar_inline'),
    path('chunks/<int:chunk_id>/gerar-embedding/', views_convenios.chunk_gerar_embedding, name='chunk_gerar_embedding'),
    
    # URLs do core (chat, FAQ, etc.)
    path('', include(([
        path('', views.home, name='home'),
        path('login/', views.login_view, name='login'),
        path('logout/', views.logout_view, name='logout'),
        path('faq/data/', views.faq_data, name='faq-data'),
        path('chat/message/', views.chat_message, name='chat-message'),
        path('planos-ativos/', views.planos_ativos, name='planos-ativos'),
        path('campanhas/', views.campanhas, name='campanhas'),
        path('videos/', views.videos, name='videos'),
        path('tabela-exames/', views.tabela_exames, name='tabela-exames'),
        # APIs de Planos Ativos
        path('api/planos/unidades/', views.planos_unidades, name='planos-unidades'),
        path('api/planos/convenios/', views.planos_convenios, name='planos-convenios'),
        path('api/planos/lista/', views.planos_lista, name='planos-lista'),
    ], 'core'), namespace='core')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    # Servir arquivos estáticos em desenvolvimento
    from django.contrib.staticfiles.urls import staticfiles_urlpatterns
    urlpatterns += staticfiles_urlpatterns()
