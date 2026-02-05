# DESCRITIVO FUNCIONAL - BOT FEMME INOVA

## 1. VISÃO GERAL DA APLICAÇÃO

O **BOT FEMME** é uma central interna de dúvidas e conhecimento desenvolvida para o FEMME - Laboratório da Mulher. A aplicação serve como assistente virtual inteligente para aproximadamente 150 colaboradores internos, fornecendo informações sobre convênios médicos, procedimentos, regras de autorização e processos operacionais.

### 1.1. Objetivo Principal

Centralizar e democratizar o acesso ao conhecimento sobre convênios médicos e processos internos, permitindo que colaboradores obtenham respostas rápidas e precisas através de:
- **Perguntas Frequentes (FAQ)** organizadas por convênio
- **Assistente de IA** que responde perguntas com base na base de conhecimento oficial
- **Consulta de Planos Ativos** integrada com sistemas externos

### 1.2. Público-Alvo

- **Usuários Finais**: Colaboradores internos do FEMME (atendimento, enfermagem, comercial, corpo clínico)
- **Administradores de Conteúdo**: Responsáveis por manter a base de conhecimento atualizada
- **Gestores**: Acompanham métricas de uso e qualidade das respostas

---

## 2. FUNCIONALIDADES PRINCIPAIS

### 2.1. Sistema de Autenticação

**Descrição**: Controle de acesso seguro à plataforma.

**Características**:
- Login com usuário e senha
- Sessões persistentes
- Redirecionamento automático para dashboard após login
- Logout seguro

**Fluxo**:
1. Usuário acessa a URL da aplicação
2. Apresenta credenciais (usuário/senha)
3. Sistema valida e cria sessão
4. Redireciona para dashboard principal

---

### 2.2. Dashboard Principal

**Descrição**: Interface central onde o usuário seleciona o convênio e acessa as funcionalidades.

**Elementos da Interface**:
- **Header**: Logo FEMME, nome do usuário logado
- **Seleção de Contexto**: 
  - Dropdown de Áreas (Atendimento, Comercial, Enfermagem, etc.)
  - Dropdown de Convênios (Unimed, Bradesco Saúde, etc.)
- **Ações Principais**:
  - Botão "Ver Perguntas Frequentes"
  - Botão "Perguntar ao Assistente"
  - Link para "Planos Ativos"

**Funcionalidade**:
- Ao selecionar área e convênio, o sistema filtra FAQs e prepara contexto para o chat
- Interface responsiva e moderna
- Feedback visual de carregamento

---

### 2.3. Perguntas Frequentes (FAQ)

**Descrição**: Lista de perguntas e respostas pré-cadastradas para cada convênio.

**Características**:
- Organizadas por convênio
- Ordenação customizável (campo `order`)
- Respostas formatadas com rich text (negrito, listas, links)
- Busca rápida no navegador (Ctrl+F)

**Fluxo de Uso**:
1. Usuário seleciona convênio no dashboard
2. Clica em "Ver Perguntas Frequentes"
3. Sistema carrega FAQs ativas daquele convênio
4. FAQs são exibidas em formato acordeão ou cards
5. Usuário clica na pergunta para ver a resposta

**Gestão (Admin)**:
- Administradores podem criar/editar/desativar FAQs
- Editor rich text para formatação de respostas
- Vinculação obrigatória a um convênio

---

### 2.4. Assistente de IA (Chat)

**Descrição**: Chatbot inteligente que responde perguntas usando IA generativa (GPT-4o-mini) com base na base de conhecimento oficial.

#### 2.4.1. Características do Assistente

**Tecnologia**:
- Modelo: GPT-4o-mini (OpenAI)
- Busca semântica com embeddings (text-embedding-3-small)
- Banco vetorial: PostgreSQL + pgvector
- RAG (Retrieval-Augmented Generation)

**Princípios de Funcionamento**:
1. **Responde APENAS com base no conhecimento cadastrado**
2. **Não inventa informações** - se não sabe, informa claramente
3. **Cita fontes** quando relevante
4. **Mantém histórico** da conversa para contexto
5. **Personalizado por convênio** - cada convênio pode ter prompt customizado

#### 2.4.2. Fluxo de Conversação

**Passo 1: Usuário faz uma pergunta**
- Digita a pergunta no campo de chat
- Clica em "Enviar"

**Passo 2: Sistema processa**
1. Cria ou recupera sessão de chat
2. Salva mensagem do usuário
3. Gera embedding da pergunta (vetorização)
4. Busca chunks similares na base de conhecimento (busca vetorial)
5. Monta contexto com os chunks mais relevantes
6. Recupera histórico das últimas 10 mensagens da conversa

**Passo 3: Chamada à IA**
1. Monta prompt com:
   - System prompt do convênio (instruções)
   - Contexto da base de conhecimento
   - Histórico da conversa
   - Pergunta atual
2. Envia para OpenAI GPT-4o-mini
3. Recebe resposta

**Passo 4: Retorno ao usuário**
1. Salva resposta no banco
2. Registra métricas (latência, custo, tokens)
3. Exibe resposta na interface
4. Mantém session_id para continuidade

#### 2.4.3. Tratamento de Casos Especiais

**Sem Base de Conhecimento**:
- Se o convênio não tem chunks cadastrados: "Este convênio ainda não possui base de conhecimento cadastrada"
- Se há chunks mas sem embeddings: "Base de conhecimento ainda não processada. Aguarde alguns minutos"

**Sem Chunks Relevantes**:
- Se nenhum chunk atende ao threshold de similaridade, a IA responde com o contexto vazio
- Resposta típica: "Não tenho essa informação disponível na base. Consulte o setor responsável"

**Erros de Sistema**:
- Tratamento de erros da API OpenAI
- Mensagens amigáveis ao usuário
- Logs detalhados para debug (quando DEBUG=True)

---

### 2.5. Base de Conhecimento

**Descrição**: Repositório estruturado de informações sobre cada convênio, organizado em chunks (blocos de conhecimento).

#### 2.5.1. Estrutura de 14 Chunks Padrão

Cada convênio deve ter **14 chunks obrigatórios** baseados em templates:

**Categoria: Definições (1-2)**
1. Definição do Convênio
2. Tipos de Atendimento

**Categoria: Exames (3-6)**
3. Exames Cobertos
4. Exames Não Cobertos
5. Exames com Restrições
6. Tabela de Valores/Coparticipação

**Categoria: Autorização (7-9)**
7. Processo de Autorização
8. Documentos Necessários
9. Prazos e Validades

**Categoria: Regras (10-11)**
10. Regras Gerais do Convênio
11. Carências e Limitações

**Categoria: Unidades (12)**
12. Unidades Credenciadas

**Categoria: Planos (13-14)**
13. Planos Disponíveis
14. Diferenças entre Planos

#### 2.5.2. Chunks Customizados

Além dos 14 padrão, administradores podem criar chunks customizados para:
- Informações específicas de processos internos
- Casos especiais
- Atualizações temporárias
- Comunicados importantes

#### 2.5.3. Gestão de Conteúdo

**Criação Automática**:
- Ação no admin: "Criar 14 chunks padrão para convênios selecionados"
- Cria estrutura base com placeholders
- Administrador preenche conteúdo real

**Edição**:
- Inline no admin do convênio (visualização rápida)
- Edição completa na tela de KnowledgeChunk
- Suporte a rich text e formatação
- Tags para auxiliar busca

**Embeddings**:
- Gerados automaticamente após salvar (via signals)
- Comando manual: `python manage.py generate_embeddings`
- Indicador visual no admin (✓ ou ✗)

---

### 2.6. Planos Ativos

**Descrição**: Consulta de planos de convênio ativos em unidades específicas, integrada com APIs externas.

**Funcionalidades**:
1. Seleção de Unidade (via API FEMME)
2. Seleção de Convênio (via API FEMME)
3. Listagem de Planos Ativos (via API AWS)

**Integrações**:
- **API FEMME**: Autenticação e listagem de unidades/convênios
- **API AWS**: Consulta de planos ativos por unidade e convênio
- **Cache**: 10 minutos para listas, 14-55 minutos para tokens

**Fluxo**:
1. Usuário acessa "Planos Ativos"
2. Seleciona unidade (dropdown carregado da API)
3. Seleciona convênio (dropdown carregado da API)
4. Clica em "Buscar Planos"
5. Sistema consulta API AWS e exibe resultados

---

## 3. PERFIS DE USUÁRIO

### 3.1. Colaborador (Usuário Final)

**Permissões**:
- Acesso ao dashboard
- Consulta de FAQs
- Uso do chat com IA
- Consulta de planos ativos

**Restrições**:
- Não pode editar conteúdo
- Não acessa Django Admin

### 3.2. Administrador de Conteúdo

**Permissões**:
- Todas do colaborador
- Acesso ao Django Admin
- Criar/editar convênios
- Criar/editar FAQs
- Criar/editar chunks de conhecimento
- Gerar embeddings

**Restrições**:
- Não pode alterar configurações de sistema
- Não gerencia usuários

### 3.3. Superusuário (TI)

**Permissões**:
- Acesso total ao sistema
- Gerenciamento de usuários
- Configurações de sistema
- Acesso a métricas e logs
- Execução de comandos de management

---

## 4. MÉTRICAS E MONITORAMENTO

### 4.1. Métricas de Chat

Para cada mensagem do assistente, o sistema registra:

**Latência**:
- Tempo de geração do embedding
- Tempo de busca vetorial
- Tempo de construção do contexto
- Tempo de resposta da LLM
- Tempo total da requisição

**Custos**:
- Custo do embedding (USD)
- Custo da chamada LLM (USD)
- Custo total por mensagem

**Tokens**:
- Tokens do prompt
- Tokens da resposta
- Total de tokens

**Retrieval**:
- Número de chunks recuperados
- Número de chunks usados no contexto
- Similaridade média dos chunks
- Top-k e threshold utilizados

### 4.2. Visualização no Admin

**Dashboard de Métricas**:
- Lista de mensagens com métricas
- Filtros por convênio, data, modelo
- Cores indicativas (verde/amarelo/vermelho para latência)
- Custo total em USD formatado

**Métricas Agregadas por Sessão**:
- Total de mensagens
- Custo total da sessão
- Latência média
- Total de tokens
- Total de chunks recuperados

---

## 5. FLUXOS DE TRABALHO

### 5.1. Cadastro de Novo Convênio

**Passo 1: Criar Convênio**
1. Admin acessa Django Admin
2. Cria novo convênio (nome, código, descrição)
3. Configura URLs (portal, planos)
4. Define data de atualização da base
5. Ajusta retrieval_top_k e threshold (opcional)
6. Salva

**Passo 2: Criar Chunks Padrão**
1. Seleciona convênio na lista
2. Ação: "Criar 14 chunks padrão"
3. Sistema cria estrutura base

**Passo 3: Preencher Conteúdo**
1. Edita cada chunk (inline ou tela completa)
2. Preenche título e conteúdo
3. Adiciona tags relevantes
4. Salva

**Passo 4: Gerar Embeddings**
1. Via signal automático (ao salvar) OU
2. Comando manual: `python manage.py generate_embeddings`

**Passo 5: Criar FAQs (Opcional)**
1. Cria FAQs comuns do convênio
2. Define ordem de exibição
3. Ativa FAQs

**Passo 6: Testar**
1. Acessa dashboard
2. Seleciona convênio
3. Testa FAQs e chat

### 5.2. Atualização de Informações

**Cenário**: Convênio mudou regras de autorização

**Passo 1: Localizar Chunk**
1. Admin acessa convênio
2. Localiza chunk #7 (Processo de Autorização)

**Passo 2: Atualizar Conteúdo**
1. Edita conteúdo do chunk
2. Atualiza data de atualização do convênio
3. Salva

**Passo 3: Regenerar Embedding**
1. Automático via signal OU
2. Comando: `python manage.py generate_embeddings --force`

**Passo 4: Validar**
1. Testa pergunta relacionada no chat
2. Verifica se resposta reflete nova informação

---

## 6. SEGURANÇA E PRIVACIDADE

### 6.1. Controle de Acesso

- Autenticação obrigatória para todas as páginas
- CSRF protection habilitado
- Session-based authentication
- Isolamento de sessões de chat por usuário

### 6.2. Proteção de Dados

- Logs de chat armazenados para auditoria
- Não armazenar dados sensíveis de pacientes
- API keys em variáveis de ambiente (.env)
- Senhas hasheadas (Django padrão)

### 6.3. Rate Limiting

- Rate limiting da OpenAI (nível de API key)
- Cache de tokens de integração (evita chamadas excessivas)
- TODO: Rate limiting por usuário (futuro)

---

## 7. CASOS DE USO PRÁTICOS

### 7.1. Atendente Consultando Cobertura

**Situação**: Paciente pergunta se exame de densitometria óssea é coberto pela Unimed.

**Fluxo**:
1. Atendente faz login
2. Seleciona "Atendimento" (área) e "Unimed" (convênio)
3. Clica em "Ver Perguntas Frequentes"
4. Procura por "densitometria" ou "exames cobertos"
5. Se não encontrar na FAQ, usa o chat:
   - "A densitometria óssea é coberta pela Unimed?"
6. IA busca no chunk #3 (Exames Cobertos)
7. Responde com base no conteúdo oficial
8. Atendente repassa informação ao paciente

### 7.2. Comercial Verificando Planos Ativos

**Situação**: Cliente quer saber quais planos Bradesco estão ativos na unidade Moema.

**Fluxo**:
1. Colaborador acessa "Planos Ativos"
2. Seleciona "Moema" (unidade)
3. Seleciona "Bradesco Saúde" (convênio)
4. Clica em "Buscar Planos"
5. Sistema exibe lista de planos ativos
6. Colaborador identifica planos disponíveis

### 7.3. Enfermagem Consultando Processo de Autorização

**Situação**: Dúvida sobre documentos necessários para autorização de exame pela Amil.

**Fluxo**:
1. Enfermeira faz login
2. Seleciona "Enfermagem" e "Amil"
3. Usa chat: "Quais documentos preciso para autorizar um exame pela Amil?"
4. IA busca no chunk #8 (Documentos Necessários)
5. Responde com lista de documentos
6. Enfermeira segue checklist

---

## 8. BENEFÍCIOS DA APLICAÇÃO

### 8.1. Para Colaboradores

- **Acesso rápido** a informações confiáveis
- **Redução de tempo** de busca em manuais
- **Autonomia** para resolver dúvidas simples
- **Histórico** de conversas para referência

### 8.2. Para a Organização

- **Padronização** de informações
- **Redução de erros** por informação desatualizada
- **Auditoria** completa de consultas
- **Métricas** de uso e qualidade
- **Escalabilidade** - fácil adicionar novos convênios

### 8.3. Para Gestão de Conhecimento

- **Centralização** da base de conhecimento
- **Versionamento** implícito (updated_at)
- **Identificação de gaps** (perguntas sem resposta)
- **Melhoria contínua** baseada em dados

---

## 9. LIMITAÇÕES E CONSIDERAÇÕES

### 9.1. Limitações Técnicas

- **Dependência de internet** para API OpenAI
- **Custo por uso** (tokens da OpenAI)
- **Latência** de 2-5 segundos por resposta
- **Limite de contexto** (800 tokens por resposta)

### 9.2. Limitações de Conteúdo

- **Qualidade depende da base** - se a informação não foi cadastrada, a IA não responde
- **Não substitui especialistas** - casos complexos devem ser escalados
- **Não dá parecer médico** - foco em regras administrativas

### 9.3. Boas Práticas de Uso

- **Manter base atualizada** - revisar chunks periodicamente
- **Criar FAQs para perguntas comuns** - mais rápido que chat
- **Validar respostas críticas** - sempre confirmar informações importantes
- **Reportar erros** - se a IA responder incorretamente, informar admin

---

## 10. ROADMAP FUTURO (SUGESTÕES)

### 10.1. Melhorias de UX

- Sugestões de perguntas comuns
- Histórico de conversas anteriores do usuário
- Exportar conversa em PDF
- Feedback 👍/👎 nas respostas

### 10.2. Melhorias Técnicas

- Streaming de respostas (SSE)
- Cache de embeddings frequentes (Redis)
- Fine-tuning do modelo para domínio FEMME
- Compressão de embeddings

### 10.3. Funcionalidades Novas

- Dashboard de analytics para gestores
- Notificações de base desatualizada
- Importação em massa de conteúdo (CSV/Excel)
- Integração com WhatsApp/Telegram
- Modo offline (cache local)

### 10.4. Automações

- Tarefa agendada para regenerar embeddings
- Alerta quando chunks novos precisam de embedding
- Sugestão automática de novos chunks (baseado em perguntas sem resposta)
