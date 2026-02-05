/**
 * JavaScript para gestão de convênios
 * Handles: geração de embeddings, interações do accordion, etc.
 */

document.addEventListener('DOMContentLoaded', function() {
  console.log('Convenios.js carregado');
  
  // Botão "Gerar Todos os Embeddings"
  const btnGerarTodos = document.getElementById('btn-gerar-todos');
  if (btnGerarTodos) {
    btnGerarTodos.addEventListener('click', function() {
      const convenioId = this.dataset.convenioId;
      gerarTodosEmbeddings(convenioId);
    });
  }
  
  // Botões "Gerar Embedding" individuais
  const btnsGerarEmbedding = document.querySelectorAll('.btn-gerar-embedding');
  btnsGerarEmbedding.forEach(btn => {
    btn.addEventListener('click', function() {
      const chunkId = this.dataset.chunkId;
      gerarEmbeddingChunk(chunkId);
    });
  });
});

/**
 * Gera embeddings para todos os chunks do convênio
 */
async function gerarTodosEmbeddings(convenioId) {
  if (!confirm('Gerar embeddings para todos os chunks? Isso pode levar alguns minutos.')) {
    return;
  }
  
  mostrarLoading(true);
  
  try {
    const csrfToken = getCsrfToken();
    const url = `/convenios/${convenioId}/gerar-embeddings/`;
    
    const response = await fetch(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
        'X-CSRFToken': csrfToken
      },
      body: 'force=false'
    });
    
    const data = await response.json();
    
    if (data.success) {
      alert(data.message);
      // Recarregar página para atualizar status
      window.location.reload();
    } else {
      alert('Erro: ' + (data.error || 'Erro desconhecido'));
    }
  } catch (error) {
    console.error('Erro ao gerar embeddings:', error);
    alert('Erro ao gerar embeddings. Tente novamente.');
  } finally {
    mostrarLoading(false);
  }
}

/**
 * Gera embedding para um chunk específico
 */
async function gerarEmbeddingChunk(chunkId) {
  const btn = document.querySelector(`[data-chunk-id="${chunkId}"]`);
  if (!btn) return;
  
  const textoOriginal = btn.innerHTML;
  btn.disabled = true;
  btn.innerHTML = '<span class="spinner-small"></span> Gerando...';
  
  try {
    const csrfToken = getCsrfToken();
    const url = `/chunks/${chunkId}/gerar-embedding/`;
    
    const response = await fetch(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-CSRFToken': csrfToken
      }
    });
    
    const data = await response.json();
    
    if (data.success) {
      alert(data.message);
      // Recarregar página para atualizar status
      window.location.reload();
    } else {
      alert('Erro: ' + (data.error || 'Erro desconhecido'));
      btn.disabled = false;
      btn.innerHTML = textoOriginal;
    }
  } catch (error) {
    console.error('Erro ao gerar embedding:', error);
    alert('Erro ao gerar embedding. Tente novamente.');
    btn.disabled = false;
    btn.innerHTML = textoOriginal;
  }
}

/**
 * Mostra/esconde overlay de loading
 */
function mostrarLoading(mostrar) {
  const overlay = document.getElementById('loading-overlay');
  if (overlay) {
    overlay.style.display = mostrar ? 'flex' : 'none';
  }
}

/**
 * Obtém CSRF token do cookie
 */
function getCsrfToken() {
  const name = 'csrftoken';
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
