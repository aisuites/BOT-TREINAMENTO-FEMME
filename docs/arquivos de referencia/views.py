import logging

from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST
from openai import OpenAI

from chat.models import ChatMessage, ChatSession
from convenios.models import Area, Convenio, Faq
from knowledge.models import KnowledgeChunk
from knowledge.services import build_context_from_chunks, search_similar_chunks
from integrations.planos import (
    IntegrationError,
    fetch_convenios,
    fetch_planos,
    fetch_unidades,
)


logger = logging.getLogger(__name__)

def login_view(request):
    if request.user.is_authenticated:
        return redirect("ui:dashboard")

    context = {}
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect("ui:dashboard")
        context["error"] = "Usuário ou senha inválidos. Tente novamente."

    return render(request, "ui/login.html", context)


@login_required(login_url="/")
def dashboard_view(request):
    areas = Area.objects.filter(active=True).order_by("name")
    convenios = Convenio.objects.filter(active=True).order_by("name")
    context = {
        "areas": areas,
        "convenios": convenios,
    }
    return render(request, "ui/dashboard.html", context)


def logout_view(request):
    logout(request)
    return redirect("ui:login")


@login_required(login_url="/")
@require_GET
def faq_data(request):
    convenio_id = request.GET.get("convenio")

    if not convenio_id:
        return JsonResponse({"error": "Convênio é obrigatório."}, status=400)

    faqs = Faq.objects.filter(active=True, convenio_id=convenio_id)
    faqs = faqs.order_by("order", "question")

    data = [
        {
            "id": faq.id,
            "question": faq.question,
            "answer": faq.answer,
        }
        for faq in faqs
    ]

    return JsonResponse({"faqs": data})


@login_required(login_url="/")
@require_POST
def chat_message(request):
    """
    Endpoint do chat que processa mensagens do usuário e retorna resposta da IA
    """
    import time
    from decimal import Decimal
    from chat.models import ChatMetrics
    
    # Timing geral
    request_start = time.time()
    metrics_data = {
        'embedding_latency_ms': 0,
        'chunks_retrieved': 0,
        'embedding_cost_cents': Decimal('0'),
        'chunks_in_context': 0,
    }
    
    try:
        user_message = request.POST.get('message', '').strip()
        convenio_id = request.POST.get('convenio_id')
        session_id = request.POST.get('session_id')
        
        if not user_message:
            return JsonResponse({"error": "Mensagem não pode ser vazia."}, status=400)
        
        if not convenio_id:
            return JsonResponse({"error": "Convênio não selecionado."}, status=400)
        
        if not settings.OPENAI_API_KEY:
            return JsonResponse(
                {"error": "Sistema temporariamente indisponível. Entre em contato com TI."},
                status=503
            )
        
        # Obter convênio
        try:
            convenio = Convenio.objects.get(id=convenio_id, active=True)
        except Convenio.DoesNotExist:
            return JsonResponse({"error": "Convênio inválido."}, status=400)
        
        # Obter ou criar sessão
        session = None
        if session_id:
            try:
                session = ChatSession.objects.get(
                    id=session_id,
                    user=request.user,
                    ended_at__isnull=True
                )
                if session.convenio_id != convenio.id:
                    session = None
            except ChatSession.DoesNotExist:
                pass
        
        if not session:
            session = ChatSession.objects.filter(
                user=request.user,
                convenio=convenio,
                ended_at__isnull=True,
            ).order_by('-created_at').first()
        
        if not session:
            session = ChatSession.objects.create(
                user=request.user,
                convenio=convenio,
            )
        
        # Salvar mensagem do usuário
        user_chat_message = ChatMessage.objects.create(
            session=session,
            message_type=ChatMessage.USER,
            content=user_message,
        )
        
        # === 1. EMBEDDING + BUSCA ===
        embedding_start = time.time()
        similar_chunks = []
        
        try:
            similar_chunks = search_similar_chunks(
                query_text=user_message,
                convenio_id=convenio.id,
                limit=convenio.retrieval_top_k,
                threshold=convenio.retrieval_threshold
            )
            embedding_end = time.time()
            metrics_data['embedding_latency_ms'] = int((embedding_end - embedding_start) * 1000)
            metrics_data['chunks_retrieved'] = len(similar_chunks)
            
            # Calcular custo do embedding (aproximação: 1 palavra ≈ 1.3 tokens)
            query_tokens = len(user_message.split()) * 1.3
            embedding_cost = query_tokens * settings.OPENAI_PRICING['text-embedding-3-small']['input']
            metrics_data['embedding_cost_cents'] = Decimal(str(embedding_cost * 100))
            
            # Calcular similaridade média
            if similar_chunks:
                avg_similarity = sum([1 - chunk.distance for chunk in similar_chunks]) / len(similar_chunks)
                metrics_data['avg_similarity_score'] = round(avg_similarity, 4)
            
        except Exception as e:
            print(f"Erro ao buscar chunks: {e}")
            import traceback
            traceback.print_exc()
        
        # Verificar se há chunks disponíveis
        if not similar_chunks:
            # Verificar se há chunks cadastrados mas sem embeddings
            chunks_without_embedding = KnowledgeChunk.objects.filter(
                convenio=convenio,
                active=True,
                embedding__isnull=True
            ).count()
            
            if chunks_without_embedding > 0:
                return JsonResponse({
                    "error": f"Base de conhecimento ainda não processada. {chunks_without_embedding} chunks aguardando geração de embeddings. Aguarde alguns minutos e tente novamente.",
                }, status=503)
            
            total_chunks = KnowledgeChunk.objects.filter(convenio=convenio, active=True).count()
            if total_chunks == 0:
                return JsonResponse({
                    "error": "Este convênio ainda não possui base de conhecimento cadastrada. Entre em contato com o administrador.",
                }, status=503)
            
            # Se há chunks mas nenhum foi encontrado (threshold muito restritivo?)
            similar_chunks = []
        
        # === 2. CONSTRUIR CONTEXTO ===
        context_start = time.time()
        context = build_context_from_chunks(similar_chunks)
        context_end = time.time()
        metrics_data['context_build_latency_ms'] = int((context_end - context_start) * 1000)
        metrics_data['chunks_in_context'] = len(similar_chunks)
        
        # Construir histórico da conversa (últimas 10 mensagens)
        history_messages = ChatMessage.objects.filter(
            session=session
        ).order_by('-created_at')[:10]
        
        conversation_history = []
        for msg in reversed(history_messages):
            if msg.id == user_chat_message.id:
                continue
            role = "assistant" if msg.message_type == ChatMessage.BOT else "user"
            conversation_history.append({
                "role": role,
                "content": msg.content,
            })
        
        # === 3. PREPARAR MENSAGENS ===
        # Usar system prompt do convênio
        system_prompt = convenio.get_system_prompt()
        system_prompt += f"\n\nCONTEXTO DA BASE DE CONHECIMENTO:\n{context}"
        
        messages = [{"role": "system", "content": system_prompt}]
        
        # Adicionar histórico da conversa
        messages.extend(conversation_history)
        
        # Adicionar mensagem atual do usuário
        messages.append({
            "role": "user",
            "content": user_message
        })
        
        # === 4. CHAMAR LLM ===
        llm_start = time.time()
        client = OpenAI(api_key=settings.OPENAI_API_KEY)
        
        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
                temperature=0.7,
                max_tokens=800,
            )
            llm_end = time.time()
            
            bot_response = response.choices[0].message.content
            
            # Métricas LLM
            metrics_data['llm_latency_ms'] = int((llm_end - llm_start) * 1000)
            metrics_data['llm_prompt_tokens'] = response.usage.prompt_tokens
            metrics_data['llm_completion_tokens'] = response.usage.completion_tokens
            metrics_data['llm_total_tokens'] = response.usage.total_tokens
            metrics_data['model_version'] = response.model
            
            # Calcular custo LLM
            llm_cost = (
                response.usage.prompt_tokens * settings.OPENAI_PRICING['gpt-4o-mini']['input'] +
                response.usage.completion_tokens * settings.OPENAI_PRICING['gpt-4o-mini']['output']
            )
            metrics_data['llm_cost_cents'] = Decimal(str(llm_cost * 100))
            metrics_data['total_cost_cents'] = metrics_data['embedding_cost_cents'] + metrics_data['llm_cost_cents']
            
            # Salvar resposta do bot
            bot_message = ChatMessage.objects.create(
                session=session,
                message_type=ChatMessage.BOT,
                content=bot_response,
                model_name=response.model,
                had_context=bool(similar_chunks),
                total_tokens=response.usage.total_tokens
            )
            
            # === 5. SALVAR MÉTRICAS ===
            request_end = time.time()
            metrics_data['total_latency_ms'] = int((request_end - request_start) * 1000)
            metrics_data['retrieval_top_k'] = convenio.retrieval_top_k
            metrics_data['retrieval_threshold'] = convenio.retrieval_threshold
            
            ChatMetrics.objects.create(
                message=bot_message,
                **metrics_data
            )
            
            return JsonResponse({
                "success": True,
                "message": bot_response,
                "session_id": str(session.id),
                "metrics": {
                    "latency_ms": metrics_data['total_latency_ms'],
                    "cost_usd": float(metrics_data['total_cost_cents']) / 100,
                    "chunks_used": metrics_data['chunks_in_context']
                }
            })
            
        except Exception as e:
            return JsonResponse(
                {
                    "error": "Erro ao processar resposta. Tente novamente.",
                    "details": str(e) if settings.DEBUG else None
                },
                status=500
            )
    
    except Exception as e:
        return JsonResponse(
            {
                "error": "Erro interno do servidor.",
                "details": str(e) if settings.DEBUG else None
            },
            status=500
        )


@login_required(login_url="/")
def planos_ativos_view(request):
    return render(request, "ui/planos_ativos.html")


def _integration_json_response(callback, *args, **kwargs):
    try:
        data = callback(*args, **kwargs)
        return JsonResponse({"results": data})
    except IntegrationError as exc:
        logger.warning("Integration error: %s", exc)
        return JsonResponse({"error": str(exc)}, status=502)
    except Exception as exc:  # pragma: no cover - defensive
        logger.exception("Unexpected integration failure")
        return JsonResponse({"error": "Serviço temporariamente indisponível."}, status=500)


@login_required(login_url="/")
@require_GET
def planos_unidades_api(request):
    return _integration_json_response(fetch_unidades)


@login_required(login_url="/")
@require_GET
def planos_convenios_api(request):
    return _integration_json_response(fetch_convenios)


@login_required(login_url="/")
@require_GET
def planos_list_api(request):
    unidade_id = request.GET.get("unidade_id", "").strip()
    convenio_id = request.GET.get("convenio_id", "").strip()
    if not unidade_id or not convenio_id:
        return JsonResponse({"error": "Parâmetros obrigatórios: unidade_id e convenio_id."}, status=400)
    return _integration_json_response(fetch_planos, unidade_id, convenio_id)
