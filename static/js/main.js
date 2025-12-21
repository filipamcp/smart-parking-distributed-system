// main.js
// -------------------------
// CONFIGURAÇÃO GERAL
// -------------------------
const GESTOR_API_BASE = "http://192.168.233.151:8080";
const MEU_PARQUE_NOME = "Parque do Campus de Azurem";

let currentPark = null;
let activeParks = [];
let leafletMap = null;

// -------------------------
// FUNÇÃO PRINCIPAL: BUSCAR PARQUES DO GESTOR
// -------------------------
async function fetchParksFromManager() {
    console.log("A buscar lista de parques ativos do Gestor...");
    const listEl = $("parks-list");
    listEl.innerHTML = '<li class="parks-list__item">A carregar parques...</li>';
    try {
        const res = await fetch(`${GESTOR_API_BASE}/parque`);
        if (!res.ok) throw new Error(`Erro HTTP ${res.status} ao contactar Gestor.`);
        const parksList = await res.json();
        const mappedParks = parksList.map(park => ({
            id: `${park.ip}:${park.porta}`,
            name: park.nome,
            apiBase: `http://${park.ip}:${park.porta}`,
            isMine: park.nome === MEU_PARQUE_NOME
        }));
        mappedParks.sort((a, b) => (a.isMine ? -1 : b.isMine ? 1 : 0));
        activeParks = mappedParks;
        renderParksList(activeParks);
        if (activeParks.length > 0) {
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
function $(id) { return document.getElementById(id); }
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
        if (currentPark && park.id === currentPark.id) {
             li.classList.add("parks-list__item--active");
             currentPark = park;
        }
        li.addEventListener("click", () => selecionarParque(park.id));
        verificarEstadoParque(park, statusSpan);
    });
}

// FUNÇÃO DE VALIDAÇÃO
async function validarAssinaturaNoBackend(envelope) {
    try {
        const res = await fetch('/verify_secure_data', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(envelope)
        });
        const status = await res.json();
        return status.status === 'valid';
    } catch (err) {
        console.error("Erro ao validar no backend:", err);
        return false;
    }
}

// --- FUNÇÃO PARA PREENCHER DADOS PROTEGIDOS ---
function preencherDadosInterface(info, parkName) {
    $("park-name").textContent = info.nome || parkName;
    // Adiciona um selo de segurança visual se os dados forem válidos
    $("park-name").innerHTML += ' <i class="fa-solid fa-shield-check" style="color: #0f766e;" title="Dados Verificados"></i>';
    
    $("lotacao").textContent = info.lotação || info.lugares?.total || 0;
    $("livre").textContent = info.livre || info.lugares?.livres || 0;
    $("ocupados").textContent = (info.lotação || info.lugares?.total || 0) - (info.livre || info.lugares?.livres || 0);
    
    const t = info.tarifas || info;
    $("tarifa-base").textContent = t.tarifa_base !== undefined ? t.tarifa_base.toFixed(2) + " €" : "-";
    $("tarifa-hora").textContent = t["tarifa/h"] !== undefined ? t["tarifa/h"].toFixed(2) + " €/h" : "-";
    $("tarifa-max").textContent = t.tarifa_max !== undefined ? t.tarifa_max.toFixed(2) + " €" : "-";
}

// -------------------------
// SELEÇÃO E CARREGAMENTO
// -------------------------
async function selecionarParque(parkId) {
    const park = activeParks.find(p => p.id === parkId);
    if (!park) return;
    currentPark = park;

    const items = document.querySelectorAll(".parks-list__item");
    items.forEach(li => li.classList.toggle("parks-list__item--active", li.dataset.parkId === parkId));

    // --- CONTROLO DE VISIBILIDADE DA VIA VERDE ---
    // Procura o contentor da checkbox (o form-row que contém o ID check-via-verde)
    const viaVerdeContainer = document.querySelector('.form-row:has(#check-via-verde)');
    if (viaVerdeContainer) {
        viaVerdeContainer.style.display = park.isMine ? 'flex' : 'none';
    }

    if (park.isMine) {
        mostrarTodosOsCards();
        await carregarTudoDoMeuParque(park);
    } else {
        await carregarDadosParqueExterno(park);
        // Limpa a descrição ao trocar para um parque externo
        const descEl = $("custo-descricao");
        if (descEl) descEl.textContent = "";
    }
}

function mostrarTodosOsCards() {
    const cards = ['.card:has(#tarifa-noite)', '.card:has(#seguranca-info)', '.card:has(#mapa-localizacao-render)', '.card:has(#mapa-vagas)'];
    cards.forEach(selector => {
        const el = document.querySelector(selector);
        if (el) el.style.display = '';
    });
}

async function carregarTudoDoMeuParque(park) {
    try {
        await carregarInfo(park, false);
        await carregarOcupacao(park, false);
        await carregarTarifas(park, false);
        await carregarDetalhes(park, false);
        await carregarLocalizacao(park, false);
        await carregarMapa(park, false);
        await calcularCusto();
    } catch (err) {
        console.error("ERRO CRÍTICO NO MEU PARQUE:", err);
        limparCamposDeDetalhe(park);
    }
}

async function carregarDadosParqueExterno(park) {
    try {
        // 1. Chamada ao endpoint seguro
        const res = await fetch(`${park.apiBase}/secure/info`);
        if (!res.ok) throw new Error("Falha no fetch seguro");
        
        const envelope = await res.json();
        
        // 2. Validar assinatura e certificado via nosso backend
        const eValido = await validarAssinaturaNoBackend(envelope);
        
        if (eValido) {
            console.log("🔒 Dados validados com sucesso para:", park.name);
            // Preenchemos a UI com os dados dentro de 'mensagem'
            preencherDadosInterface(envelope.mensagem);
        } else {
            console.warn("⚠️ Dados de assinatura INVÁLIDA para:", park.name);
            $("park-name").textContent = park.name + " (NÃO CONFIÁVEL)";
        }

        await carregarOcupacao(park, true);
        ocultarCardsPrivados();
        habilitarSimuladorExterno();
    } catch (err) {
        console.error("Erro ao carregar parque externo:", err);
        limparCamposDeDetalhe(park);
    }
}

function ocultarCardsPrivados() {
    const selectors = ['.card:has(#tarifa-noite)', '.card:has(#seguranca-info)', '.card:has(#mapa-localizacao-render)', '.card:has(#mapa-vagas)'];
    selectors.forEach(s => { const el = document.querySelector(s); if (el) el.style.display = 'none'; });
    if (leafletMap) { leafletMap.remove(); leafletMap = null; }
}

function habilitarSimuladorExterno() {
    const btnCalc = $("btn-calc");
    if (btnCalc) {
        const newBtn = btnCalc.cloneNode(true);
        btnCalc.parentNode.replaceChild(newBtn, btnCalc);
        newBtn.addEventListener("click", () => calcularCusto());
    }
}

function limparCamposDeDetalhe(park) {
    const fields = ["lotacao", "livre", "ocupados", "percent", "tendencia-ocupacao", "tarifa-base", "tarifa-hora", "tarifa-max", "tarifa-noite", "tarifa-fim-semana", "desconto-vv", "metodos-pag", "seguranca-info", "tempo-max-estadia", "veiculos-permitidos", "telefone-apoio", "lat-value", "lon-value", "valor"];
    $("park-name").textContent = park.name + " (Falha)";
    fields.forEach(id => { const el = $(id); if (el) el.textContent = "Offline"; });
    if ($("mapa-vagas")) $("mapa-vagas").innerHTML = `<p style="color: red;">Offline.</p>`;
    if (leafletMap) { leafletMap.remove(); leafletMap = null; }
}

async function refreshAll() {
    await fetchParksFromManager();
    if (currentPark) {
        const listItem = document.querySelector(`.parks-list__item[data-park-id="${currentPark.id}"]`);
        if (listItem) await verificarEstadoParque(currentPark, listItem.querySelector(".parks-list__status"));
        currentPark.isMine ? await carregarTudoDoMeuParque(currentPark) : await carregarDadosParqueExterno(currentPark);
    }
}

async function verificarEstadoParque(park, statusSpan) {
    statusSpan.textContent = "Pendente";
    statusSpan.className = "parks-list__status parks-list__status--loading";
    try {
        const res = await fetch(`${park.apiBase}/info`);
        statusSpan.textContent = res.ok ? "Online" : "Offline";
        statusSpan.className = res.ok ? "parks-list__status parks-list__status--online" : "parks-list__status parks-list__status--offline";
    } catch (err) {
        statusSpan.textContent = "Offline";
        statusSpan.className = "parks-list__status parks-list__status--offline";
    }
}

async function carregarInfo(park = currentPark, useTryCatch = true) {
    if (!park) return;
    const runFetch = async () => {
        const infoRes = await fetch(`${park.apiBase}/info`);
        if (!infoRes.ok) throw new Error(`HTTP ${infoRes.status}`);
        const info = await infoRes.json();
        const predRes = await fetch(`${park.apiBase}/stats/prediction`);
        const pred = predRes.ok ? await predRes.json() : { tendencia: "N/D" };
        $("park-name").textContent = info.nome || park.name;
        $("lotacao").textContent = info["lotação"] ?? 0;
        $("livre").textContent = info.livre ?? 0;
        $("ocupados").textContent = (info["lotação"] ?? 0) - (info.livre ?? 0);
        $("tarifa-base").textContent = info.tarifa_base !== undefined ? info.tarifa_base.toFixed(2) + " €" : "-";
        $("tarifa-hora").textContent = info["tarifa/h"] !== undefined ? info["tarifa/h"].toFixed(2) + " €/h" : "-";
        $("tarifa-max").textContent = info.tarifa_max !== undefined ? info.tarifa_max.toFixed(2) + " €" : "-";
        $("tendencia-ocupacao").textContent = pred.tendencia || "N/D";
    };
    if (useTryCatch) { try { await runFetch(); } catch (err) { limparCamposDeDetalhe(park); } } else { await runFetch(); }
}

async function carregarTarifas(park = currentPark, useTryCatch = false) {
    if (!park) return;
    const runFetch = async () => {
        const res = await fetch(`${park.apiBase}/tariffs`);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        if (data.tarifas_especiais) {
            $("tarifa-noite").textContent = data.tarifas_especiais["noite (21h-06h)"] ? `${data.tarifas_especiais["noite (21h-06h)"].toFixed(2)} €/h` : "-";
            $("tarifa-fim-semana").textContent = data.tarifas_especiais["fim-de-semana"] ? `${data.tarifas_especiais["fim-de-semana"].toFixed(2)} €/h` : "-";
        }
        $("desconto-vv").textContent = data.descontos?.via_verde || "-";
        $("metodos-pag").textContent = data.metodos_pagamento?.join(", ") || "-";
    };
    if (useTryCatch) { try { await runFetch(); } catch (err) { limparCamposDeDetalhe(park); } } else { await runFetch(); }
}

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
    };
    if (useTryCatch) { try { await runFetch(); } catch (err) { limparCamposDeDetalhe(park); } } else { await runFetch(); }
}

async function carregarMapa(park = currentPark, useTryCatch = false) {
    if (!park) return;
    const runFetch = async () => {
        const res = await fetch(`${park.apiBase}/map`);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        const resOcc = await fetch(`${park.apiBase}/stats/occupancy`);
        const dOcc = resOcc.ok ? await resOcc.json() : { percentagem_ocupacao: 0, ocupados: 0, lotação_total: 0 };
        const taxa = dOcc.percentagem_ocupacao ?? 0;
        const cor = getCorBarra(taxa);
        $("mapa-vagas").innerHTML = `<div class="parking-map"><div class="parking-map__wrapper"><div class="parking-map__left"><div class="parking-map__tabs">${Object.keys(data.resumo_pisos).sort((a,b)=>a-b).map((p,i)=>`<button class="parking-map__tab ${i===0?'parking-map__tab--active':''}" data-piso="${p}">Piso ${p}</button>`).join('')}</div><div class="parking-map__content">${Object.keys(data.resumo_pisos).sort((a,b)=>a-b).map((p,i)=>criarGridDePiso(p, data.mapa_completo_vagas, i===0)).join('')}</div></div><div class="parking-map__right"><span class="parking-map__bar-label">Ocupação</span><div class="parking-map__bar-container"><div class="parking-map__bar-fill parking-map__bar-fill--${cor}" style="height:${taxa}%"></div><div class="parking-map__bar-percent">${taxa.toFixed(0)}%</div></div><div class="parking-map__bar-info"><span>${dOcc.ocupados}/${dOcc.lotação_total}</span><span>ocupados</span></div></div></div><div class="parking-map__legend"><div class="parking-map__legend-item"><div class="parking-map__legend-color parking-map__legend-color--livre"></div><span>Livre</span></div><div class="parking-map__legend-item"><div class="parking-map__legend-color parking-map__legend-color--ocupado"></div><span>Ocupado</span></div></div></div>`;
        const tabs = $("mapa-vagas").querySelectorAll('.parking-map__tab');
        const floors = $("mapa-vagas").querySelectorAll('.parking-map__piso');
        tabs.forEach(t => t.addEventListener('click', () => {
            tabs.forEach(x => x.classList.remove('parking-map__tab--active'));
            floors.forEach(f => f.classList.remove('parking-map__piso--active'));
            t.classList.add('parking-map__tab--active');
            $("mapa-vagas").querySelector(`.parking-map__piso[data-piso="${t.dataset.piso}"]`).classList.add('parking-map__piso--active');
        }));
    };
    if (useTryCatch) { try { await runFetch(); } catch (err) { $("mapa-vagas").innerHTML = '<p style="color:red;">Falha no mapa.</p>'; } } else { await runFetch(); }
}

function criarGridDePiso(piso, vagas, active) {
    return `<div class="parking-map__piso ${active?'parking-map__piso--active':''}" data-piso="${piso}"><div class="parking-map__grid">${vagas.filter(v=>v.piso==piso).map(v=>criarCelulaVaga(v)).join('')}</div></div>`;
}

function criarCelulaVaga(v) {
    const c = v.status === 'FREE' ? 'livre' : 'ocupado';
    let icon = v.tipo === 'acessibilidade' ? '<i class="fa-solid fa-wheelchair"></i>' : v.tipo === 'veiculo_eletrico' ? '<i class="fa-solid fa-leaf"></i>' : '';
    return `<div class="parking-map__spot parking-map__spot--${c}" data-id="${v.id}">${icon}<span class="parking-map__spot-id">ID ${v.id}</span></div>`;
}

function getCorBarra(t) { return t < 50 ? 'verde' : t < 80 ? 'amarelo' : 'vermelho'; }

async function carregarOcupacao(park = currentPark, useTryCatch = false) {
    if (!park) return;
    const runFetch = async () => {
        const res = await fetch(`${park.apiBase}/stats/occupancy`);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        $("percent").textContent = (data.percentagem_ocupacao ?? 0).toFixed(1) + "%";
    };
    if (useTryCatch) { try { await runFetch(); } catch (err) { $("percent").textContent = "0%"; } } else { await runFetch(); }
}

async function carregarLocalizacao(park = currentPark, useTryCatch = false) {
    if (!park) return;
    const runFetch = async () => {
        const res = await fetch(`${park.apiBase}/info`);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const info = await res.json();
        const coords = [info.latitude, info.longitude];
        
        $("lat-value").textContent = info.latitude?.toFixed(6) || "N/D";
        $("lon-value").textContent = info.longitude?.toFixed(6) || "N/D";
        
        if (leafletMap) { 
            leafletMap.remove(); 
            leafletMap = null; 
        }

        const container = $('mapa-localizacao-render');
        if (container && info.latitude !== undefined) {
            container.innerHTML = '';
            leafletMap = L.map(container).setView(coords, 17);
            L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', { 
                attribution: '&copy; OpenStreetMap' 
            }).addTo(leafletMap);
            
            L.marker(coords).addTo(leafletMap).bindPopup(`<b>${park.name}</b>`).openPopup();

            // SOLUÇÃO: Forçar o Leaflet a recalcular o tamanho após o render
            setTimeout(() => {
                leafletMap.invalidateSize();
            }, 200);
        }
    };
    if (useTryCatch) { try { await runFetch(); } catch (err) { limparCamposDeDetalhe(park); } } else { await runFetch(); }
}

async function calcularCusto() {
    if (!currentPark) return;
    const tempoMinutos = parseInt($("tempo").value) || 0;
    const isViaVerde = $("check-via-verde").checked;
    const descEl = $("custo-descricao");
    const valorEl = $("valor");

    if (currentPark.isMine) {
        let tarifaHora = 1.00; 
        let regraNome = "Tarifa Normal";
        const agora = new Date();
        const hora = agora.getHours();
        const diaSemana = agora.getDay();

        if (diaSemana === 0 || diaSemana === 6) {
            tarifaHora = 1.20;
            regraNome = "Tarifa Fim de Semana";
        } else if (hora >= 21 || hora < 6) {
            tarifaHora = 0.80;
            regraNome = "Tarifa Noturna";
        }

        let horasEstadia = tempoMinutos / 60.0;
        let custo = (horasEstadia <= 1) ? 2.00 : 2.00 + ((horasEstadia - 1) * tarifaHora);
        custo = Math.min(custo, 24.00);

        if (isViaVerde) {
            custo = custo * 0.90;
            regraNome += " + Desconto Via Verde";
        }

        descEl.textContent = `Aplicado: ${regraNome}`;
        valorEl.textContent = custo.toFixed(2);
    } 
    else {
        // Para parques externos, a descrição é sempre limpa
        descEl.textContent = "";
        try {
            const res = await fetch(`${currentPark.apiBase}/custo?tempo=${tempoMinutos}`);
            if (res.ok) {
                const data = await res.json();
                let valor = data.valor;
                if (isViaVerde) valor = valor * 0.90; 
                valorEl.textContent = valor.toFixed(2);
            } else {
                valorEl.textContent = "Offline";
            }
        } catch (err) {
            valorEl.textContent = "Offline";
        }
    }
}

async function atualizarTituloSeguranca() {
    try {
        const res = await fetch('/auth_status');
        const data = await res.json();
            
        if (data.secure_mode) {
            // Altera o <title> da página
            document.title = "🔒 Monitor de Parques";
            console.log("Sistema operando em modo seguro certificado.");
        } else {
            document.title = "⚠️ Monitor de Parques (Não Certificado)";
        }
    } catch (err) {
        document.title = "Monitor de Parques";
    }
}

document.addEventListener("DOMContentLoaded", () => {
    fetchParksFromManager();
    atualizarTituloSeguranca();
    if ($("btn-calc")) $("btn-calc").addEventListener("click", calcularCusto);
    if ($("btn-refresh-global")) $("btn-refresh-global").addEventListener("click", refreshAll);
    setInterval(refreshAll, 30000);
});