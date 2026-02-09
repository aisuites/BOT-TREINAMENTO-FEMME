/**
 * DASHBOARD.JS - JavaScript específico do dashboard
 * 
 * Funcionalidades:
 * - Gerenciamento de seleção de área/convênio
 * - Toggle entre FAQ e Chat
 * - Carregamento dinâmico de FAQs
 * - Envio de mensagens ao chat
 * - Gerenciamento de sessão de chat
 */

// ========================================
// ELEMENTOS DO DOM
// ========================================

const elements = {
  chatCard: null,
  chatToggleBtn: null,
  faqCard: null,
  faqList: null,
  areaSelect: null,
  convenioSelect: null,
  alertBox: null,
  messages: null,
  chatForm: null,
  chatInput: null,
};

// ========================================
// CONSTANTES
// ========================================

const SESSION_KEY = 'femme_chat_session_id';
let currentSessionId = localStorage.getItem(SESSION_KEY);

const greetingTemplate = `
  <div class="msg msg-bot">
    <small>Assistente FEMME</small>
    Olá, seja bem-vinda ao chat FEMME Inova! Estou aqui para auxiliar em suas dúvidas. Em que posso ajudar?
  </div>
`;

// ========================================
// INICIALIZAÇÃO
// ========================================

/**
 * Inicializa elementos do DOM
 */
function initElements() {
  elements.chatCard = document.getElementById('chat-card');
  elements.chatToggleBtn = document.getElementById('btn-chat-toggle');
  elements.faqCard = document.getElementById('faq-card');
  elements.faqList = document.getElementById('faq-list');
  elements.areaSelect = document.getElementById('area');
  elements.convenioSelect = document.getElementById('convenio');
  elements.alertBox = document.getElementById('selection-alert');
  elements.messages = document.getElementById('chat-messages');
  elements.chatForm = document.getElementById('chat-form');
  elements.chatInput = document.getElementById('chat-input');
}

// ========================================
// ALERTAS
// ========================================

/**
 * Mostra mensagem de alerta
 */
function showAlert(message) {
  if (!elements.alertBox) return;
  elements.alertBox.textContent = message;
  elements.alertBox.classList.remove('is-hidden');
}

/**
 * Limpa mensagem de alerta
 */
function clearAlert() {
  if (!elements.alertBox) return;
  elements.alertBox.classList.add('is-hidden');
  elements.alertBox.textContent = '';
}

// ========================================
// VALIDAÇÃO DE SELEÇÃO
// ========================================

/**
 * Obtém seleções atuais (área e convênio)
 */
function getSelections({ silent = false } = {}) {
  const missing = [];
  
  if (!elements.areaSelect || !elements.areaSelect.value) {
    missing.push('Área de atuação');
  }
  
  if (!elements.convenioSelect || !elements.convenioSelect.value) {
    missing.push('Convênio');
  }
  
  if (missing.length) {
    if (!silent) {
      showAlert(`Selecione: ${missing.join(' e ')}.`);
    }
    return null;
  }
  
  clearAlert();
  return {
    area: elements.areaSelect.value,
    convenio: elements.convenioSelect.value,
  };
}

// ========================================
// GERENCIAMENTO DE CARDS
// ========================================

/**
 * Mostra apenas um card, oculta outros
 */
function showOnlyCard(cardToShow, cardToHide) {
  // Primeiro esconde o card que deve ser ocultado
  if (cardToHide && !cardToHide.classList.contains('is-hidden')) {
    cardToHide.classList.add('is-hidden');
  }
  
  // Depois mostra o card que deve aparecer
  if (cardToShow && cardToShow.classList.contains('is-hidden')) {
    cardToShow.classList.remove('is-hidden');
    cardToShow.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }
}

// ========================================
// FAQ
// ========================================

/**
 * Carrega FAQs do convênio selecionado
 */
async function loadFaq(selections) {
  if (!elements.faqList) return;
  
  elements.faqList.innerHTML = '<p class="card-subtitle">Carregando perguntas...</p>';
  
  try {
    const params = new URLSearchParams({
      convenio: selections.convenio,
    });
    
    // Obter URL da view Django (deve estar definida no template)
    const faqDataUrl = window.FEMME_URLS?.faqData || '/faq/data/';
    
    const response = await fetch(`${faqDataUrl}?${params.toString()}`, {
      credentials: 'same-origin',
    });
    
    const data = await response.json();
    
    if (!response.ok) {
      elements.faqList.innerHTML = `<p class="error-box">${data.error || 'Não foi possível carregar as perguntas.'}</p>`;
      return;
    }
    
    if (!data.faqs || !data.faqs.length) {
      elements.faqList.innerHTML = '<p class="card-subtitle">Ainda não há perguntas frequentes cadastradas para este convênio.</p>';
      return;
    }
    
    // Renderizar FAQs
    elements.faqList.innerHTML = '';
    data.faqs.forEach((faq) => {
      const item = document.createElement('div');
      item.className = 'faq-item';
      
      const questionBtn = document.createElement('button');
      questionBtn.className = 'faq-question';
      questionBtn.type = 'button';
      questionBtn.innerHTML = `<span>${faq.question}</span><span>+</span>`;
      
      const answer = document.createElement('div');
      answer.className = 'faq-answer';
      answer.innerHTML = faq.answer;
      
      questionBtn.addEventListener('click', () => {
        const isOpen = answer.classList.toggle('open');
        questionBtn.querySelector('span:last-child').textContent = isOpen ? '−' : '+';
        answer.style.maxHeight = isOpen ? `${answer.scrollHeight}px` : '0';
      });
      
      item.appendChild(questionBtn);
      item.appendChild(answer);
      elements.faqList.appendChild(item);
    });
  } catch (error) {
    elements.faqList.innerHTML = '<p class="error-box">Erro ao carregar perguntas. Tente novamente.</p>';
    console.error('Erro ao carregar FAQs:', error);
  }
}

// ========================================
// CHAT
// ========================================

/**
 * Reseta chat para estado inicial
 */
function resetChat() {
  if (!elements.messages) return;
  elements.messages.innerHTML = greetingTemplate;
}

/**
 * Define session ID do chat
 */
function setSessionId(id) {
  currentSessionId = id;
  if (id) {
    localStorage.setItem(SESSION_KEY, id);
  } else {
    localStorage.removeItem(SESSION_KEY);
  }
}

/**
 * Envia mensagem ao chat
 */
async function sendChatMessage(text, selections) {
  if (!elements.messages || !elements.chatInput) return;
  
  // Mostrar mensagem do usuário
  const userMsg = document.createElement('div');
  userMsg.className = 'msg msg-user';
  userMsg.textContent = text;
  elements.messages.appendChild(userMsg);
  elements.chatInput.value = '';
  elements.messages.scrollTop = elements.messages.scrollHeight;
  
  // Mostrar indicador de digitação
  const typingIndicator = document.createElement('div');
  typingIndicator.className = 'msg msg-bot';
  typingIndicator.innerHTML = '<small>Assistente FEMME</small>Digitando...';
  typingIndicator.id = 'typing-indicator';
  elements.messages.appendChild(typingIndicator);
  elements.messages.scrollTop = elements.messages.scrollHeight;
  
  // Desabilitar input durante processamento
  elements.chatInput.disabled = true;
  
  try {
    const formData = new FormData();
    formData.append('message', text);
    formData.append('convenio_id', selections.convenio);
    if (currentSessionId) {
      formData.append('session_id', currentSessionId);
    }
    if (selections.area) {
      formData.append('area_id', selections.area);
    }
    
    // Obter URL da view Django (deve estar definida no template)
    const chatMessageUrl = window.FEMME_URLS?.chatMessage || '/chat/message/';
    
    const response = await fetch(chatMessageUrl, {
      method: 'POST',
      body: formData,
      credentials: 'same-origin',
      headers: {
        'X-CSRFToken': window.FEMME.getCSRFToken()
      }
    });
    
    const data = await response.json();
    
    // Remover indicador de digitação
    document.getElementById('typing-indicator')?.remove();
    
    if (response.ok && data.success) {
      // Salvar session_id para próximas mensagens
      if (data.session_id) {
        setSessionId(data.session_id);
      }
      
      // Mostrar resposta do assistente
      const botMsg = document.createElement('div');
      botMsg.className = 'msg msg-bot';
      const formatted = data.message.replace(/\n/g, '<br>');
      botMsg.innerHTML = `<small>Assistente FEMME</small>${formatted}`;
      elements.messages.appendChild(botMsg);
    } else {
      // Mostrar erro
      const errorMsg = document.createElement('div');
      errorMsg.className = 'msg msg-bot';
      errorMsg.style.backgroundColor = '#f8d7da';
      errorMsg.style.color = '#721c24';
      errorMsg.innerHTML = `<small>Erro</small>${data.error || 'Não foi possível processar sua mensagem.'}`;
      elements.messages.appendChild(errorMsg);
    }
  } catch (error) {
    document.getElementById('typing-indicator')?.remove();
    const errorMsg = document.createElement('div');
    errorMsg.className = 'msg msg-bot';
    errorMsg.style.backgroundColor = '#f8d7da';
    errorMsg.style.color = '#721c24';
    errorMsg.innerHTML = '<small>Erro</small>Erro de conexão. Tente novamente.';
    elements.messages.appendChild(errorMsg);
    console.error('Erro ao enviar mensagem:', error);
  } finally {
    elements.chatInput.disabled = false;
    elements.chatInput.focus();
    elements.messages.scrollTop = elements.messages.scrollHeight;
  }
}

// ========================================
// EVENT LISTENERS
// ========================================

/**
 * Inicializa event listeners
 */
function initEventListeners() {
  // Botão "Perguntar ao assistente"
  if (elements.chatToggleBtn) {
    elements.chatToggleBtn.addEventListener('click', () => {
      const selections = getSelections();
      if (!selections) return;
      showOnlyCard(elements.chatCard, [elements.faqCard]);
    });
  }
  
  // Botão "Ver perguntas frequentes"
  const btnFaq = document.getElementById('btn-faq');
  if (btnFaq) {
    btnFaq.addEventListener('click', async () => {
      const selections = getSelections();
      if (!selections) return;
      showOnlyCard(elements.faqCard, [elements.chatCard]);
      loadFaq(selections);
    });
  }
  
  // Mudança de convênio
  if (elements.convenioSelect) {
    elements.convenioSelect.addEventListener('change', () => {
      const selections = getSelections({ silent: true });
      
      if (window.FEMME.isVisible(elements.faqCard) && selections) {
        loadFaq(selections);
      }
      
      if (window.FEMME.isVisible(elements.chatCard)) {
        resetChat();
        setSessionId(null);
      }
    });
  }
  
  // Submit do formulário de chat
  if (elements.chatForm) {
    elements.chatForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      
      const text = elements.chatInput.value.trim();
      if (!text) return;
      
      const selections = getSelections();
      if (!selections) {
        // Mensagem de erro já foi exibida por getSelections()
        return;
      }
      
      await sendChatMessage(text, selections);
    });
  }
}

// ========================================
// INICIALIZAÇÃO PRINCIPAL
// ========================================

document.addEventListener('DOMContentLoaded', () => {
  initElements();
  initEventListeners();
  
  // Log de inicialização (apenas em desenvolvimento)
  if (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1') {
    console.log('✅ Dashboard - JavaScript carregado');
  }
});
