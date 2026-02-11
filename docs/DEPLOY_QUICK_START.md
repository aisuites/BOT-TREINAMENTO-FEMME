# DEPLOY QUICK START - BOT FEMME INOVA

**Guia rápido para deploy em servidor Ubuntu 22.04 limpo**

---

## 🚀 DEPLOY EM 1 COMANDO

```bash
curl -fsSL https://raw.githubusercontent.com/aisuites/BOT-TREINAMENTO-FEMME/main/scripts/deploy_full_auto.sh | sudo bash
```

**Informações necessárias:**
- Email para Let's Encrypt
- Cloudflare API Token
- Domínio da aplicação (ex: bot.seudominio.com)
- OpenAI API Key

**Tempo:** ~10-15 minutos

---

## 📋 CHECKLIST PRÉ-DEPLOY

- [ ] Servidor Ubuntu 22.04 LTS (mínimo 4GB RAM, 40GB disco)
- [ ] Acesso root via SSH
- [ ] Domínio configurado apontando para o servidor
- [ ] Cloudflare API Token (para SSL)
- [ ] OpenAI API Key
- [ ] Portas 80 e 443 liberadas

---

## 🔧 DEPLOY MANUAL (PASSO A PASSO)

### 1. Setup do Servidor

```bash
cd /opt
sudo git clone https://github.com/aisuites/BOT-TREINAMENTO-FEMME.git bot
cd /opt/bot
sudo bash scripts/deploy_setup.sh
```

### 2. Configurar Traefik

```bash
# Criar .env do Traefik
sudo nano /opt/traefik/.env
```

```env
ACME_EMAIL=seu-email@dominio.com
CF_DNS_API_TOKEN=seu-token-cloudflare
```

```bash
# Copiar docker-compose.yml do Traefik (exemplo no repositório)
# Iniciar Traefik
cd /opt/traefik
sudo docker compose up -d
```

### 3. Configurar Aplicação

```bash
cd /opt/bot

# Copiar configuração
cp .env.example .env.development

# Editar configurações
nano .env.development
```

**Variáveis obrigatórias:**

```env
SECRET_KEY=<openssl rand -hex 32>
ALLOWED_HOSTS=seu-dominio.com
CSRF_TRUSTED_ORIGINS=https://seu-dominio.com
DATABASE_URL=postgresql://bot_user:senha@bot_postgres:5432/bot_db
OPENAI_API_KEY=sk-proj-sua-chave
```

### 4. Atualizar Domínio

```bash
# Atualizar docker-compose.yml
sed -i 's/bot-femmeintegra.aisuites.com.br/seu-dominio.com/g' docker-compose.yml
```

### 5. Deploy

```bash
# Build
docker compose build

# Iniciar
docker compose up -d

# Migrations
docker exec bot_web python manage.py migrate

# Estáticos
docker exec bot_web python manage.py collectstatic --noinput

# Criar admin
docker exec -it bot_web python manage.py createsuperuser
```

---

## ✅ VALIDAÇÃO

```bash
# Validar deploy
bash scripts/deploy_validate.sh seu-dominio.com

# Verificar containers
docker ps | grep bot

# Ver logs
docker compose logs -f

# Testar health
curl https://seu-dominio.com/health/
```

---

## 🎯 PRÓXIMOS PASSOS

1. Acessar admin: `https://seu-dominio.com/admin/`
2. Cadastrar áreas e convênios
3. Fazer upload de conhecimento (chunks)
4. Testar chat com assistente

---

## 🔍 TROUBLESHOOTING RÁPIDO

### Containers não iniciam
```bash
docker compose logs
docker compose down && docker compose up -d
```

### SSL não funciona
```bash
docker logs traefik
# Aguardar 2-5 minutos para certificado ser gerado
```

### Erro de migrations
```bash
docker exec bot_web python manage.py migrate
```

### Arquivos estáticos não carregam
```bash
docker exec bot_web python manage.py collectstatic --noinput --clear
```

---

## 📚 DOCUMENTAÇÃO COMPLETA

Para guia detalhado, consulte: [DEPLOY_NOVO_SERVIDOR.md](DEPLOY_NOVO_SERVIDOR.md)

---

**Última atualização:** 11/02/2026
