# 🔒 CHECKLIST DE SEGURANÇA - BOT FEMME INOVA

## ✅ CONFIGURAÇÕES IMPLEMENTADAS

### 1. Settings de Produção (`settings/production.py`)

#### Segurança Básica
- [x] `DEBUG = False`
- [x] `ALLOWED_HOSTS` configurado via variável de ambiente
- [x] `SECRET_KEY` forte (50+ caracteres aleatórios)

#### HTTPS e Cookies Seguros
- [x] `SECURE_SSL_REDIRECT = True` - Força HTTPS
- [x] `SESSION_COOKIE_SECURE = True` - Cookie de sessão apenas via HTTPS
- [x] `CSRF_COOKIE_SECURE = True` - Cookie CSRF apenas via HTTPS

#### HSTS (HTTP Strict Transport Security)
- [x] `SECURE_HSTS_SECONDS = 31536000` - 1 ano
- [x] `SECURE_HSTS_INCLUDE_SUBDOMAINS = True`
- [x] `SECURE_HSTS_PRELOAD = True`

#### Proteções Adicionais
- [x] `SECURE_CONTENT_TYPE_NOSNIFF = True` - Previne MIME sniffing
- [x] `SECURE_BROWSER_XSS_FILTER = True` - Ativa filtro XSS do browser
- [x] `X_FRAME_OPTIONS = 'DENY'` - Previne clickjacking

#### Proxy Reverso
- [x] `SECURE_PROXY_SSL_HEADER` configurado para Nginx/Traefik

#### Logging
- [x] Logging estruturado com rotação de arquivos
- [x] Logs separados por nível (INFO, WARNING, ERROR)
- [x] Backup de logs (10 arquivos de 15MB cada)

#### Static Files
- [x] WhiteNoise configurado para servir arquivos estáticos
- [x] Compressão e cache de arquivos estáticos

---

## 📋 CHECKLIST DE DEPLOY

### Antes do Deploy

#### 1. Variáveis de Ambiente
```bash
# Copiar e configurar .env.production
cp .env.production.example .env.production

# Gerar SECRET_KEY forte
docker compose exec bot_web python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"

# Editar .env.production com:
# - SECRET_KEY gerado
# - ALLOWED_HOSTS do domínio
# - Credenciais do banco de dados
# - OPENAI_API_KEY
# - CSRF_TRUSTED_ORIGINS
```

#### 2. Banco de Dados
- [ ] Backup do banco de dados atual
- [ ] Migrations aplicadas
- [ ] Dados de teste removidos

#### 3. Arquivos Estáticos
```bash
docker compose exec bot_web python manage.py collectstatic --noinput
```

#### 4. Verificações de Segurança
```bash
# Executar check de deploy
docker compose exec bot_web python manage.py check --deploy

# Deve retornar: System check identified no issues (0 silenced).
```

#### 5. Testes
```bash
# Executar suite de testes
docker compose exec bot_web python manage.py test

# Verificar cobertura
docker compose exec bot_web coverage run --source='.' manage.py test
docker compose exec bot_web coverage report
```

---

### Durante o Deploy

#### 1. Configurar Servidor Web (Nginx)
```nginx
server {
    listen 80;
    server_name yourdomain.com www.yourdomain.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name yourdomain.com www.yourdomain.com;

    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;
    
    # Configurações SSL recomendadas
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
    ssl_prefer_server_ciphers on;

    location /static/ {
        alias /opt/bot/app/staticfiles/;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }

    location /media/ {
        alias /opt/bot/app/media/;
        expires 7d;
    }

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

#### 2. Configurar SSL/TLS
```bash
# Usando Let's Encrypt (Certbot)
sudo certbot --nginx -d yourdomain.com -d www.yourdomain.com
```

#### 3. Iniciar Aplicação
```bash
# Usar settings de produção
export DJANGO_SETTINGS_MODULE=sistema.settings.production

# Iniciar containers
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

---

### Após o Deploy

#### 1. Monitoramento
- [ ] Verificar logs: `docker compose logs -f bot_web`
- [ ] Testar endpoints principais
- [ ] Verificar métricas de performance
- [ ] Configurar alertas (Sentry, New Relic, etc.)

#### 2. Backup
- [ ] Configurar backup automático do banco de dados
- [ ] Configurar backup de arquivos de mídia
- [ ] Testar restauração de backup

#### 3. Segurança Contínua
- [ ] Configurar firewall (UFW, iptables)
- [ ] Limitar acesso SSH
- [ ] Atualizar dependências regularmente
- [ ] Monitorar vulnerabilidades (Dependabot, Snyk)

---

## 🚨 AVISOS IMPORTANTES

### ⚠️ NUNCA FAÇA EM PRODUÇÃO:
1. ❌ `DEBUG = True`
2. ❌ Expor `SECRET_KEY` no código
3. ❌ Usar `ALLOWED_HOSTS = ['*']`
4. ❌ Desabilitar HTTPS
5. ❌ Usar senhas fracas
6. ❌ Expor portas desnecessárias
7. ❌ Rodar como root
8. ❌ Ignorar warnings de segurança

### ✅ SEMPRE FAÇA:
1. ✅ Use variáveis de ambiente para secrets
2. ✅ Mantenha dependências atualizadas
3. ✅ Monitore logs regularmente
4. ✅ Faça backups frequentes
5. ✅ Teste em staging antes de produção
6. ✅ Use HTTPS em todos os ambientes
7. ✅ Implemente rate limiting
8. ✅ Configure CORS adequadamente

---

## 📊 MÉTRICAS DE SEGURANÇA

### Scores Esperados:
- **Mozilla Observatory:** A+ (90+)
- **Security Headers:** A (90+)
- **SSL Labs:** A+ (90+)
- **OWASP ZAP:** 0 vulnerabilidades críticas

### Ferramentas de Teste:
```bash
# Testar headers de segurança
curl -I https://yourdomain.com

# Verificar SSL/TLS
openssl s_client -connect yourdomain.com:443

# Scan de vulnerabilidades
docker run -t owasp/zap2docker-stable zap-baseline.py -t https://yourdomain.com
```

---

## 📚 REFERÊNCIAS

- [Django Security Checklist](https://docs.djangoproject.com/en/stable/howto/deployment/checklist/)
- [OWASP Top 10](https://owasp.org/www-project-top-ten/)
- [Mozilla Web Security Guidelines](https://infosec.mozilla.org/guidelines/web_security)
- [Let's Encrypt](https://letsencrypt.org/)

---

**Última atualização:** 2025-01-09  
**Responsável:** DevOps Team  
**Status:** ✅ Implementado
