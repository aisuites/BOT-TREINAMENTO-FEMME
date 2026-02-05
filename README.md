# 🤖 BOT - ESTRUTURA AUTOSSUFICIENTE

**Versão:** 1.0 | **Data:** 04/01/2026 | **Status:** ✅ Estrutura Completa (Espelho do NTO)

---

## 📋 VISÃO GERAL

Esta aplicação segue estritamente o padrão de isolamento do NTO ("Ilhas Isoladas"):

- ✅ **PostgreSQL dedicado** (`bot_postgres`)
- ✅ **Redis dedicado** (`bot_redis`)
- ✅ **Rede isolada** (`bot_internal` - 172.21.0.0/24)
- ✅ **Volumes nomeados** com prefixo `bot_`

---

## 🚀 COMANDOS OPERACIONAIS

### **Desenvolvimento Normal (Limite Padrão: 1.5GB)**
```bash
cd /opt/bot
make up
```

### **Desenvolvimento Focado (Mais Recursos: 4GB)**
Recomendado quando você está trabalhando ativamente nesta aplicação.
```bash
make solo
```

### **Parar Tudo**
```bash
make down
```

---

## 🔧 TROUBLESHOOTING E GUIA DE CORREÇÃO

### **1. Erro de CSRF (Origin checking failed)**
Se você ver o erro `Origin checking failed`:
1. Verifique se o domínio está em `CSRF_TRUSTED_ORIGINS` no `.env.development`.
2. Reinicie: `docker compose restart bot_web`.

### **2. Erro de Autenticação no Banco**
1. **Reset Radical:** Se mudou a senha no `.env`, o banco antigo não aceitará. Resete:
   ```bash
   make down
   docker volume rm bot_postgres_data
   make solo
   ```

---

## 🌐 ACESSO

- **Aplicação BOT:** https://bot-femmeintegra.aisuites.com.br
- **Admin:** https://bot-femmeintegra.aisuites.com.br/admin/

---

## ⚡ RECURSOS E PERFORMANCE

| Perfil | Memória Alocada (Máx) | Uso Recomendado |
|--------|-----------------------|-----------------|
| **Normal** | ~2.4GB | Rodar em 2º plano ou junto com NTO |
| **Solo** | ~6GB | Desenvolvimento ativo e pesado |

**⚠️ Importante:** Evite rodar BOT e NTO em modo **SOLO** ao mesmo tempo se o servidor tiver menos de 16GB de RAM livre. Prefira alternar ou usar o modo normal.
