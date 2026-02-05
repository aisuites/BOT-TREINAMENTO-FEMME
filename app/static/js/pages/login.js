/**
 * LOGIN.JS - JavaScript específico da página de login
 * 
 * Funcionalidades:
 * - Toggle de visualização de senha
 * - Validação de formulário
 */

// ========================================
// TOGGLE PASSWORD VISIBILITY
// ========================================

/**
 * Inicializa toggle de senha
 */
function initPasswordToggle() {
  const toggleButton = document.querySelector('.toggle-password');
  const passwordInput = document.getElementById('password');
  
  if (!toggleButton || !passwordInput) return;
  
  toggleButton.addEventListener('click', () => {
    const type = passwordInput.getAttribute('type') === 'password' ? 'text' : 'password';
    passwordInput.setAttribute('type', type);
    
    // Feedback visual (opcional - pode adicionar ícone diferente)
    const eye = toggleButton.querySelector('.eye');
    if (eye) {
      eye.style.opacity = type === 'text' ? '0.6' : '1';
    }
  });
}

// ========================================
// FORM VALIDATION
// ========================================

/**
 * Valida formulário de login antes de enviar
 */
function initFormValidation() {
  const form = document.querySelector('form[method="post"]');
  
  if (!form) return;
  
  form.addEventListener('submit', (event) => {
    const username = document.getElementById('username');
    const password = document.getElementById('password');
    
    let isValid = true;
    let errorMessage = '';
    
    // Validar username
    if (!username || !username.value.trim()) {
      isValid = false;
      errorMessage = 'Por favor, informe seu usuário.';
    }
    
    // Validar password
    if (isValid && (!password || !password.value.trim())) {
      isValid = false;
      errorMessage = 'Por favor, informe sua senha.';
    }
    
    // Se inválido, prevenir submit e mostrar erro
    if (!isValid) {
      event.preventDefault();
      
      // Criar ou atualizar mensagem de erro
      let errorBox = document.querySelector('.error-box');
      if (!errorBox) {
        errorBox = document.createElement('div');
        errorBox.className = 'error-box';
        form.insertBefore(errorBox, form.firstChild);
      }
      errorBox.textContent = errorMessage;
      
      // Focar no campo com erro
      if (!username.value.trim()) {
        username.focus();
      } else if (!password.value.trim()) {
        password.focus();
      }
    }
  });
}

// ========================================
// AUTO-FOCUS
// ========================================

/**
 * Auto-focus no primeiro campo vazio
 */
function initAutoFocus() {
  const username = document.getElementById('username');
  const password = document.getElementById('password');
  
  if (username && !username.value) {
    username.focus();
  } else if (password && !password.value) {
    password.focus();
  }
}

// ========================================
// INICIALIZAÇÃO
// ========================================

document.addEventListener('DOMContentLoaded', () => {
  initPasswordToggle();
  initFormValidation();
  initAutoFocus();
  
  // Log de inicialização (apenas em desenvolvimento)
  if (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1') {
    console.log('✅ Login page - JavaScript carregado');
  }
});
