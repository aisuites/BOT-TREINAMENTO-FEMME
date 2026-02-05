/**
 * PLANOS ATIVOS - JavaScript
 * 
 * Gerencia a interação com as APIs de Planos Ativos:
 * - Carregamento de unidades e convênios
 * - Busca de planos
 * - Filtro em tempo real
 * - Paginação client-side
 */

(function() {
  'use strict';

  // ========================================
  // ELEMENTOS DO DOM
  // ========================================
  
  const elements = {
    selUnidade: document.getElementById('sel-unidade'),
    selConvenio: document.getElementById('sel-convenio'),
    btnBuscar: document.getElementById('btn-buscar'),
    searchPlano: document.getElementById('search-plano'),
    loadingMsg: document.getElementById('loading-msg'),
    errorMsg: document.getElementById('error-msg'),
    resultsContainer: document.getElementById('results-container'),
    planosTbody: document.getElementById('planos-tbody'),
    paginationControls: document.getElementById('pagination-controls'),
    btnPrev: document.getElementById('btn-prev'),
    btnNext: document.getElementById('btn-next'),
    pageInfo: document.getElementById('page-info'),
  };

  // ========================================
  // ESTADO DA APLICAÇÃO
  // ========================================
  
  let state = {
    planos: [],           // Todos os planos carregados
    planosFiltered: [],   // Planos após filtro de busca
    currentPage: 1,
    itemsPerPage: 10,
  };

  // ========================================
  // HELPERS
  // ========================================
  
  function showLoading() {
    elements.loadingMsg.classList.remove('is-hidden');
    elements.errorMsg.classList.add('is-hidden');
    elements.resultsContainer.classList.add('is-hidden');
  }

  function hideLoading() {
    elements.loadingMsg.classList.add('is-hidden');
  }

  function showError(message) {
    elements.errorMsg.textContent = message;
    elements.errorMsg.classList.remove('is-hidden');
    elements.resultsContainer.classList.add('is-hidden');
    hideLoading();
  }

  function hideError() {
    elements.errorMsg.classList.add('is-hidden');
  }

  function normalizeText(text) {
    return text
      .toLowerCase()
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '');
  }

  // ========================================
  // API CALLS
  // ========================================
  
  async function fetchAPI(url) {
    const response = await fetch(url, {
      method: 'GET',
      headers: {
        'X-Requested-With': 'XMLHttpRequest',
      },
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({ error: 'Erro desconhecido' }));
      throw new Error(error.error || `Erro HTTP ${response.status}`);
    }

    return response.json();
  }

  async function loadUnidades() {
    try {
      const data = await fetchAPI(window.PLANOS_URLS.unidades);
      const unidades = data.results || [];

      elements.selUnidade.innerHTML = '<option value="">Selecione uma unidade</option>';
      unidades.forEach(unidade => {
        const option = document.createElement('option');
        option.value = unidade.id;
        option.textContent = unidade.nome;
        elements.selUnidade.appendChild(option);
      });

      elements.selUnidade.disabled = false;
    } catch (error) {
      console.error('Erro ao carregar unidades:', error);
      elements.selUnidade.innerHTML = '<option value="">Erro ao carregar unidades</option>';
    }
  }

  async function loadConvenios() {
    try {
      const data = await fetchAPI(window.PLANOS_URLS.convenios);
      const convenios = data.results || [];

      elements.selConvenio.innerHTML = '<option value="">Selecione um convênio</option>';
      convenios.forEach(convenio => {
        const option = document.createElement('option');
        option.value = convenio.id;
        option.textContent = convenio.nome;
        elements.selConvenio.appendChild(option);
      });

      elements.selConvenio.disabled = false;
    } catch (error) {
      console.error('Erro ao carregar convênios:', error);
      elements.selConvenio.innerHTML = '<option value="">Erro ao carregar convênios</option>';
    }
  }

  async function loadPlanos() {
    const unidadeId = elements.selUnidade.value;
    const convenioId = elements.selConvenio.value;

    if (!unidadeId || !convenioId) {
      return;
    }

    showLoading();
    hideError();

    try {
      const url = `${window.PLANOS_URLS.planos}?unidade_id=${encodeURIComponent(unidadeId)}&convenio_id=${encodeURIComponent(convenioId)}`;
      const data = await fetchAPI(url);
      
      state.planos = data.results || [];
      state.planosFiltered = state.planos;
      state.currentPage = 1;

      if (state.planos.length === 0) {
        showError('Nenhum plano encontrado para esta combinação de unidade e convênio.');
        return;
      }

      // Mostrar filtro de busca
      elements.searchPlano.classList.remove('is-hidden');
      
      renderTable();
      hideLoading();
      elements.resultsContainer.classList.remove('is-hidden');
    } catch (error) {
      console.error('Erro ao carregar planos:', error);
      showError(error.message || 'Erro ao buscar planos. Tente novamente.');
    }
  }

  // ========================================
  // RENDERIZAÇÃO
  // ========================================
  
  function renderTable() {
    const start = (state.currentPage - 1) * state.itemsPerPage;
    const end = start + state.itemsPerPage;
    const planosPage = state.planosFiltered.slice(start, end);

    // Limpar tabela
    elements.planosTbody.innerHTML = '';

    if (planosPage.length === 0) {
      const tr = document.createElement('tr');
      tr.innerHTML = '<td colspan="4" class="no-results">Nenhum plano encontrado com os filtros aplicados.</td>';
      elements.planosTbody.appendChild(tr);
      elements.paginationControls.classList.add('is-hidden');
      return;
    }

    // Preencher tabela
    planosPage.forEach(plano => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td>${escapeHtml(plano.id_plano || '-')}</td>
        <td>${escapeHtml(plano.nome_plano || '-')}</td>
        <td>${escapeHtml(plano.unidade || '-')}</td>
        <td>${escapeHtml(plano.status_plano || '-')}</td>
      `;
      elements.planosTbody.appendChild(tr);
    });

    // Atualizar paginação
    updatePagination();
  }

  function updatePagination() {
    const totalPages = Math.ceil(state.planosFiltered.length / state.itemsPerPage);

    if (totalPages <= 1) {
      elements.paginationControls.classList.add('is-hidden');
      return;
    }

    elements.paginationControls.classList.remove('is-hidden');
    elements.pageInfo.textContent = `Página ${state.currentPage} de ${totalPages}`;
    
    elements.btnPrev.disabled = state.currentPage === 1;
    elements.btnNext.disabled = state.currentPage === totalPages;
  }

  function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
  }

  // ========================================
  // FILTRO DE BUSCA
  // ========================================
  
  function filterPlanos() {
    const searchTerm = normalizeText(elements.searchPlano.value);

    if (!searchTerm) {
      state.planosFiltered = state.planos;
    } else {
      state.planosFiltered = state.planos.filter(plano => {
        const id = normalizeText(plano.id_plano || '');
        const nome = normalizeText(plano.nome_plano || '');
        const unidade = normalizeText(plano.unidade || '');
        const status = normalizeText(plano.status_plano || '');

        return id.includes(searchTerm) ||
               nome.includes(searchTerm) ||
               unidade.includes(searchTerm) ||
               status.includes(searchTerm);
      });
    }

    state.currentPage = 1;
    renderTable();
  }

  // ========================================
  // EVENT LISTENERS
  // ========================================
  
  elements.selUnidade.addEventListener('change', () => {
    if (elements.selUnidade.value) {
      loadConvenios();
    } else {
      elements.selConvenio.innerHTML = '<option value="">Selecione uma unidade…</option>';
      elements.selConvenio.disabled = true;
      elements.btnBuscar.disabled = true;
    }
  });

  elements.selConvenio.addEventListener('change', () => {
    elements.btnBuscar.disabled = !elements.selConvenio.value;
  });

  elements.btnBuscar.addEventListener('click', () => {
    loadPlanos();
  });

  elements.searchPlano.addEventListener('input', () => {
    filterPlanos();
  });

  elements.btnPrev.addEventListener('click', () => {
    if (state.currentPage > 1) {
      state.currentPage--;
      renderTable();
    }
  });

  elements.btnNext.addEventListener('click', () => {
    const totalPages = Math.ceil(state.planosFiltered.length / state.itemsPerPage);
    if (state.currentPage < totalPages) {
      state.currentPage++;
      renderTable();
    }
  });

  // ========================================
  // INICIALIZAÇÃO
  // ========================================
  
  function init() {
    // Carregar unidades ao carregar a página
    loadUnidades();
  }

  // Executar quando DOM estiver pronto
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }

})();
