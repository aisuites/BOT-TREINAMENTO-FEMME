/* ============================================
   MÉTRICAS - GRÁFICOS E INTERATIVIDADE
   ============================================ */

// Estado global
const state = {
  dataInicio: null,
  dataFim: null,
  dados: null,
  charts: {
    linha: null,
    pizza: null,
    area: null,
    convenio: null
  }
};

// Elementos DOM
const elements = {
  dataInicio: document.getElementById('data-inicio'),
  dataFim: document.getElementById('data-fim'),
  btnAplicar: document.getElementById('btn-aplicar-filtro'),
  btnBaixarPDF: document.getElementById('btn-download-pdf'),
  loading: document.getElementById('loading'),
  erro: document.getElementById('erro-container'),
  erroMsg: document.getElementById('erro-mensagem'),
  periodoInfo: document.getElementById('periodo-info')
};

// ========================================
// INICIALIZAÇÃO
// ========================================

function init() {
  // Definir valores padrão (1º dia do mês atual até hoje)
  const hoje = new Date();
  const primeiroDiaMes = new Date(hoje.getFullYear(), hoje.getMonth(), 1);
  
  // Formatar datas para input (YYYY-MM-DD)
  const dataFimStr = hoje.toISOString().split('T')[0];
  const dataInicioStr = primeiroDiaMes.toISOString().split('T')[0];
  
  // Definir valores nos inputs
  elements.dataInicio.value = dataInicioStr;
  elements.dataFim.value = dataFimStr;
  
  // Atualizar state
  state.dataInicio = dataInicioStr;
  state.dataFim = dataFimStr;
  
  // Event listeners
  elements.btnAplicar.addEventListener('click', aplicarFiltro);
  elements.btnBaixarPDF.addEventListener('click', downloadPDF);
  
  // Carregar dados iniciais
  carregarDados();
}

// ========================================
// CARREGAR DADOS
// ========================================

async function carregarDados() {
  try {
    console.log('Carregando dados...', { dataInicio: state.dataInicio, dataFim: state.dataFim });
    mostrarLoading(true);
    esconderErro();
    
    const url = `${API_URL}?data_inicio=${state.dataInicio}&data_fim=${state.dataFim}`;
    console.log('URL da API:', url);
    
    const response = await fetch(url);
    console.log('Response status:', response.status);
    
    if (!response.ok) {
      const errorText = await response.text();
      console.error('Erro na resposta:', errorText);
      throw new Error(`Erro HTTP: ${response.status}`);
    }
    
    const dados = await response.json();
    console.log('Dados recebidos:', dados);
    
    if (!dados || typeof dados !== 'object') {
      throw new Error('Dados inválidos recebidos da API');
    }
    
    state.dados = dados;
    
    // Atualizar interface
    atualizarPeriodo();
    atualizarTotais();
    renderizarGraficos();
    
  } catch (error) {
    console.error('Erro ao carregar dados:', error);
    mostrarErro(`Erro ao buscar dados: ${error.message}`);
  } finally {
    mostrarLoading(false);
  }
}

function aplicarFiltro() {
  state.dataInicio = elements.dataInicio.value;
  state.dataFim = elements.dataFim.value;
  
  // Validar
  if (!state.dataInicio || !state.dataFim) {
    mostrarErro('Por favor, selecione data início e fim');
    return;
  }
  
  if (new Date(state.dataInicio) > new Date(state.dataFim)) {
    mostrarErro('Data início deve ser anterior à data fim');
    return;
  }
  
  carregarDados();
}

// ========================================
// ATUALIZAR INTERFACE
// ========================================

function atualizarPeriodo() {
  if (!state.dados || !state.dados.periodo) {
    console.error('Dados de período não disponíveis');
    return;
  }
  
  const dias = state.dados.periodo.dias;
  const inicio = new Date(state.dados.periodo.inicio).toLocaleDateString('pt-BR');
  const fim = new Date(state.dados.periodo.fim).toLocaleDateString('pt-BR');
  
  elements.periodoInfo.textContent = `Período: ${inicio} a ${fim} (${dias} dias)`;
}

function atualizarTotais() {
  if (!state.dados || !state.dados.totais) {
    console.error('Dados de totais não disponíveis');
    return;
  }
  
  const totais = state.dados.totais;
  
  // Cards principais
  document.getElementById('total-perguntas').textContent = totais.total_perguntas || 0;
  
  const percGPT = totais.total_perguntas > 0 ? (totais.perguntas_gpt / totais.total_perguntas * 100) : 0;
  const percFAQ = totais.total_perguntas > 0 ? (totais.perguntas_faq / totais.total_perguntas * 100) : 0;
  
  document.getElementById('perguntas-gpt').textContent = `${totais.perguntas_gpt || 0} (${percGPT.toFixed(1)}%)`;
  document.getElementById('perguntas-faq').textContent = `${totais.perguntas_faq || 0} (${percFAQ.toFixed(1)}%)`;
  document.getElementById('usuarios-unicos').textContent = totais.usuarios_unicos || 0;
  
  // Cards de custos e tokens
  document.getElementById('custo-embedding').textContent = (totais.custo_embedding || 0).toFixed(6);
  document.getElementById('custo-llm').textContent = (totais.custo_llm || 0).toFixed(6);
  document.getElementById('custo-total').textContent = (totais.custo_total || 0).toFixed(6);
  document.getElementById('tokens-total').textContent = (totais.tokens_total || 0).toLocaleString('pt-BR');
}

// ========================================
// RENDERIZAR GRÁFICOS
// ========================================

function renderizarGraficos() {
  renderizarGraficoLinha();
  renderizarGraficoPizza();
  renderizarGraficoArea();
  renderizarGraficoConvenio();
}

function renderizarGraficoLinha() {
  const ctx = document.getElementById('grafico-linha').getContext('2d');
  
  // Destruir gráfico anterior se existir
  if (state.charts.linha) {
    state.charts.linha.destroy();
  }
  
  const dados = state.dados.perguntas_por_dia;
  
  state.charts.linha = new Chart(ctx, {
    type: 'line',
    data: {
      labels: dados.map(d => new Date(d.data).toLocaleDateString('pt-BR', { day: '2-digit', month: '2-digit' })),
      datasets: [{
        label: 'Total',
        data: dados.map(d => d.total),
        borderColor: '#6B46C1',
        backgroundColor: 'rgba(107, 70, 193, 0.1)',
        tension: 0.4,
        fill: true
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          display: true,
          position: 'top'
        },
        tooltip: {
          callbacks: {
            label: function(context) {
              return `Total: ${context.parsed.y} perguntas`;
            }
          }
        }
      },
      scales: {
        y: {
          beginAtZero: true,
          ticks: {
            precision: 0
          }
        }
      }
    }
  });
}

function renderizarGraficoPizza() {
  const ctx = document.getElementById('grafico-pizza').getContext('2d');
  
  if (state.charts.pizza) {
    state.charts.pizza.destroy();
  }
  
  const totais = state.dados.totais;
  
  state.charts.pizza = new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels: ['GPT', 'FAQ 5+'],
      datasets: [{
        data: [totais.perguntas_gpt, totais.perguntas_faq],
        backgroundColor: ['#6B46C1', '#8B5CF6'],
        borderWidth: 0
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          display: false
        },
        tooltip: {
          callbacks: {
            label: function(context) {
              const total = totais.total_perguntas;
              const valor = context.parsed;
              const percentual = ((valor / total) * 100).toFixed(1);
              return `${context.label}: ${valor} (${percentual}%)`;
            }
          }
        }
      }
    }
  });
}

function renderizarGraficoArea() {
  const ctx = document.getElementById('grafico-area').getContext('2d');
  
  if (state.charts.area) {
    state.charts.area.destroy();
  }
  
  const dados = state.dados.perguntas_por_area;
  
  // Atualizar tabela (sempre, mesmo se vazio)
  atualizarTabela('tabela-area', dados, 'area');
  
  if (dados.length === 0) {
    ctx.font = '16px Arial';
    ctx.fillStyle = '#999';
    ctx.textAlign = 'center';
    ctx.fillText('Nenhum dado disponível', ctx.canvas.width / 2, ctx.canvas.height / 2);
    return;
  }
  
  state.charts.area = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: dados.map(d => d.area),
      datasets: [{
        label: 'Perguntas',
        data: dados.map(d => d.total),
        backgroundColor: '#6B46C1',
        borderRadius: 6
      }]
    },
    options: {
      indexAxis: 'y',
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          display: false
        }
      },
      scales: {
        x: {
          beginAtZero: true,
          ticks: {
            precision: 0
          }
        }
      }
    }
  });
}

function renderizarGraficoConvenio() {
  const ctx = document.getElementById('grafico-convenio').getContext('2d');
  
  if (state.charts.convenio) {
    state.charts.convenio.destroy();
  }
  
  const dados = state.dados.perguntas_por_convenio;
  
  state.charts.convenio = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: dados.map(d => d.convenio),
      datasets: [{
        label: 'Perguntas',
        data: dados.map(d => d.total),
        backgroundColor: '#6B46C1',
        borderRadius: 6
      }]
    },
    options: {
      indexAxis: 'y',
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          display: false
        }
      },
      scales: {
        x: {
          beginAtZero: true,
          ticks: {
            precision: 0
          }
        }
      }
    }
  });
  
  // Atualizar tabela
  atualizarTabela('tabela-convenio', dados, 'convenio');
}

function atualizarTabela(tabelaId, dados, campo) {
  const tbody = document.querySelector(`#${tabelaId} tbody`);
  tbody.innerHTML = '';
  
  dados.forEach((item, index) => {
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td>${index + 1}</td>
      <td>${item[campo]}</td>
      <td>${item.total.toLocaleString('pt-BR')}</td>
    `;
    tbody.appendChild(tr);
  });
}

// ========================================
// DOWNLOAD PDF
// ========================================

async function downloadPDF() {
  try {
    console.log('Iniciando geração de PDF...');
    
    // Verificar se há dados
    if (!state.dados || !state.dados.totais) {
      alert('Carregue os dados antes de gerar o PDF');
      return;
    }
    
    mostrarLoading(true);
    
    // Verificar se jsPDF está disponível
    if (!window.jspdf || !window.jspdf.jsPDF) {
      throw new Error('Biblioteca jsPDF não carregada');
    }
    
    // Usar jsPDF
    const { jsPDF } = window.jspdf;
    const pdf = new jsPDF('p', 'mm', 'a4');
    
    // Configurações
    const pageWidth = pdf.internal.pageSize.getWidth();
    const pageHeight = pdf.internal.pageSize.getHeight();
    const margin = 15;
    let yPos = margin;
    
    // Título
    pdf.setFontSize(18);
    pdf.setTextColor(107, 70, 193);
    pdf.text('Métricas de Uso - Chat FEMME', margin, yPos);
    yPos += 10;
    
    // Período
    pdf.setFontSize(10);
    pdf.setTextColor(100, 100, 100);
    pdf.text(elements.periodoInfo.textContent || 'Período não definido', margin, yPos);
    yPos += 10;
    
    // Totais
    pdf.setFontSize(12);
    pdf.setTextColor(0, 0, 0);
    const totais = state.dados.totais;
    
    const percGPT = totais.total_perguntas > 0 ? (totais.perguntas_gpt / totais.total_perguntas * 100) : 0;
    const percFAQ = totais.total_perguntas > 0 ? (totais.perguntas_faq / totais.total_perguntas * 100) : 0;
    
    pdf.text(`Total de Perguntas: ${totais.total_perguntas.toLocaleString('pt-BR')}`, margin, yPos);
    yPos += 6;
    pdf.text(`Perguntas GPT: ${totais.perguntas_gpt.toLocaleString('pt-BR')} (${percGPT.toFixed(1)}%)`, margin, yPos);
    yPos += 6;
    pdf.text(`Perguntas FAQ: ${totais.perguntas_faq.toLocaleString('pt-BR')} (${percFAQ.toFixed(1)}%)`, margin, yPos);
    yPos += 6;
    pdf.text(`Usuários Únicos: ${totais.usuarios_unicos.toLocaleString('pt-BR')}`, margin, yPos);
    yPos += 15;
    
    // Capturar gráficos como imagens
    const graficos = [
      { id: 'grafico-linha', titulo: '1. Perguntas por Dia' },
      { id: 'grafico-pizza', titulo: '2. Distribuição GPT vs FAQ' },
      { id: 'grafico-area', titulo: '3. Perguntas por Área' },
      { id: 'grafico-convenio', titulo: '4. Perguntas por Convênio' }
    ];
    
    for (const grafico of graficos) {
      const canvas = document.getElementById(grafico.id);
      
      if (yPos > pageHeight - 80) {
        pdf.addPage();
        yPos = margin;
      }
      
      // Título do gráfico
      pdf.setFontSize(14);
      pdf.setTextColor(107, 70, 193);
      pdf.text(grafico.titulo, margin, yPos);
      yPos += 8;
      
      // Adicionar imagem do gráfico
      const imgData = canvas.toDataURL('image/jpeg', 0.7);
      const imgWidth = pageWidth - (margin * 2);
      const imgHeight = (canvas.height * imgWidth) / canvas.width;
      
      pdf.addImage(imgData, 'JPEG', margin, yPos, imgWidth, Math.min(imgHeight, 80));
      yPos += Math.min(imgHeight, 80) + 10;
    }
    
    // Salvar PDF
    const dataAtual = new Date().toISOString().split('T')[0];
    pdf.save(`metricas-femme-${dataAtual}.pdf`);
    
  } catch (error) {
    console.error('Erro ao gerar PDF:', error);
    console.error('Stack:', error.stack);
    alert(`Erro ao gerar PDF: ${error.message}. Por favor, tente novamente.`);
  } finally {
    mostrarLoading(false);
  }
}

// ========================================
// UTILIDADES
// ========================================

function mostrarLoading(mostrar) {
  elements.loading.style.display = mostrar ? 'block' : 'none';
}

function mostrarErro(mensagem) {
  elements.erroMsg.textContent = mensagem;
  elements.erro.style.display = 'block';
}

function esconderErro() {
  elements.erro.style.display = 'none';
}

// ========================================
// EXECUTAR
// ========================================

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', init);
} else {
  init();
}
