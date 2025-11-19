// main.js

// -------------------------
// CONFIGURAÇÃO GERAL
// -------------------------

// Endereço do Gestor de Parques
const GESTOR_API_BASE = "http://192.168.233.151:8080"; 
const MEU_PARQUE_NOME = "Parque do Campus de Azurem"; // Novo: Para identificação

let currentPark = null; 
let activeParks = [];  

// -------------------------
// FUNÇÃO PRINCIPAL: BUSCAR PARQUES DO GESTOR
// -------------------------

async function fetchParksFromManager() {
    console.log("A buscar lista de parques ativos do Gestor...");
    
    const listEl = $("parks-list");
    listEl.innerHTML = '<li class="parks-list__item">A carregar parques...</li>';

    try {
        const res = await fetch(`${GESTOR_API_BASE}/parque`); 
        if (!res.ok) {
            throw new Error(`Erro HTTP ${res.status} ao contactar Gestor.`); 
        }
        
        const parksList = await res.json();
        
        // 2. Mapear os dados para o formato que já usa (id, name, apiBase)
        const mappedParks = parksList.map(park => ({
            id: `${park.ip}:${park.porta}`, 
            name: park.nome,
            apiBase: `http://${park.ip}:${park.porta}`, 
            isMine: park.nome === MEU_PARQUE_NOME // NOVO: Marca o meu parque
        }));
        
        // 3. NOVO: Ordenar a lista para o meu parque ficar em primeiro
        mappedParks.sort((a, b) => {
            if (a.isMine) return -1; // Move o meu parque para o topo
            if (b.isMine) return 1;
            return 0;
        });

        activeParks = mappedParks;

        // 4. Renderizar e selecionar o parque
        renderParksList(activeParks);
        
        if (activeParks.length > 0) {
            // Se o meu parque estiver ativo, ele será sempre o primeiro elemento
            selecionarParque(activeParks[0].id); 
        } else {
            listEl.innerHTML = '<li class="parks-list__item">Nenhum parque ativo.</li>';
        }

    } catch (err) {
        console.error("Erro ao carregar lista de parques:", err);
        listEl.innerHTML = `<li class="parks-list__item parks-list__item--error">Erro: Não foi possível obter a lista do Gestor.</li>`;
        activeParks = [];
    }
}

// -------------------------
// HELPERS DE DOM
// -------------------------

function $(id) {
    return document.getElementById(id);
}

function createEl(tag, className, text) {
    const el = document.createElement(tag);
    if (className) el.className = className;
    if (text !== undefined) el.textContent = text;
    return el;
}

// -------------------------
// LISTA DE PARQUES
// -------------------------


function renderParksList(parksList) {
    const list = $("parks-list");
    list.innerHTML = "";

    if (parksList.length === 0) {
        list.innerHTML = '<li class="parks-list__item">Nenhum parque ativo.</li>';
        return;
    }

    parksList.forEach((park) => { 
        const li = createEl("li", "parks-list__item");
        li.dataset.parkId = park.id;

        const nameSpan = createEl("span", "parks-list__name", park.name);
        const statusSpan = createEl("span", "parks-list__status parks-list__status--loading", "Pendente");

        li.appendChild(nameSpan);
        li.appendChild(statusSpan);
        list.appendChild(li);

        // Se for o parque atualmente selecionado, ativá-lo
        if (currentPark && park.id === currentPark.id) {
             li.classList.add("parks-list__item--active");
             currentPark = park; 
        }

        li.addEventListener("click", () => {
            // NOVO: Lógica de bloqueio
            if (!park.isMine) {
                alert("Acesso Negado");
                return; // Bloqueia a seleção de parques externos
            }
            selecionarParque(park.id); 
        });

        // Verificar o estado online/offline/lotado de cada parque
        verificarEstadoParque(park, statusSpan);
    });
}


// -------------------------
// SELEÇÃO E CARREGAMENTO DE DETALHES (CHAMADA PRINCIPAL)
// -------------------------

async function selecionarParque(parkId) { 
    const park = activeParks.find(p => p.id === parkId); 
    if (!park) return;
    currentPark = park;

    // 1. Mudar o estilo visual do item ativo
    const items = document.querySelectorAll(".parks-list__item");
    items.forEach(li => {
        if (li.dataset.parkId === parkId) {
            li.classList.add("parks-list__item--active");
        } else {
            li.classList.remove("parks-list__item--active");
        }
    });

    // 2. Carregar todos os dados no painel da direita (sequência de fetchs)
    
    // NOVO: Usamos uma função unificada para carregar tudo e tratar erros
    if (park.isMine) {
        await carregarTudoDoMeuParque(park);
    } else {
        // Se, por acaso, um parque externo for selecionado (devido a bug na lógica de clique)
        // apenas carregamos o status básico para evitar erros.
        await carregarInfo(park);
    }
}

// NOVO: Função Central de Carregamento para o Meu Parque, com tratamento de erros UNIFICADO
async function carregarTudoDoMeuParque(park) {
    try {
        // 1. Carrega todos os dados sem try/catch individuais
        await carregarInfo(park, false); 
        await carregarOcupacao(park, false); 
        await carregarTarifas(park, false); 
        await carregarDetalhes(park, false); 
        await calcularCusto(); // Calcula custo (já tem tratamento 400 próprio)
        
    } catch (err) {
        console.error("ERRO CRÍTICO NO MEU PARQUE:", err);
        // NOVO: Um único pop-up em caso de falha na comunicação com o meu parque
        alert(`Erro de Comunicação: Não foi possível obter detalhes do Parque do Campus de Azurem.`);
        
        // Limpar todos os campos visuais para indicar a falha
        limparCamposDeDetalhe(park);
    }
}

// NOVO: Função auxiliar para limpar a UI após erro
function limparCamposDeDetalhe(park) {
    const defaultText = "Offline";
    $("park-name").textContent = park.name + " (Falha Crítica)";
    
    // Limpar campos principais
    $("lotacao").textContent = defaultText;
    $("livre").textContent = defaultText;
    $("ocupados").textContent = defaultText;
    $("percent").textContent = defaultText;
    $("tendencia-ocupacao").textContent = defaultText;
    
    // Limpar tarifas
    $("tarifa-base").textContent = defaultText;
    $("tarifa-hora").textContent = defaultText;
    $("tarifa-max").textContent = defaultText;
    $("tarifa-noite").textContent = defaultText;
    $("tarifa-fim-semana").textContent = defaultText;
    
    // Limpar detalhes
    $("seguranca-info").textContent = defaultText;
    $("tempo-max-estadia").textContent = defaultText;
    $("veiculos-permitidos").textContent = defaultText;
    $("telefone-apoio").textContent = defaultText;
    
    // Limpar custo
    $("valor").textContent = defaultText;
}


// -------------------------
// REFRESH UNIFICADO
// -------------------------

async function refreshAll() {
    console.log("A executar refresh total...");
    
    await fetchParksFromManager(); 
    
    if (currentPark) {
        console.log(`A atualizar detalhes do parque: ${currentPark.name}`);
        
        const listItem = document.querySelector(`.parks-list__item[data-park-id="${currentPark.id}"]`);
        if (listItem) {
            const statusSpan = listItem.querySelector(".parks-list__status");
            await verificarEstadoParque(currentPark, statusSpan);
        }
        
        // Chama a função centralizada para o meu parque
        if (currentPark.isMine) {
            await carregarTudoDoMeuParque(currentPark);
        } else {
             await carregarInfo(currentPark);
        }
    }
    
    console.log("Refresh concluído.");
}


// -------------------------
// ESTADO ONLINE / OFFLINE / LOTADO / MANUTENÇÃO (SIMPLIFICADO)
// -------------------------

async function verificarEstadoParque(park, statusSpan) {
    try {
        const res = await fetch(`${park.apiBase}/health`);
        
        if (!res.ok) { 
            statusSpan.textContent = "Offline";
            statusSpan.className = "parks-list__status parks-list__status--offline";
            return;
        }

        statusSpan.textContent = "Online";
        statusSpan.className = "parks-list__status parks-list__status--online";

    } catch (err) {
        statusSpan.textContent = "Offline";
        statusSpan.className = "parks-list__status parks-list__status--offline";
        console.error(`Erro ao verificar health de ${park.name}:`, err);
    }
}

// -------------------------
// CARREGAR INFO DO PARQUE ATUAL (MODIFICADO - SEM TRATAMENTO DE ERRO LOCAL)
// -------------------------

// MODIFICADO: Já não tem o seu próprio try/catch/alert
async function carregarInfo(park = currentPark, useTryCatch = true) { 
    if (!park) return;

    const runFetch = async () => {
        // 1. Fetch /info (Estado Principal)
        let infoRes = await fetch(`${park.apiBase}/info`);
        if (!infoRes.ok) throw new Error(`HTTP ${infoRes.status}`);
        const info = await infoRes.json();

        // 2. Fetch /stats/prediction (Tendência)
        let predictionRes = await fetch(`${park.apiBase}/stats/prediction`);
        let prediction = {};
        if (predictionRes.ok) {
            prediction = await predictionRes.json();
        } else {
            prediction.tendencia = "Não disponível";
        }
        
        // 3. Atualizar campos de /info
        $("park-name").textContent = info.nome || park.name;
        $("lotacao").textContent = info["lotação"] ?? 0;
        $("livre").textContent = info.livre ?? 0;
        $("ocupados").textContent = (info["lotação"] ?? 0) - (info.livre ?? 0);

        $("tarifa-base").textContent =
            info.tarifa_base !== undefined ? info.tarifa_base.toFixed(2) + " €" : "-";
        $("tarifa-hora").textContent =
            info["tarifa/h"] !== undefined ? info["tarifa/h"].toFixed(2) + " €/h" : "-";
        $("tarifa-max").textContent =
            info.tarifa_max !== undefined ? info.tarifa_max.toFixed(2) + " €" : "-";

        // 4. Atualizar novo campo de Tendência de Ocupação
        $("tendencia-ocupacao").textContent = prediction.tendencia || "N/D";
    }

    if (useTryCatch) {
        try {
            await runFetch();
        } catch (err) {
            // Este try/catch só é usado se o parque NÃO for o meu (parques externos)
            console.error("Erro ao carregar /info de parque externo:", err);
            limparCamposDeDetalhe(park);
        }
    } else {
        // Se for o meu parque, o erro é delegado ao carregarTudoDoMeuParque
        await runFetch();
    }
}


// -------------------------
// CARREGAR DADOS DE ENRIQUECIMENTO (SEM TRATAMENTO DE ERRO LOCAL)
// -------------------------

// MODIFICADO: Já não tem o seu próprio try/catch/alert
async function carregarTarifas(park = currentPark, useTryCatch = false) {
    if (!park) return;
    
    const runFetch = async () => {
        const res = await fetch(`${park.apiBase}/tariffs`);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();

        if (data.tarifas_especiais) {
            $("tarifa-noite").textContent = data.tarifas_especiais["noite (21h-06h)"] !== undefined
                ? `${data.tarifas_especiais["noite (21h-06h)"].toFixed(2)} €/h`
                : "-";
            $("tarifa-fim-semana").textContent = data.tarifas_especiais["fim-de-semana"] !== undefined
                ? `${data.tarifas_especiais["fim-de-semana"].toFixed(2)} €/h`
                : "-";
        }
        $("desconto-vv").textContent = data.descontos?.via_verde || "-";
        $("metodos-pag").textContent = data.metodos_pagamento?.join(", ") || "-";
    }

    if (useTryCatch) {
        try { await runFetch(); } catch (err) { console.error("Erro externo /tariffs:", err); limparCamposDeDetalhe(park); }
    } else {
        await runFetch(); // Erro será apanhado no carregarTudoDoMeuParque
    }
}

// MODIFICADO: Já não tem o seu próprio try/catch/alert
async function carregarDetalhes(park = currentPark, useTryCatch = false) {
    if (!park) return;
    
    const runFetch = async () => {
        const res = await fetch(`${park.apiBase}/details`);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();

        $("seguranca-info").textContent = data.seguranca || "-";
        $("tempo-max-estadia").textContent = data.regras?.tempo_max_estadia || "-";
        $("veiculos-permitidos").textContent = data.regras?.veiculos_permitidos?.join(", ") || "-";
        $("telefone-apoio").textContent = data.apoio_cliente?.telefone || "-";
    }

    if (useTryCatch) {
        try { await runFetch(); } catch (err) { console.error("Erro externo /details:", err); limparCamposDeDetalhe(park); }
    } else {
        await runFetch(); // Erro será apanhado no carregarTudoDoMeuParque
    }
}

// MODIFICADO: Já não tem o seu próprio try/catch/alert
async function carregarOcupacao(park = currentPark, useTryCatch = false) {
    if (!park) return;

    const runFetch = async () => {
        const res = await fetch(`${park.apiBase}/stats/occupancy`);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();

        $("percent").textContent = (data.percentagem_ocupacao ?? 0).toFixed(1) + "%";
    }

    if (useTryCatch) {
        try { await runFetch(); } catch (err) { console.error("Erro externo /occupancy:", err); $("percent").textContent = "0%"; }
    } else {
        await runFetch(); // Erro será apanhado no carregarTudoDoMeuParque
    }
}


// -------------------------
// SIMULADOR DE CUSTO (AJUSTADO)
// -------------------------

// Mantém o tratamento de erro 400 (Bad Request) local, pois é erro de validação do utilizador
async function calcularCusto() {
    if (!currentPark || !currentPark.isMine) return; // Só corre para o meu parque
    const tempo = $("tempo").value || 0;

    try {
        const res = await fetch(`${currentPark.apiBase}/cost?tempo=${tempo}`);
        
        if (!res.ok) {
            if (res.status === 400) {
                // Erro de Validação (400) - Mostra o pop-up, mas não falha o carregarTudo
                const errorData = await res.json();
                alert(`⚠️ Erro de Simulação (400): ${errorData.erro || 'Valor Inválido.'}`);
                $("valor").textContent = "-";
                return;
            }
            throw new Error(`HTTP ${res.status}`); // Erro de rede/servidor - vai ser apanhado no carregarTudo
        }

        const data = await res.json();

        if (data.valor !== undefined) {
            $("valor").textContent = data.valor.toFixed(2);
        } else {
            $("valor").textContent = "-";
        }
    } catch (err) {
        // Se o erro foi de rede, re-lançamos para ser apanhado no carregarTudo
        if (err.message.includes("Failed to fetch") || err.message.startsWith("HTTP")) {
             throw err;
        }
        // Se for outro erro, apenas limpamos
        console.error("Erro inesperado no cálculo de custo:", err);
        $("valor").textContent = "-";
    }
}

// -------------------------
// INICIALIZAÇÃO
// -------------------------

document.addEventListener("DOMContentLoaded", () => {
    
    fetchParksFromManager(); 

    const btnCalc = $("btn-calc");
    if (btnCalc) {
        btnCalc.addEventListener("click", calcularCusto);
    }
    
    const btnRefresh = $("btn-refresh");
    if (btnRefresh) {
        btnRefresh.addEventListener("click", refreshAll);
    }

    // Configurar o refresh automático (a cada 30 segundos)
    setInterval(refreshAll, 30000); 
});