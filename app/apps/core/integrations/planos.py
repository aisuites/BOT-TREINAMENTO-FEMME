"""
Integrações externas para a página de Planos Ativos.

Integra com:
- FEMME API: Autenticação, Unidades, Convênios
- AWS API: Planos por Unidade/Convênio
"""

from __future__ import annotations

import logging
import re
from typing import Any, Dict, List

import httpx
from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)


class IntegrationError(RuntimeError):
    """Erro ao comunicar com integrações externas."""


# URLs Base
FEMME_BASE_URL = "https://agendamento-digital-b3-rw-femme.pixeon.cloud/api/femme"
AWS_DEFAULT_BASE = "https://bi14ljafz0.execute-api.us-east-1.amazonaws.com/dev"

# Cache Keys e TTL
FEMME_TOKEN_CACHE_KEY = "planos:femme_token"
FEMME_TOKEN_TTL = 14 * 60  # 14 minutos

AWS_TOKEN_CACHE_KEY = "planos:aws_token"
AWS_TOKEN_TTL = 55 * 60  # 55 minutos

UNIDADES_CACHE_KEY = "planos:unidades"
CONVENIOS_CACHE_KEY = "planos:convenios"
LIST_CACHE_TTL = 10 * 60  # 10 minutos


def _http_client(**extra: Any) -> httpx.Client:
    """Cria cliente HTTP com timeout padrão."""
    timeout = extra.pop("timeout", 30.0)
    return httpx.Client(timeout=timeout, follow_redirects=False, **extra)


def _require_setting(value: str | None, name: str) -> str:
    """Valida que uma configuração obrigatória existe."""
    if not value:
        raise IntegrationError(f"Configuração obrigatória ausente: {name}")
    return value


def _clean_identifier(value: str | None) -> str:
    """Remove caracteres não numéricos de IDs."""
    return re.sub(r"\D+", "", value or "")


def _get_femme_credentials() -> tuple[str, str]:
    """Obtém credenciais FEMME do settings."""
    login = _require_setting(getattr(settings, "FEMME_LOGIN", None), "FEMME_LOGIN")
    password = _require_setting(getattr(settings, "FEMME_PASSWORD", None), "FEMME_PASSWORD")
    return login, password


def _get_aws_credentials() -> tuple[str, str, str]:
    """Obtém credenciais AWS do settings."""
    client_id = _require_setting(getattr(settings, "AWS_CLIENT_ID", None), "AWS_CLIENT_ID")
    client_secret = _require_setting(getattr(settings, "AWS_CLIENT_SECRET", None), "AWS_CLIENT_SECRET")
    base_url = getattr(settings, "AWS_PLANOS_BASE_URL", AWS_DEFAULT_BASE) or AWS_DEFAULT_BASE
    return client_id, client_secret, base_url.rstrip("/")


def _get_femme_token(force_refresh: bool = False) -> str:
    """
    Obtém token de autenticação FEMME.
    
    Cache: 14 minutos
    Retry automático em 401
    """
    if not force_refresh:
        cached = cache.get(FEMME_TOKEN_CACHE_KEY)
        if cached:
            return cached

    login, password = _get_femme_credentials()
    url = f"{FEMME_BASE_URL}/Autenticacao"
    payload = {"login": login, "senha": password}

    try:
        with _http_client() as client:
            response = client.post(url, json=payload)
            response.raise_for_status()
            token = response.json().get("access_token")
    except httpx.HTTPError as exc:
        logger.exception("Falha ao obter token FEMME: %s", exc)
        raise IntegrationError("Erro ao autenticar com FEMME") from exc

    if not token:
        raise IntegrationError("Resposta da FEMME sem token de acesso")

    cache.set(FEMME_TOKEN_CACHE_KEY, token, FEMME_TOKEN_TTL)
    return token


def _femme_get(path: str) -> List[Dict[str, Any]]:
    """
    Faz requisição GET autenticada na API FEMME.
    
    Retry automático em 401 (token expirado).
    """
    token = _get_femme_token()
    url = f"{FEMME_BASE_URL}/{path.lstrip('/')}"

    try:
        with _http_client() as client:
            response = client.get(url, headers={"Authorization": f"Bearer {token}"})
            if response.status_code == 401:
                # Token expirado - renovar e tentar novamente
                token = _get_femme_token(force_refresh=True)
                response = client.get(url, headers={"Authorization": f"Bearer {token}"})
            response.raise_for_status()
            data = response.json()
    except httpx.HTTPError as exc:
        logger.exception("Erro ao chamar FEMME (%s): %s", path, exc)
        raise IntegrationError("Não foi possível consultar a API FEMME") from exc

    if not isinstance(data, list):
        raise IntegrationError("Resposta inesperada da FEMME")
    return data


def fetch_unidades() -> List[Dict[str, str]]:
    """
    Busca lista de unidades da API FEMME.
    
    Cache: 10 minutos
    Retorna: [{"id": "1", "nome": "Unidade Central"}, ...]
    """
    cached = cache.get(UNIDADES_CACHE_KEY)
    if cached:
        return cached

    raw = _femme_get("unidade")
    unidades: List[Dict[str, str]] = []
    
    for entry in raw:
        unidade_id = str(entry.get("id") or entry.get("idUnidade") or "").strip()
        nome = str(entry.get("nome") or entry.get("str_nome") or "").strip()
        
        # Fallback: se não tem ID mas tem nome, usa nome como ID
        if nome and not unidade_id:
            unidade_id = nome
        
        if unidade_id and nome:
            unidades.append({"id": unidade_id, "nome": nome})

    # Ordena alfabeticamente
    unidades.sort(key=lambda x: x["nome"].lower())
    cache.set(UNIDADES_CACHE_KEY, unidades, LIST_CACHE_TTL)
    return unidades


def fetch_convenios() -> List[Dict[str, str]]:
    """
    Busca lista de convênios da API FEMME.
    
    Cache: 10 minutos
    Retorna: [{"id": "1", "nome": "AMIL"}, ...]
    """
    cached = cache.get(CONVENIOS_CACHE_KEY)
    if cached:
        return cached

    raw = _femme_get("Convenio")
    convenios: List[Dict[str, str]] = []
    
    for entry in raw:
        convenio_id = str(entry.get("id") or entry.get("idConvenio") or "").strip()
        nome = str(entry.get("nomeAutoAgendamento") or entry.get("nome") or "").strip()
        
        if convenio_id and nome:
            convenios.append({"id": convenio_id, "nome": nome})

    # Ordena alfabeticamente
    convenios.sort(key=lambda x: x["nome"].lower())
    cache.set(CONVENIOS_CACHE_KEY, convenios, LIST_CACHE_TTL)
    return convenios


def _get_aws_token(force_refresh: bool = False) -> str:
    """
    Obtém token OAuth2 da AWS.
    
    Cache: 55 minutos
    """
    if not force_refresh:
        cached = cache.get(AWS_TOKEN_CACHE_KEY)
        if cached:
            return cached

    client_id, client_secret, base_url = _get_aws_credentials()
    url = f"{base_url}/token"
    data = {
        "grant_type": "client_credentials",
        "client_id": client_id,
        "client_secret": client_secret,
    }

    try:
        with _http_client() as client:
            response = client.post(url, data=data)
            response.raise_for_status()
            token = response.json().get("access_token")
    except httpx.HTTPError as exc:
        logger.exception("Erro ao obter token AWS: %s", exc)
        raise IntegrationError("Erro ao autenticar com AWS") from exc

    if not token:
        raise IntegrationError("Resposta da AWS sem token de acesso")

    cache.set(AWS_TOKEN_CACHE_KEY, token, AWS_TOKEN_TTL)
    return token


def fetch_planos(unidade_id: str, convenio_id: str) -> List[Dict[str, str]]:
    """
    Busca planos ativos por unidade e convênio da API AWS.
    
    Sem cache (dados dinâmicos).
    
    Args:
        unidade_id: ID da unidade
        convenio_id: ID do convênio
    
    Returns:
        Lista de planos: [
            {
                "id_plano": "123",
                "nome_plano": "Plano Básico",
                "unidade": "Unidade Central",
                "status_plano": "Ativo"
            },
            ...
        ]
    """
    # Limpa IDs (remove não-numéricos)
    unidade_id = _clean_identifier(unidade_id)
    convenio_id = _clean_identifier(convenio_id)
    
    if not unidade_id or not convenio_id:
        raise IntegrationError("Parâmetros inválidos para consulta de planos")

    _, _, base_url = _get_aws_credentials()
    path = f"{base_url}/unidades/{unidade_id}/planos"
    params = {"id_convenio": convenio_id, "id_unidade": unidade_id}
    token = _get_aws_token()

    def _request(bearer: str) -> httpx.Response:
        with _http_client() as client:
            return client.get(
                path,
                params=params,
                headers={"Authorization": f"Bearer {bearer}"},
            )

    try:
        response = _request(token)
        if response.status_code == 401:
            # Token expirado - renovar e tentar novamente
            token = _get_aws_token(force_refresh=True)
            response = _request(token)
        response.raise_for_status()
        data = response.json()
    except httpx.HTTPError as exc:
        logger.exception("Erro ao buscar planos: %s", exc)
        raise IntegrationError("Não foi possível consultar os planos na AWS") from exc

    # Extrai lista de planos (estrutura pode variar)
    payload = (
        data.get("data", {}).get("planos_posto")
        if isinstance(data, dict)
        else None
    )
    if payload is None and isinstance(data, dict):
        payload = data.get("planos_posto") or data.get("data")
    if payload is None:
        payload = data

    if not isinstance(payload, list):
        raise IntegrationError("Resposta inesperada ao listar planos")

    # Normaliza estrutura de retorno
    planos: List[Dict[str, str]] = []
    for plano in payload:
        planos.append(
            {
                "id_plano": str(plano.get("id_plano") or plano.get("id") or ""),
                "nome_plano": str(plano.get("nome_plano") or plano.get("nome") or ""),
                "unidade": str(plano.get("unidade") or ""),
                "status_plano": str(plano.get("status_plano") or plano.get("status") or ""),
            }
        )

    return planos
