"""
Serviços da aplicação core - BOT FEMME INOVA.

Lógica de negócio centralizada para:
- Chat com IA (OpenAI GPT)
- Busca vetorial (RAG)
- Geração de embeddings
"""

import logging
import time
from typing import List, Dict, Optional, Tuple
from django.conf import settings
from django.utils import timezone
from django.db import transaction
from openai import OpenAI
from pgvector.django import CosineDistance

from .models import (
    Convenio, 
    KnowledgeChunk, 
    ChatSession, 
    ChatMessage, 
    ChatMetrics
)
from .constants import (
    OPENAI_CHAT_MODEL,
    OPENAI_EMBEDDING_MODEL,
    DEFAULT_RETRIEVAL_TOP_K,
    DEFAULT_RETRIEVAL_THRESHOLD,
    DEFAULT_MAX_CONTEXT_TOKENS,
)

logger = logging.getLogger(__name__)


class ChatService:
    """
    Serviço de chat com IA usando OpenAI GPT e RAG.
    """
    
    def __init__(self):
        """Inicializa cliente OpenAI."""
        if not settings.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY não configurada no settings")
        
        self.client = OpenAI(
            api_key=settings.OPENAI_API_KEY,
            timeout=30.0,
            max_retries=2
        )
    
    def generate_embedding(self, text: str) -> List[float]:
        """
        Gera embedding de um texto usando OpenAI.
        
        Args:
            text: Texto para gerar embedding
            
        Returns:
            Lista de floats representando o vetor de embedding
        """
        try:
            response = self.client.embeddings.create(
                model=OPENAI_EMBEDDING_MODEL,
                input=text,
                encoding_format="float"
            )
            return response.data[0].embedding
        except Exception as e:
            logger.error(f"Erro ao gerar embedding: {e}")
            raise
    
    def search_similar_chunks(
        self,
        convenio: Convenio,
        query_embedding: List[float],
        top_k: int = None,
        threshold: float = None,
        area_id: int = None
    ) -> List[Tuple[KnowledgeChunk, float]]:
        """
        Busca chunks similares usando busca vetorial.
        
        Args:
            convenio: Convênio para filtrar chunks
            query_embedding: Vetor de embedding da query
            top_k: Número máximo de chunks a retornar
            threshold: Threshold máximo de distância (0-1, menor = mais similar)
            area_id: ID da área para filtrar (opcional)
            
        Returns:
            Lista de tuplas (chunk, similarity_score)
        """
        top_k = top_k or convenio.retrieval_top_k or DEFAULT_RETRIEVAL_TOP_K
        threshold = threshold or convenio.retrieval_threshold or DEFAULT_RETRIEVAL_THRESHOLD
        
        # Query base: chunks ativos do convênio com embedding
        queryset = KnowledgeChunk.objects.filter(
            convenio=convenio,
            active=True,
            embedding__isnull=False
        )
        
        # Filtrar por área se especificado
        if area_id:
            queryset = queryset.filter(area_id=area_id)
        
        # Busca vetorial com pgvector - ordenar por distância (menor = mais similar)
        queryset = queryset.annotate(
            distance=CosineDistance('embedding', query_embedding)
        ).order_by('distance')
        
        # Aplicar threshold de distância se especificado
        if threshold is not None:
            queryset = queryset.filter(distance__lte=threshold)
        
        # Limitar resultados
        chunks_with_distance = queryset[:top_k]
        
        # Retornar como lista de tuplas (chunk, similarity)
        # Similarity = 1 - distance para manter compatibilidade
        results = [(chunk, 1 - chunk.distance) for chunk in chunks_with_distance]
        
        return results
    
    def build_context(
        self,
        chunks: List[Tuple[KnowledgeChunk, float]],
        max_tokens: int = None
    ) -> str:
        """
        Constrói contexto a partir dos chunks recuperados.
        
        Args:
            chunks: Lista de tuplas (chunk, similarity)
            max_tokens: Limite máximo de tokens (aproximado)
            
        Returns:
            String com contexto formatado
        """
        max_tokens = max_tokens or DEFAULT_MAX_CONTEXT_TOKENS
        
        context_parts = []
        total_chars = 0
        max_chars = max_tokens * 4  # Aproximação: 1 token ≈ 4 chars
        
        for chunk, similarity in chunks:
            chunk_text = f"[{chunk.title}]\n{chunk.content}\n"
            chunk_chars = len(chunk_text)
            
            if total_chars + chunk_chars > max_chars:
                break
            
            context_parts.append(chunk_text)
            total_chars += chunk_chars
        
        if not context_parts:
            return "Nenhuma informação relevante encontrada na base de conhecimento."
        
        return "\n---\n".join(context_parts)
    
    def get_system_prompt(self, convenio: Convenio) -> str:
        """
        Obtém system prompt do convênio.
        
        Args:
            convenio: Convênio
            
        Returns:
            System prompt formatado
        """
        # Usa custom_system_prompt se definido, senão usa template
        if convenio.custom_system_prompt:
            prompt_template = convenio.custom_system_prompt
        elif convenio.system_prompt_template:
            prompt_template = convenio.system_prompt_template.content
        else:
            # Fallback para template padrão
            from .models import SystemPromptTemplate
            default_template = SystemPromptTemplate.objects.filter(
                is_default=True,
                active=True
            ).first()
            if default_template:
                prompt_template = default_template.content
            else:
                prompt_template = "Você é um assistente do FEMME especializado em esclarecer dúvidas sobre convênios."
        
        # Substituir variáveis
        return prompt_template.format(
            convenio_name=convenio.name,
            portal_url=convenio.portal_url or "N/A",
            plans_url=convenio.plans_url or "N/A",
            contact_email=convenio.contact_email or "N/A",
            contact_phone=convenio.contact_phone or "N/A",
            updated_at=convenio.knowledge_base_updated_at.strftime('%d/%m/%Y') if convenio.knowledge_base_updated_at else "N/A"
        )
    
    def get_conversation_history(
        self,
        session: ChatSession,
        max_messages: int = 10
    ) -> List[Dict[str, str]]:
        """
        Obtém histórico de mensagens da sessão.
        
        Args:
            session: Sessão de chat
            max_messages: Número máximo de mensagens a incluir
            
        Returns:
            Lista de dicts com role e content
        """
        messages = session.messages.order_by('-created_at')[:max_messages]
        
        history = []
        for msg in reversed(list(messages)):
            # Mapear message_type para role do OpenAI
            if msg.message_type == 'user':
                role = 'user'
            elif msg.message_type == 'bot':
                role = 'assistant'
            else:
                role = 'system'
            
            history.append({
                'role': role,
                'content': msg.content
            })
        
        return history
    
    def send_message(
        self,
        user,
        convenio: Convenio,
        message: str,
        session_id: str = None,
        area_id: int = None
    ) -> Dict:
        """
        Processa mensagem do usuário e retorna resposta do assistente.
        
        Args:
            user: Usuário Django
            convenio: Convênio selecionado
            message: Mensagem do usuário
            session_id: ID da sessão (UUID string) ou None para criar nova
            area_id: ID da área (opcional)
            
        Returns:
            Dict com:
                - success: bool
                - message: str (resposta do bot)
                - session_id: str (UUID)
                - error: str (se houver erro)
        """
        start_time = time.time()
        
        try:
            # 1. Obter ou criar sessão
            if session_id:
                try:
                    session = ChatSession.objects.get(
                        session_id=session_id,
                        user=user,
                        is_active=True
                    )
                    # Atualizar área se fornecida e diferente
                    if area_id and session.area_id != area_id:
                        session.area_id = area_id
                        session.save(update_fields=['area_id'])
                        logger.info(f"Área da sessão {session.id} atualizada para {area_id}")
                except ChatSession.DoesNotExist:
                    session = ChatSession.objects.create(
                        user=user,
                        convenio=convenio,
                        area_id=area_id
                    )
            else:
                session = ChatSession.objects.create(
                    user=user,
                    convenio=convenio,
                    area_id=area_id
                )
            
            # 2. Salvar mensagem do usuário (temporária, será atualizada depois)
            user_message = ChatMessage.objects.create(
                session=session,
                message_type=ChatMessage.USER,
                content=message,
                area_id=area_id,
                convenio=convenio
            )
            
            # 3. Gerar embedding da query
            embedding_start = time.time()
            query_embedding = self.generate_embedding(message)
            embedding_latency = int((time.time() - embedding_start) * 1000)
            
            # 4. Buscar chunks similares (RAG)
            retrieval_start = time.time()
            similar_chunks = self.search_similar_chunks(
                convenio=convenio,
                query_embedding=query_embedding,
                area_id=area_id
            )
            retrieval_latency = int((time.time() - retrieval_start) * 1000)
            
            # Determinar se usou contexto (RAG/GPT) ou não (FAQ)
            had_context = len(similar_chunks) > 0
            
            logger.info(f"[RAG] Chunks encontrados: {len(similar_chunks)}")
            if similar_chunks:
                logger.info(f"[RAG] Top 3 chunks: {[(c.title, f'{s:.3f}') for c, s in similar_chunks[:3]]}")
            
            # 5. Construir contexto
            context_start = time.time()
            context = self.build_context(similar_chunks)
            context_latency = int((time.time() - context_start) * 1000)
            logger.info(f"[RAG] Contexto construído: {len(context)} chars")
            logger.info(f"[RAG] Contexto preview: {context[:200]}...")
            
            # 6. Obter system prompt e histórico
            system_prompt = self.get_system_prompt(convenio)
            logger.info(f"[RAG] System prompt: {system_prompt[:200]}...")
            history = self.get_conversation_history(session, max_messages=10)
            
            # 7. Montar mensagens para GPT
            messages = [
                {'role': 'system', 'content': system_prompt},
                {'role': 'system', 'content': f"Base de conhecimento:\n\n{context}"},
            ]
            messages.extend(history)
            messages.append({'role': 'user', 'content': message})
            
            # 8. Chamar OpenAI GPT
            llm_start = time.time()
            response = self.client.chat.completions.create(
                model=OPENAI_CHAT_MODEL,
                messages=messages,
                temperature=0.7,
                max_tokens=800
            )
            llm_latency = int((time.time() - llm_start) * 1000)
            
            bot_response = response.choices[0].message.content
            
            # 9. Atualizar mensagem do usuário com had_context
            user_message.had_context = had_context
            user_message.save(update_fields=['had_context'])
            
            # 10. Salvar mensagem do bot
            bot_message = ChatMessage.objects.create(
                session=session,
                message_type=ChatMessage.BOT,
                content=bot_response,
                area_id=area_id,
                convenio=convenio,
                had_context=had_context
            )
            
            # 11. Salvar métricas
            total_latency = int((time.time() - start_time) * 1000)
            
            # Calcular custos (aproximados)
            prompt_tokens = response.usage.prompt_tokens
            completion_tokens = response.usage.completion_tokens
            total_tokens = response.usage.total_tokens
            
            # Custos em centavos
            embedding_cost = 0.002  # Aproximado
            llm_cost = (prompt_tokens * 0.01 / 1000) + (completion_tokens * 0.03 / 1000)
            total_cost = embedding_cost + llm_cost
            
            # Similaridade média
            avg_similarity = sum(s for _, s in similar_chunks) / len(similar_chunks) if similar_chunks else 0.0
            
            metrics = ChatMetrics.objects.create(
                message=bot_message,
                # Latências
                embedding_latency_ms=embedding_latency,
                search_latency_ms=retrieval_latency,
                context_build_latency_ms=context_latency,
                llm_latency_ms=llm_latency,
                total_latency_ms=total_latency,
                # Custos
                embedding_cost_cents=embedding_cost,
                llm_cost_cents=llm_cost,
                total_cost_cents=embedding_cost + llm_cost,
                # Tokens
                llm_prompt_tokens=prompt_tokens,
                llm_completion_tokens=completion_tokens,
                llm_total_tokens=total_tokens,
                # Retrieval
                chunks_retrieved=len(similar_chunks),
                chunks_in_context=len([c for c, _ in similar_chunks]),
                avg_similarity_score=avg_similarity,
                # Modelos
                model_version=OPENAI_CHAT_MODEL,
                embedding_model_version=OPENAI_EMBEDDING_MODEL,
                temperature=0.7
            )
            
            return {
                'success': True,
                'message': bot_response,
                'session_id': str(session.session_id)
            }
            
        except Exception as e:
            logger.error(f"Erro ao processar mensagem: {e}")
            import traceback
            logger.error(traceback.format_exc())
            
            return {
                'success': False,
                'error': f'Erro ao processar mensagem: {str(e)}',
                'session_id': str(session.session_id) if 'session' in locals() else None
            }


class ConvenioService:
    """Service para operações com convênios."""
    
    @staticmethod
    @transaction.atomic
    def criar_convenio_com_chunks(
        name: str,
        code: int,
        user,
        **kwargs
    ):
        """
        Cria um novo convênio e gera automaticamente os 14 chunks padrão.
        
        Args:
            name: Nome do convênio
            code: Código numérico único
            user: Usuário que está criando
            **kwargs: Campos opcionais (description, contact_email, etc)
            
        Returns:
            Convenio criado com chunks vinculados
            
        Raises:
            ValidationError: Se código já existe ou dados inválidos
        """
        from django.core.exceptions import ValidationError
        from django.db import transaction
        from .models import ChunkTemplate
        
        # Validar código único
        if Convenio.objects.filter(code=code).exists():
            raise ValidationError(f'Código {code} já está em uso.')
        
        # Criar convênio
        convenio = Convenio.objects.create(
            name=name,
            code=code,
            active=False,
            knowledge_base_updated_at=timezone.now().date(),
            **kwargs
        )
        
        logger.info(f'Convênio criado: {convenio.name} (código {convenio.code})')
        
        # Buscar templates ativos (chunks 1-14)
        templates = ChunkTemplate.objects.filter(
            active=True,
            order__lte=14
        ).order_by('order')
        
        if not templates.exists():
            logger.warning('Nenhum template de chunk encontrado. Convênio criado sem chunks.')
            return convenio
        
        # Criar chunks baseados nos templates
        from .models import KnowledgeChunk
        chunks_criados = []
        for template in templates:
            chunk = KnowledgeChunk.objects.create(
                convenio=convenio,
                template=template,
                title=template.title,
                content=template.placeholder_content or '',
                tags=template.category,
                active=True,
                disable_auto_chunking=True
            )
            chunks_criados.append(chunk)
        
        logger.info(f'{len(chunks_criados)} chunks criados para {convenio.name}')
        
        return convenio
    
    @staticmethod
    @transaction.atomic
    def atualizar_convenio(convenio, atualizar_data=True, **campos):
        """
        Atualiza campos do convênio.
        
        Args:
            convenio: Instância do convênio
            atualizar_data: Se deve atualizar knowledge_base_updated_at
            **campos: Campos a atualizar
            
        Returns:
            Convenio atualizado
        """
        from django.db import transaction
        
        for campo, valor in campos.items():
            if hasattr(convenio, campo):
                setattr(convenio, campo, valor)
        
        if atualizar_data:
            convenio.knowledge_base_updated_at = timezone.now().date()
        
        convenio.save()
        
        logger.info(f'Convênio atualizado: {convenio.name}')
        
        return convenio
    
    @staticmethod
    @transaction.atomic
    def criar_chunk_especifico(convenio, title: str, content: str = '', tags: str = '', area_id: Optional[int] = None):
        """
        Cria um chunk específico (além dos 14 padrão).
        
        Args:
            convenio: Convênio ao qual vincular
            title: Título do chunk
            content: Conteúdo
            tags: Tags separadas por vírgula
            area_id: ID da área (opcional)
            
        Returns:
            KnowledgeChunk criado
        """
        from django.db import transaction
        from .models import KnowledgeChunk
        
        chunk = KnowledgeChunk.objects.create(
            convenio=convenio,
            title=title,
            content=content,
            tags=tags,
            area_id=area_id,
            active=True,
            disable_auto_chunking=True,
            template=None
        )
        
        convenio.knowledge_base_updated_at = timezone.now().date()
        convenio.save(update_fields=['knowledge_base_updated_at'])
        
        logger.info(f'Chunk específico criado: {title} para {convenio.name}')
        
        return chunk
    
    @staticmethod
    @transaction.atomic
    def atualizar_chunk(chunk, atualizar_convenio=True, **campos):
        """
        Atualiza um chunk existente.
        
        Args:
            chunk: Instância do chunk
            atualizar_convenio: Se deve atualizar data do convênio
            **campos: Campos a atualizar
            
        Returns:
            KnowledgeChunk atualizado
        """
        from django.db import transaction
        
        for campo, valor in campos.items():
            if hasattr(chunk, campo):
                setattr(chunk, campo, valor)
        
        chunk.save()
        
        if atualizar_convenio:
            chunk.convenio.knowledge_base_updated_at = timezone.now().date()
            chunk.convenio.save(update_fields=['knowledge_base_updated_at'])
        
        logger.info(f'Chunk atualizado: {chunk.title}')
        
        return chunk
    
    @staticmethod
    def gerar_embedding_chunk(chunk) -> bool:
        """
        Gera embedding para um chunk específico.
        
        Args:
            chunk: Chunk para gerar embedding
            
        Returns:
            True se sucesso, False se erro
        """
        try:
            if not chunk.content or len(chunk.content.strip()) < 10:
                logger.warning(f'Chunk {chunk.id} sem conteúdo suficiente para embedding')
                return False
            
            # Usar o método generate_embedding() do próprio modelo
            sucesso = chunk.generate_embedding()
            
            if sucesso:
                logger.info(f'Embedding gerado para chunk: {chunk.title}')
            else:
                logger.warning(f'Falha ao gerar embedding para chunk {chunk.id}')
            
            return sucesso
            
        except Exception as e:
            logger.error(f'Erro ao gerar embedding para chunk {chunk.id}: {e}')
            return False
    
    @staticmethod
    def gerar_embeddings_convenio(convenio, chunk_ids: Optional[List[int]] = None, force: bool = False) -> Dict:
        """
        Gera embeddings para chunks de um convênio.
        
        Args:
            convenio: Convênio
            chunk_ids: IDs específicos de chunks (None = todos)
            force: Forçar regeneração mesmo se já existe
            
        Returns:
            Dict com estatísticas
        """
        if chunk_ids:
            chunks = convenio.knowledge_chunks.filter(
                id__in=chunk_ids,
                active=True
            )
        else:
            chunks = convenio.knowledge_chunks.filter(active=True)
        
        total = chunks.count()
        sucesso = 0
        erro = 0
        pulados = 0
        chunks_processados = []
        
        for chunk in chunks:
            if chunk.embedding is not None and not force:
                pulados += 1
                continue
            
            if ConvenioService.gerar_embedding_chunk(chunk):
                sucesso += 1
                chunks_processados.append(chunk.id)
            else:
                erro += 1
        
        ConvenioService.verificar_e_ativar_convenio(convenio)
        
        logger.info(
            f'Embeddings gerados para {convenio.name}: '
            f'{sucesso} sucesso, {erro} erro, {pulados} pulados'
        )
        
        return {
            'total': total,
            'sucesso': sucesso,
            'erro': erro,
            'pulados': pulados,
            'chunks_processados': chunks_processados
        }
    
    @staticmethod
    def verificar_e_ativar_convenio(convenio) -> bool:
        """
        Verifica se todos os chunks têm embeddings e ativa o convênio.
        
        Args:
            convenio: Convênio a verificar
            
        Returns:
            True se foi ativado, False caso contrário
        """
        chunks_ativos = convenio.knowledge_chunks.filter(active=True)
        
        if not chunks_ativos.exists():
            logger.warning(f'Convênio {convenio.name} sem chunks ativos')
            return False
        
        chunks_sem_embedding = chunks_ativos.filter(embedding__isnull=True).count()
        
        if chunks_sem_embedding == 0:
            if not convenio.active:
                convenio.active = True
                convenio.save(update_fields=['active'])
                logger.info(f'Convênio {convenio.name} ativado automaticamente')
                return True
        else:
            if convenio.active:
                convenio.active = False
                convenio.save(update_fields=['active'])
                logger.info(
                    f'Convênio {convenio.name} desativado: '
                    f'{chunks_sem_embedding} chunks sem embedding'
                )
        
        return False
    
    @staticmethod
    def get_status_convenio(convenio) -> Dict:
        """
        Retorna status detalhado do convênio.
        
        Args:
            convenio: Convênio
            
        Returns:
            Dict com informações de status
        """
        chunks_ativos = convenio.knowledge_chunks.filter(active=True)
        total_chunks = chunks_ativos.count()
        chunks_com_embedding = chunks_ativos.filter(
            embedding__isnull=False
        ).count()
        chunks_sem_embedding = total_chunks - chunks_com_embedding
        
        chunks_template = chunks_ativos.filter(
            template__isnull=False
        ).count()
        
        chunks_especificos = chunks_ativos.filter(
            template__isnull=True
        ).count()
        
        progresso = (chunks_com_embedding / total_chunks * 100) if total_chunks > 0 else 0
        
        pode_ativar = chunks_sem_embedding == 0 and total_chunks > 0
        
        return {
            'total_chunks': total_chunks,
            'chunks_com_embedding': chunks_com_embedding,
            'chunks_sem_embedding': chunks_sem_embedding,
            'chunks_template': chunks_template,
            'chunks_especificos': chunks_especificos,
            'progresso_percentual': round(progresso, 1),
            'pode_ativar': pode_ativar,
            'ativo': convenio.active,
            'ultima_atualizacao': convenio.knowledge_base_updated_at,
        }


# Instância global do serviço
chat_service = ChatService()
