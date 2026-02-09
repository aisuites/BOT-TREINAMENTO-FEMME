from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth import authenticate, login as auth_login, logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from .models import Area, Convenio, Faq
from .services import ChatService
import logging

logger = logging.getLogger(__name__)

def health_check(request):
    """Health check endpoint"""
    return JsonResponse({
        'status': 'healthy',
        'service': 'bot'
    })


def login_view(request):
    """View de login customizada"""
    if request.user.is_authenticated:
        return redirect('core:home')
    
    error = None
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            auth_login(request, user)
            next_url = request.GET.get('next', 'core:home')
            return redirect(next_url)
        else:
            error = 'Usuário ou senha incorretos. Tente novamente.'
    
    return render(request, 'core/login.html', {'error': error})


def logout_view(request):
    """View de logout customizada"""
    auth_logout(request)
    return redirect('core:login')


def home(request):
    """View da página principal - redireciona para login ou dashboard"""
    if not request.user.is_authenticated:
        return redirect('core:login')
    
    context = {
        'areas': Area.objects.filter(active=True).order_by('order'),
        'convenios': Convenio.objects.filter(active=True).order_by('name'),
    }
    return render(request, 'core/dashboard.html', context)


@login_required
@require_http_methods(["GET"])
def faq_data(request):
    """API endpoint para retornar FAQs de um convênio"""
    convenio_id = request.GET.get('convenio')
    
    if not convenio_id:
        return JsonResponse({
            'success': False,
            'error': 'Convênio não informado'
        }, status=400)
    
    try:
        convenio = get_object_or_404(Convenio, id=convenio_id, active=True)
        faqs = Faq.objects.filter(
            convenio=convenio,
            active=True
        ).order_by('order', 'question')
        
        faqs_data = [{
            'id': faq.id,
            'question': faq.question,
            'answer': faq.answer,
            'category': faq.category,
        } for faq in faqs]
        
        return JsonResponse({
            'success': True,
            'faqs': faqs_data
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


@login_required
@require_http_methods(["POST"])
def chat_message(request):
    """API endpoint para enviar mensagem ao chat"""
    from .services import chat_service
    import logging
    logger = logging.getLogger(__name__)
    
    message = request.POST.get('message', '').strip()
    convenio_id = request.POST.get('convenio_id')
    session_id = request.POST.get('session_id')
    area_id = request.POST.get('area_id')
    
    # Log para debug
    logger.info(f"[CHAT] Recebido - convenio_id: {convenio_id}, area_id: {area_id}, session_id: {session_id}")
    
    if not message:
        return JsonResponse({
            'success': False,
            'error': 'Mensagem vazia'
        }, status=400)
    
    if not convenio_id:
        return JsonResponse({
            'success': False,
            'error': 'Convênio não informado'
        }, status=400)
    
    try:
        convenio = get_object_or_404(Convenio, id=convenio_id, active=True)
        
        # Processar mensagem com ChatService
        result = chat_service.send_message(
            user=request.user,
            convenio=convenio,
            message=message,
            session_id=session_id,
            area_id=area_id
        )
        
        return JsonResponse(result)
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'Erro ao processar mensagem: {str(e)}'
        }, status=500)


@login_required
def planos_ativos(request):
    """Página de Planos Ativos"""
    context = {
        'page_title': 'Planos Ativos',
        'page_description': 'Consulte os planos de convênio ativos em cada unidade.',
    }
    return render(request, 'core/planos_ativos.html', context)


@login_required
def campanhas(request):
    """Página de Campanhas Ativas"""
    context = {
        'page_title': 'Campanhas Ativas',
        'page_description': 'Acompanhe as campanhas e promoções vigentes.',
    }
    return render(request, 'core/campanhas.html', context)


@login_required
def videos(request):
    """Página de Vídeos de Treinamento"""
    from .models import Video
    
    # Buscar vídeos ativos ordenados
    videos_list = Video.objects.filter(active=True).order_by('order', '-created_at')
    
    context = {
        'page_title': 'Vídeos de Treinamento',
        'page_description': 'Acesse materiais de treinamento e capacitação.',
        'videos': videos_list,
    }
    return render(request, 'core/videos.html', context)


@login_required
def tabela_exames(request):
    """Página de Tabela de Exames Ginecológicos"""
    context = {
        'page_title': 'Tabela de Exames Ginecológicos',
        'page_description': 'Consulte a tabela completa de exames ginecológicos.',
    }
    return render(request, 'core/tabela_exames.html', context)


# ============================================
# PLANOS ATIVOS - APIs de Integração
# ============================================

@login_required
@require_http_methods(["GET"])
def planos_unidades(request):
    """API: Lista unidades disponíveis."""
    from apps.core.integrations.planos import fetch_unidades, IntegrationError
    
    try:
        unidades = fetch_unidades()
        return JsonResponse({'results': unidades})
    except IntegrationError as e:
        logger.error(f"Erro ao buscar unidades: {e}")
        return JsonResponse({'error': str(e)}, status=503)
    except Exception as e:
        logger.exception("Erro inesperado ao buscar unidades")
        return JsonResponse({'error': 'Erro interno do servidor'}, status=500)


@login_required
@require_http_methods(["GET"])
def planos_convenios(request):
    """API: Lista convênios disponíveis."""
    from apps.core.integrations.planos import fetch_convenios, IntegrationError
    
    try:
        convenios = fetch_convenios()
        return JsonResponse({'results': convenios})
    except IntegrationError as e:
        logger.error(f"Erro ao buscar convênios: {e}")
        return JsonResponse({'error': str(e)}, status=503)
    except Exception as e:
        logger.exception("Erro inesperado ao buscar convênios")
        return JsonResponse({'error': 'Erro interno do servidor'}, status=500)


@login_required
@require_http_methods(["GET"])
def planos_lista(request):
    """API: Lista planos por unidade e convênio."""
    from apps.core.integrations.planos import fetch_planos, IntegrationError
    
    unidade_id = request.GET.get('unidade_id')
    convenio_id = request.GET.get('convenio_id')
    
    if not unidade_id or not convenio_id:
        return JsonResponse({
            'error': 'Parâmetros unidade_id e convenio_id são obrigatórios'
        }, status=400)
    
    try:
        planos = fetch_planos(unidade_id, convenio_id)
        return JsonResponse({'results': planos})
    except IntegrationError as e:
        logger.error(f"Erro ao buscar planos: {e}")
        return JsonResponse({'error': str(e)}, status=503)
    except Exception as e:
        logger.exception("Erro inesperado ao buscar planos")
        return JsonResponse({'error': 'Erro interno do servidor'}, status=500)
