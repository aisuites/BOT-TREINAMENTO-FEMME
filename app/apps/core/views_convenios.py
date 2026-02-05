"""
Views para gestão de convênios (interface de gestores).

Interface amigável para CRUD de convênios, separada do admin Django.
"""

from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.db.models import Q, Count
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
import logging

from .models import Convenio, KnowledgeChunk, Area
from .forms import ConvenioForm, ConvenioCreateForm, ChunkForm, ChunkCreateForm
from .services import ConvenioService

logger = logging.getLogger(__name__)


def is_gestor(user):
    """Verifica se usuário é gestor ou admin."""
    return user.groups.filter(name='Gestores').exists() or user.is_superuser


@login_required
@user_passes_test(is_gestor)
def convenios_lista(request):
    """Lista todos os convênios com filtros."""
    
    # Filtros
    busca = request.GET.get('busca', '')
    status = request.GET.get('status', '')  # 'ativo', 'inativo', 'sem_embeddings'
    
    # Query base
    convenios = Convenio.objects.all().annotate(
        total_chunks_ativos=Count('knowledge_chunks', filter=Q(knowledge_chunks__active=True)),
        chunks_com_embedding=Count(
            'knowledge_chunks',
            filter=Q(
                knowledge_chunks__active=True,
                knowledge_chunks__embedding__isnull=False
            )
        )
    ).order_by('-created_at')
    
    # Aplicar filtros
    if busca:
        # Busca por ID do convênio (vindo do select)
        convenios = convenios.filter(id=busca)
    
    if status == 'ativo':
        convenios = convenios.filter(active=True)
    elif status == 'inativo':
        convenios = convenios.filter(active=False)
    elif status == 'sem_embeddings':
        convenios = convenios.filter(
            knowledge_chunks__active=True,
            knowledge_chunks__embedding__isnull=True
        ).distinct()
    
    # Paginação
    paginator = Paginator(convenios, 12)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    # Calcular progresso para cada convênio
    for convenio in page_obj:
        if convenio.total_chunks_ativos > 0:
            convenio.progresso = round(
                (convenio.chunks_com_embedding / convenio.total_chunks_ativos) * 100,
                1
            )
        else:
            convenio.progresso = 0
    
    # Todos os convênios para o select
    todos_convenios = Convenio.objects.all().order_by('name')
    
    context = {
        'page_obj': page_obj,
        'busca': busca,
        'status': status,
        'total_convenios': convenios.count(),
        'todos_convenios': todos_convenios,
    }
    
    return render(request, 'core/convenios_lista.html', context)


@login_required
@user_passes_test(is_gestor)
def convenio_criar(request):
    """Cria novo convênio com auto-geração de chunks."""
    
    if request.method == 'POST':
        form = ConvenioCreateForm(request.POST)
        
        if form.is_valid():
            try:
                # Criar convênio com chunks via service
                convenio = ConvenioService.criar_convenio_com_chunks(
                    name=form.cleaned_data['name'],
                    code=form.cleaned_data['code'],
                    user=request.user
                )
                
                messages.success(
                    request,
                    f'Convênio "{convenio.name}" criado com sucesso! '
                    f'{convenio.knowledge_chunks.count()} chunks gerados automaticamente.'
                )
                
                # Redirecionar para edição
                return redirect('convenio_editar', convenio_id=convenio.id)
                
            except Exception as e:
                logger.error(f'Erro ao criar convênio: {e}')
                messages.error(request, f'Erro ao criar convênio: {str(e)}')
    else:
        form = ConvenioCreateForm()
    
    context = {
        'form': form,
        'titulo': 'Novo Convênio',
    }
    
    return render(request, 'core/convenio_criar.html', context)


@login_required
@user_passes_test(is_gestor)
def convenio_editar(request, convenio_id):
    """Edita convênio existente (dados básicos e chunks)."""
    
    convenio = get_object_or_404(Convenio, id=convenio_id)
    
    # Aba ativa
    aba = request.GET.get('aba', 'dados')  # 'dados', 'chunks', 'status'
    
    # Form de dados básicos
    if request.method == 'POST' and 'salvar_dados' in request.POST:
        form = ConvenioForm(request.POST, instance=convenio)
        
        if form.is_valid():
            ConvenioService.atualizar_convenio(
                convenio,
                atualizar_data=True,
                **form.cleaned_data
            )
            messages.success(request, 'Dados do convênio atualizados com sucesso!')
            return redirect('convenio_editar', convenio_id=convenio.id)
    else:
        form = ConvenioForm(instance=convenio)
    
    # Buscar chunks
    chunks = convenio.knowledge_chunks.filter(active=True).select_related('template').order_by(
        'template__order', 'created_at'
    )
    
    # Status
    status = ConvenioService.get_status_convenio(convenio)
    
    context = {
        'convenio': convenio,
        'form': form,
        'chunks': chunks,
        'status': status,
        'aba': aba,
    }
    
    return render(request, 'core/convenio_editar.html', context)


@login_required
@user_passes_test(is_gestor)
@require_http_methods(['POST'])
def convenio_gerar_embeddings(request, convenio_id):
    """Gera embeddings para chunks do convênio."""
    
    convenio = get_object_or_404(Convenio, id=convenio_id)
    
    # Verificar se é para gerar todos ou específicos
    chunk_ids = request.POST.getlist('chunk_ids[]')
    force = request.POST.get('force', 'false') == 'true'
    
    if chunk_ids:
        chunk_ids = [int(id) for id in chunk_ids]
    else:
        chunk_ids = None
    
    try:
        # Gerar embeddings via service
        resultado = ConvenioService.gerar_embeddings_convenio(
            convenio,
            chunk_ids=chunk_ids,
            force=force
        )
        
        # Mensagem de sucesso
        msg = f'Embeddings gerados: {resultado["sucesso"]} sucesso'
        if resultado['erro'] > 0:
            msg += f', {resultado["erro"]} erro'
        if resultado['pulados'] > 0:
            msg += f', {resultado["pulados"]} pulados'
        
        messages.success(request, msg)
        
        return JsonResponse({
            'success': True,
            'message': msg,
            'resultado': resultado
        })
        
    except Exception as e:
        logger.error(f'Erro ao gerar embeddings: {e}')
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


@login_required
@user_passes_test(is_gestor)
def chunk_editar(request, chunk_id):
    """Edita um chunk específico."""
    
    chunk = get_object_or_404(KnowledgeChunk, id=chunk_id)
    
    if request.method == 'POST':
        form = ChunkForm(request.POST, instance=chunk)
        
        if form.is_valid():
            ConvenioService.atualizar_chunk(
                chunk,
                atualizar_convenio=True,
                **form.cleaned_data
            )
            messages.success(request, 'Chunk atualizado com sucesso!')
            return redirect('convenio_editar', convenio_id=chunk.convenio.id) + '?aba=chunks'
    else:
        form = ChunkForm(instance=chunk)
    
    context = {
        'chunk': chunk,
        'form': form,
        'convenio': chunk.convenio,
    }
    
    return render(request, 'core/chunk_editar.html', context)


@login_required
@user_passes_test(is_gestor)
@require_http_methods(['POST'])
def chunk_editar_inline(request, chunk_id):
    """Edita chunk inline (sem formulário Django, direto do accordion)."""
    
    chunk = get_object_or_404(KnowledgeChunk, id=chunk_id)
    convenio = chunk.convenio
    
    try:
        # Pegar dados do POST
        content = request.POST.get('content', '')
        tags = request.POST.get('tags', '')
        active = request.POST.get('active') == 'on'
        
        # Atualizar chunk via service (mantém o título)
        chunk_atualizado = ConvenioService.atualizar_chunk(
            chunk=chunk,
            title=chunk.title,  # Mantém o título original
            content=content,
            tags=tags,
            active=active
        )
        
        messages.success(request, f'✓ Chunk "{chunk_atualizado.title}" atualizado com sucesso!')
        
    except Exception as e:
        logger.error(f'Erro ao atualizar chunk inline: {e}')
        messages.error(request, f'Erro ao atualizar chunk: {str(e)}')
    
    return redirect('convenio_editar', convenio_id=convenio.id) + '?aba=chunks'


@login_required
@user_passes_test(is_gestor)
def chunk_criar(request, convenio_id):
    """Cria chunk específico para convênio."""
    
    convenio = get_object_or_404(Convenio, id=convenio_id)
    
    if request.method == 'POST':
        form = ChunkCreateForm(request.POST)
        
        if form.is_valid():
            try:
                area_id = form.cleaned_data.get('area')
                if area_id:
                    area_id = int(area_id)
                else:
                    area_id = None
                
                chunk = ConvenioService.criar_chunk_especifico(
                    convenio=convenio,
                    title=form.cleaned_data['title'],
                    content=form.cleaned_data.get('content', ''),
                    tags=form.cleaned_data.get('tags', ''),
                    area_id=area_id
                )
                
                messages.success(request, f'Chunk "{chunk.title}" criado com sucesso!')
                return redirect('convenio_editar', convenio_id=convenio.id) + '?aba=chunks'
                
            except Exception as e:
                logger.error(f'Erro ao criar chunk: {e}')
                messages.error(request, f'Erro ao criar chunk: {str(e)}')
    else:
        form = ChunkCreateForm()
    
    context = {
        'form': form,
        'convenio': convenio,
    }
    
    return render(request, 'core/chunk_criar.html', context)


@login_required
@user_passes_test(is_gestor)
@require_http_methods(['POST'])
def chunk_gerar_embedding(request, chunk_id):
    """Gera embedding para um chunk específico."""
    
    chunk = get_object_or_404(KnowledgeChunk, id=chunk_id)
    
    try:
        sucesso = ConvenioService.gerar_embedding_chunk(chunk)
        
        if sucesso:
            # Verificar se pode ativar convênio
            ConvenioService.verificar_e_ativar_convenio(chunk.convenio)
            
            return JsonResponse({
                'success': True,
                'message': 'Embedding gerado com sucesso!'
            })
        else:
            return JsonResponse({
                'success': False,
                'error': 'Chunk sem conteúdo suficiente para gerar embedding.'
            }, status=400)
            
    except Exception as e:
        logger.error(f'Erro ao gerar embedding: {e}')
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


@login_required
@user_passes_test(is_gestor)
def convenio_pdf(request, convenio_id):
    """Gera PDF do convênio."""
    
    convenio = get_object_or_404(Convenio, id=convenio_id)
    
    # Buscar chunks
    chunks = convenio.knowledge_chunks.filter(active=True).select_related('template').order_by(
        'template__order', 'created_at'
    )
    
    # Status
    status = ConvenioService.get_status_convenio(convenio)
    
    try:
        from weasyprint import HTML
        from django.template.loader import render_to_string
        
        # Renderizar HTML
        html_string = render_to_string('core/convenio_pdf.html', {
            'convenio': convenio,
            'chunks': chunks,
            'status': status,
        })
        
        # Gerar PDF
        pdf = HTML(string=html_string).write_pdf()
        
        # Retornar resposta
        response = HttpResponse(pdf, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="convenio_{convenio.code}_{convenio.name}.pdf"'
        
        logger.info(f'PDF gerado para convênio: {convenio.name}')
        
        return response
        
    except ImportError:
        messages.error(request, 'WeasyPrint não está instalado. Instale com: pip install weasyprint')
        return redirect('convenio_editar', convenio_id=convenio.id)
    except Exception as e:
        logger.error(f'Erro ao gerar PDF: {e}')
        messages.error(request, f'Erro ao gerar PDF: {str(e)}')
        return redirect('convenio_editar', convenio_id=convenio.id)
