// Calculadora de Preço Ideal - JavaScript
document.addEventListener('DOMContentLoaded', function() {
    // Elementos da primeira aba (Plataformas)
    const form = document.getElementById('calculator-form');
    const platformSelect = document.getElementById('platform');
    const percentFeeInput = document.getElementById('percent_fee');
    const fixedFeeInput = document.getElementById('fixed_fee');
    const resultsCard = document.getElementById('results-card');
    const loadingCard = document.getElementById('loading-card');
    const errorCard = document.getElementById('error-card');

    // Elementos da segunda aba (Fórmula de Venda)
    const vendaForm = document.getElementById('venda-formula-form');
    const vendaResultsCard = document.getElementById('venda-results-card');
    const vendaLoadingCard = document.getElementById('venda-loading-card');
    const vendaErrorCard = document.getElementById('venda-error-card');

    // Elementos das abas
    const tabButtons = document.querySelectorAll('.tab-button');
    const tabContents = document.querySelectorAll('.tab-content');

    // Formatação de moeda brasileira
    function formatCurrency(value) {
        return new Intl.NumberFormat('pt-BR', {
            style: 'currency',
            currency: 'BRL'
        }).format(value);
    }

    // Formatação de porcentagem
    function formatPercentage(value) {
        return `${value.toFixed(2)}%`;
    }

    // Gerenciamento das abas
    function initTabs() {
        tabButtons.forEach(button => {
            button.addEventListener('click', function() {
                const targetTab = this.dataset.tab;
                
                // Remover classe active de todos os botões e conteúdos
                tabButtons.forEach(btn => btn.classList.remove('active'));
                tabContents.forEach(content => content.classList.remove('active'));
                
                // Adicionar classe active ao botão clicado e conteúdo correspondente
                this.classList.add('active');
                document.getElementById(`${targetTab}-tab`).classList.add('active');
            });
        });
    }

    // Inicializar abas
    initTabs();

    // Atualizar campos de taxa quando plataforma é selecionada
    platformSelect.addEventListener('change', function() {
        const selectedOption = this.options[this.selectedIndex];
        if (selectedOption.dataset.percent) {
            percentFeeInput.value = selectedOption.dataset.percent;
            fixedFeeInput.value = selectedOption.dataset.fixed;
        }
    });

    // Limpar campos de taxa quando plataforma é desmarcada
    platformSelect.addEventListener('change', function() {
        if (!this.value) {
            percentFeeInput.value = '';
            fixedFeeInput.value = '';
        }
    });

    // Validação do formulário
    function validateForm(formData) {
        const errors = [];
        
        if (!formData.product_cost || formData.product_cost <= 0) {
            errors.push('Custo do produto é obrigatório e deve ser maior que zero');
        }
        
        if (formData.percent_fee && formData.percent_fee < 0) {
            errors.push('Taxa percentual não pode ser negativa');
        }
        
        if (formData.fixed_fee && formData.fixed_fee < 0) {
            errors.push('Taxa fixa não pode ser negativa');
        }
        
        if (formData.desired_margin && (formData.desired_margin < 0 || formData.desired_margin > 100)) {
            errors.push('Margem deve estar entre 0% e 100%');
        }
        
        if (formData.discount && (formData.discount < 0 || formData.discount > 100)) {
            errors.push('Desconto deve estar entre 0% e 100%');
        }
        
        return errors;
    }

    // Mostrar estado de carregamento
    function showLoading() {
        resultsCard.style.display = 'none';
        errorCard.style.display = 'none';
        loadingCard.style.display = 'block';
    }

    // Mostrar resultados
    function showResults(data) {
        loadingCard.style.display = 'none';
        errorCard.style.display = 'none';
        resultsCard.style.display = 'block';

        // Atualizar valores principais
        document.getElementById('ideal-price').textContent = formatCurrency(data.result.ideal_price);
        document.getElementById('break-even-price').textContent = formatCurrency(data.result.break_even_price);
        document.getElementById('total-costs').textContent = formatCurrency(data.result.total_costs_excluding_fees);
        document.getElementById('total-fees').textContent = formatCurrency(data.result.total_fees_at_ideal);
        document.getElementById('profit').textContent = formatCurrency(data.result.profit_at_ideal);
        document.getElementById('margin-real').textContent = formatPercentage(data.result.margin_over_price_at_ideal * 100);

        // Atualizar resumo detalhado
        document.getElementById('summary-product-cost').textContent = formatCurrency(data.input_summary.product_cost);
        document.getElementById('summary-shipping').textContent = formatCurrency(data.input_summary.shipping_cost);
        document.getElementById('summary-other').textContent = formatCurrency(data.input_summary.other_costs);
        document.getElementById('summary-percent-fee').textContent = formatPercentage(data.input_summary.percent_fee);
        document.getElementById('summary-fixed-fee').textContent = formatCurrency(data.input_summary.fixed_fee);
        document.getElementById('summary-discount').textContent = formatPercentage(data.input_summary.discount);

        // Scroll suave para os resultados
        resultsCard.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }

    // Mostrar erro
    function showError(message) {
        loadingCard.style.display = 'none';
        resultsCard.style.display = 'none';
        errorCard.style.display = 'block';
        document.getElementById('error-message').textContent = message;
    }

    // Enviar dados para o servidor
    async function calculatePrices(formData) {
        try {
            const response = await fetch('/api/calculate', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(formData)
            });

            const data = await response.json();

            if (data.success) {
                showResults(data);
            } else {
                showError(data.error || 'Erro desconhecido ao calcular os preços');
            }
        } catch (error) {
            console.error('Erro na requisição:', error);
            showError('Erro de conexão. Verifique sua internet e tente novamente.');
        }
    }

    // Manipular envio do formulário
    form.addEventListener('submit', async function(e) {
        e.preventDefault();
        
        // Coletar dados do formulário
        const formData = {
            product_cost: parseFloat(document.getElementById('product_cost').value) || 0,
            shipping_cost: parseFloat(document.getElementById('shipping_cost').value) || 0,
            other_costs: parseFloat(document.getElementById('other_costs').value) || 0,
            platform: document.getElementById('platform').value,
            percent_fee: parseFloat(document.getElementById('percent_fee').value) || null,
            fixed_fee: parseFloat(document.getElementById('fixed_fee').value) || null,
            desired_margin: parseFloat(document.getElementById('desired_margin').value) || 10,
            margin_on: document.getElementById('margin_on').value,
            discount: parseFloat(document.getElementById('discount').value) || 0,
            round_to: parseFloat(document.getElementById('round_to').value) || null
        };

        // Validar dados
        const errors = validateForm(formData);
        if (errors.length > 0) {
            showError(errors.join('. '));
            return;
        }

        // Mostrar carregamento e calcular
        showLoading();
        await calculatePrices(formData);
    });

    // Validação em tempo real
    const inputs = form.querySelectorAll('input[type="number"]');
    inputs.forEach(input => {
        input.addEventListener('input', function() {
            // Remover classes de erro se existirem
            this.classList.remove('error');
            
            // Validação básica
            const value = parseFloat(this.value);
            if (this.value && (isNaN(value) || value < 0)) {
                this.classList.add('error');
            }
        });
    });

    // Adicionar estilos para campos com erro
    const style = document.createElement('style');
    style.textContent = `
        input.error {
            border-color: #fc8181 !important;
            background-color: #fed7d7 !important;
        }
        
        input.error:focus {
            box-shadow: 0 0 0 3px rgba(252, 129, 129, 0.1) !important;
        }
    `;
    document.head.appendChild(style);

    // Auto-calcular quando campos importantes mudam
    const autoCalculateInputs = ['product_cost', 'percent_fee', 'desired_margin'];
    autoCalculateInputs.forEach(inputId => {
        const input = document.getElementById(inputId);
        if (input) {
            input.addEventListener('blur', function() {
                // Só auto-calcular se o produto tiver custo
                const productCost = parseFloat(document.getElementById('product_cost').value);
                if (productCost > 0) {
                    form.dispatchEvent(new Event('submit'));
                }
            });
        }
    });

    // Adicionar tooltips informativos
    const tooltips = {
        'product_cost': 'Custo de aquisição ou produção do produto',
        'shipping_cost': 'Custo do frete que você paga para enviar o produto',
        'other_costs': 'Outros custos como embalagem, impostos fixos, etc.',
        'percent_fee': 'Taxa percentual cobrada pela plataforma sobre o preço de venda',
        'fixed_fee': 'Taxa fixa cobrada por cada venda',
        'desired_margin': 'Margem de lucro que você deseja obter',
        'discount': 'Desconto ou promoção que será aplicada sobre o preço',
        'round_to': 'Arredondar o preço para múltiplos deste valor (ex: 0.50 para R$ 29,50)'
    };

    Object.entries(tooltips).forEach(([inputId, tooltip]) => {
        const input = document.getElementById(inputId);
        if (input) {
            input.title = tooltip;
        }
    });

    // Inicializar com exemplo
    if (!document.getElementById('product_cost').value) {
        document.getElementById('product_cost').placeholder = 'Ex: 50.00';
        document.getElementById('shipping_cost').placeholder = 'Ex: 10.00';
        document.getElementById('other_costs').placeholder = 'Ex: 5.00';
    }

    // ===== FUNCIONALIDADES DA SEGUNDA ABA (FÓRMULA DE VENDA) =====

    // Validação do formulário de venda
    function validateVendaForm(formData) {
        const errors = [];
        
        if (!formData.produto_custo || formData.produto_custo <= 0) {
            errors.push('Preço do produto é obrigatório e deve ser maior que zero');
        }
        
        if (formData.icms_percent && formData.icms_percent < 0) {
            errors.push('Percentual de ICMS não pode ser negativo');
        }
        
        if (formData.frete_percent && formData.frete_percent < 0) {
            errors.push('Percentual de frete não pode ser negativo');
        }
        
        if (formData.embalagem_custo && formData.embalagem_custo < 0) {
            errors.push('Custo de embalagem não pode ser negativo');
        }
        
        if (formData.margem_percent && (formData.margem_percent < 0 || formData.margem_percent >= 100)) {
            errors.push('Margem de lucro deve estar entre 0% e 99%');
        }
        
        return errors;
    }

    // Mostrar estado de carregamento da fórmula de venda
    function showVendaLoading() {
        vendaResultsCard.style.display = 'none';
        vendaErrorCard.style.display = 'none';
        vendaLoadingCard.style.display = 'block';
    }

    // Mostrar resultados da fórmula de venda
    function showVendaResults(data) {
        vendaLoadingCard.style.display = 'none';
        vendaErrorCard.style.display = 'none';
        vendaResultsCard.style.display = 'block';

        // Atualizar valores principais
        document.getElementById('venda-valor-venda').textContent = formatCurrency(data.result.valor_venda);
        document.getElementById('venda-custo-total').textContent = formatCurrency(data.result.custo_total_sem_margem);
        document.getElementById('venda-lucro-real').textContent = formatCurrency(data.result.lucro_real);
        document.getElementById('venda-margem-real').textContent = formatPercentage(data.result.margem_real);

        // Atualizar resumo detalhado
        document.getElementById('venda-summary-custo-base').textContent = formatCurrency(data.result.custo_base);
        document.getElementById('venda-summary-impostos').textContent = formatCurrency(data.result.custo_impostos);
        document.getElementById('venda-summary-frete').textContent = formatCurrency(data.result.custo_frete);
        document.getElementById('venda-summary-embalagem').textContent = formatCurrency(data.result.embalagem_custo);
        document.getElementById('venda-summary-fator').textContent = data.result.fator_venda.toFixed(4);

        // Scroll suave para os resultados
        vendaResultsCard.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }

    // Mostrar erro da fórmula de venda
    function showVendaError(message) {
        vendaLoadingCard.style.display = 'none';
        vendaResultsCard.style.display = 'none';
        vendaErrorCard.style.display = 'block';
        document.getElementById('venda-error-message').textContent = message;
    }

    // Enviar dados para o servidor (fórmula de venda)
    async function calculateVendaPrices(formData) {
        try {
            const response = await fetch('/api/calculate-venda', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(formData)
            });

            const data = await response.json();

            if (data.success) {
                showVendaResults(data);
            } else {
                showVendaError(data.error || 'Erro desconhecido ao calcular o preço de venda');
            }
        } catch (error) {
            console.error('Erro na requisição:', error);
            showVendaError('Erro de conexão. Verifique sua internet e tente novamente.');
        }
    }

    // Manipular envio do formulário de venda
    vendaForm.addEventListener('submit', async function(e) {
        e.preventDefault();
        
        // Coletar dados do formulário
        const formData = {
            produto_custo: parseFloat(document.getElementById('produto_custo').value) || 0,
            icms_percent: parseFloat(document.getElementById('icms_percent').value) || 0,
            frete_percent: parseFloat(document.getElementById('frete_percent').value) || 0,
            embalagem_custo: parseFloat(document.getElementById('embalagem_custo').value) || 0,
            margem_percent: parseFloat(document.getElementById('margem_percent').value) || 30
        };

        // Validar dados
        const errors = validateVendaForm(formData);
        if (errors.length > 0) {
            showVendaError(errors.join('. '));
            return;
        }

        // Mostrar carregamento e calcular
        showVendaLoading();
        await calculateVendaPrices(formData);
    });

    // Auto-calcular quando campos importantes mudam (fórmula de venda)
    const vendaAutoCalculateInputs = ['produto_custo', 'icms_percent', 'frete_percent', 'embalagem_custo', 'margem_percent'];
    vendaAutoCalculateInputs.forEach(inputId => {
        const input = document.getElementById(inputId);
        if (input) {
            input.addEventListener('blur', function() {
                // Só auto-calcular se o produto tiver custo
                const produtoCusto = parseFloat(document.getElementById('produto_custo').value);
                if (produtoCusto > 0) {
                    vendaForm.dispatchEvent(new Event('submit'));
                }
            });
        }
    });

    // Adicionar tooltips informativos para a fórmula de venda
    const vendaTooltips = {
        'produto_custo': 'Custo de aquisição ou produção do produto',
        'icms_percent': 'Percentual de ICMS sobre o custo do produto',
        'frete_percent': 'Percentual de frete sobre o custo do produto',
        'embalagem_custo': 'Custo fixo de embalagem por unidade',
        'margem_percent': 'Margem de lucro desejada sobre o preço de venda'
    };

    Object.entries(vendaTooltips).forEach(([inputId, tooltip]) => {
        const input = document.getElementById(inputId);
        if (input) {
            input.title = tooltip;
        }
    });

    // Inicializar placeholders para a fórmula de venda
    if (!document.getElementById('produto_custo').value) {
        document.getElementById('produto_custo').placeholder = 'Ex: 100.00';
        document.getElementById('icms_percent').placeholder = 'Ex: 5.00';
        document.getElementById('frete_percent').placeholder = 'Ex: 3.00';
        document.getElementById('embalagem_custo').placeholder = 'Ex: 0.50';
    }
});
