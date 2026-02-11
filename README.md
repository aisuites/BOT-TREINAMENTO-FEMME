# 🤖 BOT FEMME INOVA - Assistente de IA para Treinamento

**Versão:** 2.0 | **Data:** 11/02/2026 | **Status:** ✅ Produção

Assistente de IA com RAG (Retrieval Augmented Generation) para suporte e treinamento interno da equipe FEMME.

---

## 📋 VISÃO GERAL

Sistema de chat inteligente que utiliza OpenAI GPT-4o-mini com base de conhecimento vetorizada (pgvector) para responder dúvidas sobre:

- 📚 Procedimentos e protocolos internos
- 🏥 Regras de convênios médicos
- 🔬 Processos laboratoriais
- 📊 Tabelas de exames
- ❓ FAQs e perguntas frequentes

### Tecnologias

- **Backend:** Django 4.2+ com Python 3.11
- **Banco de Dados:** PostgreSQL 15 + pgvector
- **Cache/Queue:** Redis 7
- **Worker:** Celery
- **IA:** OpenAI GPT-4o-mini
- **Proxy:** Traefik 2.11 (SSL automático)
- **Orquestração:** Docker Compose

### Arquitetura

```
bot_web         → Aplicação Django (porta 8000)
bot_celery      → Worker Celery para tarefas assíncronas
bot_postgres    → PostgreSQL 15 com pgvector
bot_redis       → Cache e message broker
```

**Redes:**
- `bot_internal` (172.21.0.0/24) - Rede privada isolada
- `traefik_proxy` - Rede externa compartilhada

---

## 🚀 DEPLOY RÁPIDO

### Deploy Automático (Recomendado)

Para deploy em servidor Ubuntu 22.04 limpo:

```bash
curl -fsSL https://raw.githubusercontent.com/aisuites/BOT-TREINAMENTO-FEMME/main/scripts/deploy_full_auto.sh | sudo bash
```

**Informações necessárias:**
- Email para Let's Encrypt
- Cloudflare API Token
- Domínio da aplicação
- OpenAI API Key

**Tempo:** ~10-15 minutos

### Deploy Manual

```bash
# 1. Setup do servidor
cd /opt
sudo git clone https://github.com/aisuites/BOT-TREINAMENTO-FEMME.git bot
cd /opt/bot
sudo bash scripts/deploy_setup.sh

# 2. Configurar variáveis
cp .env.example .env.development
nano .env.development

# 3. Deploy
docker compose build
docker compose up -d
docker exec bot_web python manage.py migrate
docker exec bot_web python manage.py collectstatic --noinput
docker exec -it bot_web python manage.py createsuperuser
```

**Documentação completa:** [docs/DEPLOY_NOVO_SERVIDOR.md](docs/DEPLOY_NOVO_SERVIDOR.md)

---

## 💻 DESENVOLVIMENTO LOCAL

### Pré-requisitos

- Docker 24.0+
- Docker Compose 2.20+
- Git 2.30+

### Comandos

```bash
# Iniciar (modo normal - 1.5GB)
cd /opt/bot
make up

# Iniciar (modo solo - 4GB - desenvolvimento ativo)
make solo

# Parar
make down

# Ver logs
make logs

# Rebuild
make rebuild
```

### Acessos

- **Aplicação:** http://localhost:8000
- **Admin:** http://localhost:8000/admin/
- **Health:** http://localhost:8000/health/

---

## � DOCUMENTAÇÃO

- [Guia de Deploy Completo](docs/DEPLOY_NOVO_SERVIDOR.md)
- [Quick Start](docs/DEPLOY_QUICK_START.md)
- [Troubleshooting](docs/DEPLOY_NOVO_SERVIDOR.md#troubleshooting)

---

## 🔧 CONFIGURAÇÃO

### Variáveis de Ambiente Obrigatórias

```env
SECRET_KEY=<gerar com: openssl rand -hex 32>
ALLOWED_HOSTS=seu-dominio.com
CSRF_TRUSTED_ORIGINS=https://seu-dominio.com
DATABASE_URL=postgresql://bot_user:senha@bot_postgres:5432/bot_db
OPENAI_API_KEY=sk-proj-sua-chave-aqui
```

### Variáveis Opcionais

```env
FEMME_LOGIN=seu_login_femme
FEMME_PASSWORD=sua_senha_femme
AWS_CLIENT_ID=seu_client_id
AWS_CLIENT_SECRET=seu_client_secret
```

---

## ✅ VALIDAÇÃO

```bash
# Validar deploy
bash scripts/deploy_validate.sh seu-dominio.com

# Verificar containers
docker ps | grep bot

# Testar health
curl http://localhost:8000/health/
```

---

## 🔍 TROUBLESHOOTING

### Erro de CSRF
```bash
# Verificar CSRF_TRUSTED_ORIGINS no .env
docker compose restart bot_web
```

### Erro de Migrations
```bash
docker exec bot_web python manage.py migrate
```

### Arquivos Estáticos Não Carregam
```bash
docker exec bot_web python manage.py collectstatic --noinput --clear
```

### Reset Completo do Banco
```bash
make down
docker volume rm bot_postgres_data
make up
docker exec bot_web python manage.py migrate
docker exec -it bot_web python manage.py createsuperuser
```

---

## 📊 RECURSOS E PERFORMANCE

| Perfil | Memória | CPU | Uso Recomendado |
|--------|---------|-----|-----------------|
| **Normal** | ~2.4GB | 2 cores | Produção / Background |
| **Solo** | ~6GB | 4 cores | Desenvolvimento ativo |

---

## 🤝 CONTRIBUINDO

1. Fork o projeto
2. Crie uma branch (`git checkout -b feature/nova-funcionalidade`)
3. Commit suas mudanças (`git commit -m 'Adiciona nova funcionalidade'`)
4. Push para a branch (`git push origin feature/nova-funcionalidade`)
5. Abra um Pull Request

---

## 📝 LICENÇA

Propriedade da FEMME Integra - Uso Interno

---

## 📞 SUPORTE

Para suporte técnico, entre em contato com a equipe de desenvolvimento ou abra uma issue no GitHub.

**GitHub:** https://github.com/aisuites/BOT-TREINAMENTO-FEMME
