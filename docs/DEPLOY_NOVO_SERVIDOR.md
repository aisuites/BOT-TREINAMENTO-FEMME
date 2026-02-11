# GUIA DE DEPLOY - BOT FEMME INOVA PARA NOVO SERVIDOR

**Data:** 11/02/2026  
**Versão:** 1.0  
**Ambiente:** Produção/Desenvolvimento

---

## 📋 ÍNDICE

1. [Visão Geral](#visão-geral)
2. [Requisitos do Servidor](#requisitos-do-servidor)
3. [Deploy Automático (Recomendado)](#deploy-automático-recomendado)
4. [Deploy Manual](#deploy-manual)
5. [Configuração Pós-Deploy](#configuração-pós-deploy)
6. [Validação e Testes](#validação-e-testes)
7. [Troubleshooting](#troubleshooting)

---

## 🎯 VISÃO GERAL

### Arquitetura da Aplicação

O BOT FEMME INOVA é um assistente de IA para treinamento e suporte interno, utilizando:

- **Aplicação:** Django 4.2+ com Gunicorn
- **Banco de Dados:** PostgreSQL 15 com extensão pgvector
- **Cache/Queue:** Redis 7 (Alpine)
- **Worker:** Celery para tarefas assíncronas
- **Proxy Reverso:** Traefik 2.11 com SSL automático
- **Orquestração:** Docker Compose
- **IA:** OpenAI GPT-4o-mini com RAG (Retrieval Augmented Generation)

### Estrutura de Containers

```
bot_web         → Aplicação Django (porta 8000)
bot_celery      → Worker Celery para tarefas assíncronas
bot_postgres    → PostgreSQL 15 com pgvector
bot_redis       → Cache e message broker
```

### Redes Docker

```
bot_internal    → Rede privada (172.21.0.0/24)
traefik_proxy   → Rede externa (compartilhada com Traefik)
```

### Volumes Persistentes

```
bot_postgres_data  → Dados do PostgreSQL
bot_redis_data     → Dados do Redis
bot_media          → Arquivos de mídia (uploads)
bot_static         → Arquivos estáticos (CSS, JS, imagens)
```

---

## 💻 REQUISITOS DO SERVIDOR

### Sistema Operacional

- **Recomendado:** Ubuntu 22.04 LTS
- **Mínimo:** Ubuntu 20.04 LTS ou Debian 11

### Hardware Mínimo (Desenvolvimento)

- **CPU:** 2 cores
- **RAM:** 4 GB
- **Disco:** 40 GB SSD
- **Rede:** 100 Mbps

### Hardware Recomendado (Produção)

- **CPU:** 4 cores
- **RAM:** 8 GB
- **Disco:** 80 GB SSD
- **Rede:** 1 Gbps

### Software Necessário

- Docker Engine 24.0+
- Docker Compose 2.20+
- Git 2.30+
- Curl/Wget
- OpenSSL

### Portas Necessárias

- **80:** HTTP (Traefik - redirecionamento)
- **443:** HTTPS (Traefik - aplicação)
- **22:** SSH (administração)

**IMPORTANTE:** PostgreSQL (5432) e Redis (6379) NÃO devem ser expostos externamente.

### Requisitos de DNS

- Domínio configurado apontando para o IP do servidor
- Acesso à API do Cloudflare (para certificado SSL via DNS Challenge)

---

## 🚀 DEPLOY AUTOMÁTICO (RECOMENDADO)

### Método 1: Deploy Completo em Um Comando

Este método instala TUDO automaticamente em um servidor Ubuntu 22.04 limpo:

```bash
curl -fsSL https://raw.githubusercontent.com/aisuites/BOT-TREINAMENTO-FEMME/main/scripts/deploy_full_auto.sh | sudo bash
```

**O que será instalado:**
- ✅ Docker + Docker Compose
- ✅ Traefik (proxy reverso com SSL)
- ✅ Aplicação BOT FEMME (do GitHub)
- ✅ PostgreSQL, Redis, Celery
- ✅ Configurações de firewall e otimizações

**Informações necessárias:**
- Email para Let's Encrypt
- Cloudflare API Token
- Domínio da aplicação
- OpenAI API Key
- (Opcional) Credenciais FEMME e AWS

**Tempo estimado:** 10-15 minutos

### Método 2: Deploy em Etapas

Se preferir mais controle, execute os scripts separadamente:

#### Etapa 1: Setup do Servidor

```bash
# Clonar repositório
cd /opt
sudo git clone https://github.com/aisuites/BOT-TREINAMENTO-FEMME.git bot
cd /opt/bot

# Executar setup
sudo bash scripts/deploy_setup.sh
```

#### Etapa 2: Configurar Traefik

```bash
# Criar diretório do Traefik
sudo mkdir -p /opt/traefik/{letsencrypt,oauth2}

# Criar .env do Traefik
sudo nano /opt/traefik/.env
```

Conteúdo do `.env`:

```env
ACME_EMAIL=seu-email@dominio.com
CF_DNS_API_TOKEN=seu-token-cloudflare
```

Criar `docker-compose.yml` do Traefik:

```bash
sudo nano /opt/traefik/docker-compose.yml
```

Conteúdo (ver exemplo completo no repositório).

Iniciar Traefik:

```bash
cd /opt/traefik
sudo docker compose up -d
```

#### Etapa 3: Configurar Aplicação

```bash
cd /opt/bot

# Copiar exemplo de configuração
cp .env.example .env.development

# Editar configurações
nano .env.development
```

**Variáveis obrigatórias:**

```env
SECRET_KEY=<gerar com: openssl rand -hex 32>
ALLOWED_HOSTS=seu-dominio.com,www.seu-dominio.com
CSRF_TRUSTED_ORIGINS=https://seu-dominio.com
DATABASE_URL=postgresql://bot_user:senha_segura@bot_postgres:5432/bot_db
OPENAI_API_KEY=sk-proj-sua-chave-aqui
```

#### Etapa 4: Atualizar docker-compose.yml

```bash
# Atualizar domínio no docker-compose.yml
sed -i 's/bot-femmeintegra.aisuites.com.br/seu-dominio.com/g' docker-compose.yml

# Atualizar senha do PostgreSQL
sed -i 's/dev_bot_password_2025/sua_senha_segura/g' docker-compose.yml
```

#### Etapa 5: Build e Deploy

```bash
# Build da aplicação
docker compose build

# Iniciar containers
docker compose up -d

# Aguardar containers iniciarem
sleep 60

# Executar migrations
docker exec bot_web python manage.py migrate

# Coletar estáticos
docker exec bot_web python manage.py collectstatic --noinput

# Criar superusuário
docker exec -it bot_web python manage.py createsuperuser
```

---

## 🔧 DEPLOY MANUAL

### 1. Preparar Servidor

```bash
# Atualizar sistema
sudo apt update && sudo apt upgrade -y

# Instalar dependências
sudo apt install -y curl wget git make htop vim nano net-tools ufw \
    ca-certificates gnupg lsb-release software-properties-common jq openssl
```

### 2. Instalar Docker

```bash
# Adicionar repositório Docker
sudo mkdir -p /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | \
    sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg

echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] \
  https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable" | \
  sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

# Instalar Docker
sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io \
    docker-buildx-plugin docker-compose-plugin

# Adicionar usuário ao grupo docker
sudo usermod -aG docker $USER
```

### 3. Configurar Firewall

```bash
sudo ufw --force enable
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw reload
```

### 4. Criar Estrutura de Diretórios

```bash
sudo mkdir -p /opt/{bot,traefik}
sudo mkdir -p /opt/traefik/{letsencrypt,oauth2}
sudo mkdir -p /opt/backups/bot
```

### 5. Criar Rede Docker

```bash
docker network create traefik_proxy
```

### 6. Clonar Repositório

```bash
cd /opt
sudo git clone https://github.com/aisuites/BOT-TREINAMENTO-FEMME.git bot
sudo chown -R $USER:$USER /opt/bot
cd /opt/bot
```

### 7. Configurar Variáveis de Ambiente

Siga as instruções da Etapa 3 do Deploy em Etapas.

### 8. Deploy

Siga as instruções da Etapa 5 do Deploy em Etapas.

---

## ⚙️ CONFIGURAÇÃO PÓS-DEPLOY

### 1. Acessar Admin Django

```
https://seu-dominio.com/admin/
```

Faça login com o superusuário criado.

### 2. Cadastrar Áreas

No admin, vá em **Áreas** e cadastre as áreas de atuação:
- Recepção
- Atendimento
- Laboratório
- etc.

### 3. Cadastrar Convênios

No admin, vá em **Convênios** e cadastre os convênios médicos:
- AMIL
- Unimed
- Bradesco Saúde
- etc.

### 4. Fazer Upload de Conhecimento

No admin, vá em **Knowledge Chunks** e faça upload dos documentos de conhecimento:
- Manuais de procedimentos
- Regras de convênios
- FAQs
- Protocolos

### 5. Configurar System Prompts (Opcional)

No admin, vá em **System Prompt Templates** para personalizar o comportamento do assistente.

### 6. Testar Aplicação

1. Acesse `https://seu-dominio.com`
2. Faça login
3. Selecione área e convênio
4. Faça uma pergunta ao assistente
5. Verifique se a resposta está correta

---

## ✅ VALIDAÇÃO E TESTES

### Validação Automática

Execute o script de validação:

```bash
cd /opt/bot
bash scripts/deploy_validate.sh seu-dominio.com
```

Este script verifica:
- ✅ Containers rodando
- ✅ Health checks
- ✅ Conectividade dos serviços
- ✅ Migrations aplicadas
- ✅ Volumes criados
- ✅ Redes configuradas
- ✅ Isolamento de portas
- ✅ Logs sem erros
- ✅ Arquivos estáticos
- ✅ Acesso HTTP/HTTPS
- ✅ Banco de dados
- ✅ Celery worker
- ✅ Variáveis de ambiente
- ✅ Recursos do sistema

### Testes Manuais

#### 1. Testar Health Endpoint

```bash
curl https://seu-dominio.com/health/
```

Deve retornar: `{"status": "healthy"}`

#### 2. Verificar Logs

```bash
cd /opt/bot
docker compose logs -f
```

#### 3. Verificar Containers

```bash
docker ps | grep bot
```

Todos os 4 containers devem estar com status `Up`.

#### 4. Testar Chat

1. Acesse a aplicação
2. Selecione área e convênio
3. Envie uma mensagem
4. Verifique se recebe resposta do assistente

#### 5. Verificar Métricas

Acesse `https://seu-dominio.com/metricas/` e verifique se as métricas estão sendo coletadas.

---

## 🔍 TROUBLESHOOTING

### Problema: Containers não iniciam

**Solução:**

```bash
# Ver logs
docker compose logs

# Recriar containers
docker compose down
docker compose up -d
```

### Problema: Erro de migrations

**Solução:**

```bash
# Executar migrations manualmente
docker exec bot_web python manage.py migrate

# Se persistir, fazer fake migrations
docker exec bot_web python manage.py migrate --fake-initial
```

### Problema: Arquivos estáticos não carregam

**Solução:**

```bash
# Coletar estáticos novamente
docker exec bot_web python manage.py collectstatic --noinput --clear
```

### Problema: Certificado SSL não é gerado

**Solução:**

```bash
# Verificar logs do Traefik
docker logs traefik

# Verificar se domínio está apontando corretamente
dig seu-dominio.com

# Verificar token Cloudflare
cat /opt/traefik/.env
```

### Problema: OpenAI API não funciona

**Solução:**

```bash
# Verificar se API key está configurada
docker exec bot_web printenv OPENAI_API_KEY

# Testar API key manualmente
curl https://api.openai.com/v1/models \
  -H "Authorization: Bearer sua-api-key"
```

### Problema: Banco de dados sem dados

**Solução:**

```bash
# Verificar se migrations foram aplicadas
docker exec bot_web python manage.py showmigrations

# Criar superusuário novamente
docker exec -it bot_web python manage.py createsuperuser
```

### Problema: Celery não processa tarefas

**Solução:**

```bash
# Verificar status do Celery
docker exec bot_celery celery -A sistema inspect ping

# Reiniciar Celery
docker compose restart bot_celery
```

### Problema: Memória insuficiente

**Solução:**

```bash
# Verificar uso de memória
free -h

# Criar swap se necessário
sudo fallocate -l 4G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
```

---

## 📚 RECURSOS ADICIONAIS

### Documentação

- [README.md](../README.md) - Visão geral do projeto
- [DEPLOY_QUICK_START.md](DEPLOY_QUICK_START.md) - Guia rápido
- GitHub: https://github.com/aisuites/BOT-TREINAMENTO-FEMME

### Comandos Úteis

```bash
# Ver logs em tempo real
docker compose logs -f

# Reiniciar aplicação
docker compose restart

# Parar aplicação
docker compose down

# Iniciar aplicação
docker compose up -d

# Rebuild completo
docker compose down
docker compose build --no-cache
docker compose up -d

# Backup do banco
docker exec bot_postgres pg_dump -U bot_user bot_db > backup.sql

# Restaurar backup
cat backup.sql | docker exec -i bot_postgres psql -U bot_user bot_db
```

### Suporte

Para suporte, entre em contato com a equipe de desenvolvimento ou abra uma issue no GitHub.

---

**Última atualização:** 11/02/2026
