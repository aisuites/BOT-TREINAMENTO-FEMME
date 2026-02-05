/**
 * MAIN.JS - JavaScript Global FEMME
 * 
 * Funcionalidades globais compartilhadas entre todas as páginas.
 * 
 * Módulos:
 * 1. Dropdown Menu
 * 2. Utilitários
 * 3. CSRF Token Helper
 */

// ========================================
// 1. DROPDOWN MENU
// ========================================

/**
 * Inicializa dropdown menu do header
 */
function initDropdown() {
  const dropdownToggle = document.getElementById('menuFemmeInova');
  const dropdownMenu = document.querySelector('.dropdown-menu');
  
  if (!dropdownToggle || !dropdownMenu) return;
  
  // Toggle dropdown ao clicar no botão
  dropdownToggle.addEventListener('click', (event) => {
    event.stopPropagation();
    const isOpen = dropdownMenu.classList.toggle('open');
    dropdownToggle.setAttribute('aria-expanded', isOpen);
  });
  
  // Fechar dropdown ao clicar fora
  document.addEventListener('click', (event) => {
    const isClickInside = dropdownToggle.contains(event.target) || 
                         dropdownMenu.contains(event.target);
    
    if (!isClickInside && dropdownMenu.classList.contains('open')) {
      dropdownMenu.classList.remove('open');
      dropdownToggle.setAttribute('aria-expanded', 'false');
    }
  });
  
  // Fechar dropdown ao pressionar ESC
  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && dropdownMenu.classList.contains('open')) {
      dropdownMenu.classList.remove('open');
      dropdownToggle.setAttribute('aria-expanded', 'false');
      dropdownToggle.focus();
    }
  });
}

// ========================================
// 2. UTILITÁRIOS
// ========================================

/**
 * Mostra/oculta elementos com animação
 */
function toggleElement(element, show = null) {
  if (!element) return;
  
  const shouldShow = show !== null ? show : element.classList.contains('is-hidden');
  
  if (shouldShow) {
    element.classList.remove('is-hidden');
    // Scroll suave até o elemento
    setTimeout(() => {
      element.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }, 100);
  } else {
    element.classList.add('is-hidden');
  }
}

/**
 * Verifica se elemento está visível
 */
function isVisible(element) {
  return element && !element.classList.contains('is-hidden');
}

/**
 * Mostra apenas um card, oculta outros
 */
function showOnlyCard(cardToShow, cardsToHide = []) {
  if (cardToShow) {
    toggleElement(cardToShow, true);
  }
  
  cardsToHide.forEach(card => {
    if (card) {
      toggleElement(card, false);
    }
  });
}

/**
 * Debounce function para otimizar eventos
 */
function debounce(func, wait = 300) {
  let timeout;
  return function executedFunction(...args) {
    const later = () => {
      clearTimeout(timeout);
      func(...args);
    };
    clearTimeout(timeout);
    timeout = setTimeout(later, wait);
  };
}

/**
 * Formata data para padrão brasileiro
 */
function formatDate(dateString) {
  const date = new Date(dateString);
  return date.toLocaleDateString('pt-BR', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric'
  });
}

/**
 * Formata data e hora para padrão brasileiro
 */
function formatDateTime(dateString) {
  const date = new Date(dateString);
  return date.toLocaleString('pt-BR', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit'
  });
}

// ========================================
// 3. CSRF TOKEN HELPER
// ========================================

/**
 * Obtém CSRF token do cookie
 */
function getCookie(name) {
  let cookieValue = null;
  if (document.cookie && document.cookie !== '') {
    const cookies = document.cookie.split(';');
    for (let i = 0; i < cookies.length; i++) {
      const cookie = cookies[i].trim();
      if (cookie.substring(0, name.length + 1) === (name + '=')) {
        cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
        break;
      }
    }
  }
  return cookieValue;
}

/**
 * Obtém CSRF token para requisições AJAX
 */
function getCSRFToken() {
  return getCookie('csrftoken');
}

/**
 * Configura headers para fetch com CSRF
 */
function getFetchHeaders(includeJSON = false) {
  const headers = {
    'X-CSRFToken': getCSRFToken(),
  };
  
  if (includeJSON) {
    headers['Content-Type'] = 'application/json';
  }
  
  return headers;
}

// ========================================
// 4. NOTIFICAÇÕES (FUTURO)
// ========================================

/**
 * Sistema de notificações (placeholder para implementação futura)
 */
const Notifications = {
  /**
   * Inicializa sistema de notificações
   */
  init() {
    // TODO: Implementar quando necessário
    // - Buscar notificações não lidas
    // - Atualizar badge contador
    // - Configurar polling ou WebSocket
    console.log('Sistema de notificações: pronto para implementação futura');
  },
  
  /**
   * Atualiza contador de notificações
   */
  updateBadge(count) {
    const badge = document.getElementById('notificacoes-badge');
    if (badge) {
      badge.textContent = count;
      badge.style.display = count > 0 ? 'block' : 'none';
    }
  },
  
  /**
   * Marca notificação como lida
   */
  markAsRead(notificationId) {
    // TODO: Implementar chamada à API
    console.log('Marcar notificação como lida:', notificationId);
  }
};

// ========================================
// 5. INICIALIZAÇÃO
// ========================================

/**
 * Inicializa funcionalidades globais quando DOM estiver pronto
 */
document.addEventListener('DOMContentLoaded', () => {
  // Inicializar dropdown menu
  initDropdown();
  
  // Inicializar notificações (futuro)
  // Notifications.init();
  
  // Log de inicialização (apenas em desenvolvimento)
  if (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1') {
    console.log('✅ FEMME Integra - JavaScript global carregado');
  }
});

// ========================================
// 6. EXPORTAR FUNÇÕES GLOBAIS
// ========================================

// Tornar funções disponíveis globalmente
window.FEMME = {
  toggleElement,
  isVisible,
  showOnlyCard,
  debounce,
  formatDate,
  formatDateTime,
  getCSRFToken,
  getFetchHeaders,
  Notifications
};
