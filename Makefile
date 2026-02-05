# BOT - MAKEFILE OPERACIONAL
.PHONY: help setup up down restart logs shell dbshell validate solo migrate backup cleanup cleanup-dry

ENV_FILE ?= development
COMPOSE_PROJECT = bot

help:
	@echo "🏗️  BOT - Comandos Operacionais"
	@echo "make setup          - Configuração inicial"
	@echo "make up             - Iniciar modo normal"
	@echo "make solo           - Iniciar modo focado (mais recursos)"
	@echo "make down           - Parar todos os serviços"
	@echo "make logs           - Ver logs em tempo real"
	@echo "make shell          - Shell Django"
	@echo "make dbshell        - Shell PostgreSQL"
	@echo "make validate       - Verificar isolamento"
	@echo "make migrate        - Executar migrations"
	@echo "make backup         - Backup PostgreSQL"
	@echo "make cleanup        - Limpeza Docker (cache + imagens órfãs)"
	@echo "make cleanup-dry    - Simular limpeza (dry-run)"

setup:
	@if [ ! -f .env.$(ENV_FILE) ]; then \
		echo "❌ Arquivo .env.$(ENV_FILE) não encontrado!"; \
		exit 1; \
	fi
	@docker network ls | grep -q traefik_proxy || docker network create traefik_proxy

up: setup
	@docker compose --env-file .env.$(ENV_FILE) up -d

solo: setup
	@docker compose -f docker-compose.yml -f docker-compose.solo.yml --env-file .env.$(ENV_FILE) up -d

down:
	@echo "⏹️  Parando BOT..."
	@docker compose down
	@echo "✅ BOT parado!"

logs:
	@docker compose logs -f

shell:
	@docker compose exec bot_web bash

dbshell:
	@docker compose exec bot_postgres psql -U bot_user -d bot_db

validate:
	@echo "✅ Validando isolamento BOT..."
	@docker ps --format "{{.Names}}\t{{.Ports}}" | grep bot | grep -E "(5432|6379)" || echo "✅ Nenhuma porta exposta"

clean:
	@echo "🧹 Limpando containers órfãos..."
	@docker compose down --remove-orphans
	@docker system prune -f
	@echo "✅ Limpeza concluída!"

migrate:
	@echo "🔄 Executando migrations..."
	@docker compose exec bot_web python manage.py migrate
	@echo "✅ Migrations aplicadas!"

backup:
	@echo "💾 Criando backup PostgreSQL..."
	@mkdir -p backups
	@docker compose exec -T bot_postgres pg_dump -U bot_user bot_db > backups/bot_backup_$$(date +%Y%m%d_%H%M%S).sql
	@echo "✅ Backup criado em backups/"
