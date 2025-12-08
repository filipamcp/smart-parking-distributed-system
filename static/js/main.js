// main.js



// -------------------------

// CONFIGURAÇÃO GERAL

// -------------------------



// Endereço do Gestor de Parques

const GESTOR_API_BASE = "http://192.168.233.151:8080";

const MEU_PARQUE_NOME = "Parque do Campus de Azurem"; // Para identificação



let currentPark = null;

let activeParks = [];

let leafletMap = null; // Variável global para a instância do mapa Leaflet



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

            isMine: park.nome === MEU_PARQUE_NOME // Marca o meu parque

        }));

       

        // 3. Ordenar a lista para o meu parque ficar em primeiro

        mappedParks.sort((a, b) => {

            if (a.isMine) return -1;

            if (b.isMine) return 1;

            return 0;

        });



        activeParks = mappedParks;

        renderParksList(activeParks);



        if (activeParks.length > 0) {

            // Se o meu parque estiver ativo, ele será sempre o primeiro elemento

            selecionarParque(activeParks[0].id);

        } else {

            listEl.innerHTML = '<li class="parks-list__item">Nenhum parque ativo.</li>';

        }



    } catch (err) {

        console.error("Erro ao carregar lista de parques:", err);

        // Sem Emojis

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

            // Lógica de bloqueio (Sem Emojis)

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



    if (park.isMine) {

        mostrarTodosOsCards(); // Mostra todos os cards

        await carregarTudoDoMeuParque(park);

    } else {

        await carregarDadosParqueExterno(park);

    }

}



function mostrarTodosOsCards() {

    // Garante que todos os cards estão visíveis

    const cardTarifas = document.querySelector('.card:has(#tarifa-noite)');

    const cardRegras = document.querySelector('.card:has(#seguranca-info)');

    const cardLocalizacao = document.querySelector('.card:has(#mapa-localizacao-render)');

    const cardMapaVagas = document.querySelector('.card:has(#mapa-vagas)');



    if (cardTarifas) cardTarifas.style.display = '';

    if (cardRegras) cardRegras.style.display = '';

    if (cardLocalizacao) cardLocalizacao.style.display = '';

    if (cardMapaVagas) cardMapaVagas.style.display = '';

}



// Função Central de Carregamento para o Meu Parque, com tratamento de erros UNIFICADO

async function carregarTudoDoMeuParque(park) {

    try {

        // 1. Carrega todos os dados sem try/catch individuais

        await carregarInfo(park, false);

        await carregarOcupacao(park, false);

        await carregarTarifas(park, false);

        await carregarDetalhes(park, false);

        await carregarLocalizacao(park, false); // NOVO: Carrega Lat/Lon e inicializa Leaflet

        await carregarMapa(park, false); // NOVO: Carrega Resumo de Vagas

        await calcularCusto(); // Calcula custo (já tem tratamento 400 próprio)



    } catch (err) {

        console.error("ERRO CRÍTICO NO MEU PARQUE:", err);

        alert(`Erro de Comunicação: Não foi possível obter detalhes do Parque do Campus de Azurem. Verifique o servidor/VPN.`);

        limparCamposDeDetalhe(park);

    }

}



async function carregarDadosParqueExterno(park) {

    try {

        // PASSO 2: Carrega apenas /info e /stats/occupancy (dados públicos) em paralelo.

        await Promise.all([

            carregarInfo(park, true), // Se falhar, limpa o essencial para 'Offline'

            carregarOcupacao(park, true) // Se falhar, limpa o essencial para '0%'

        ]);



        // PASSO 3: Limpa os campos que não devem ser mostrados (Define-os como "Restrito")

        ocultarCardsPrivados();



        // PASSO 4: Habilita o simulador

        habilitarSimuladorExterno(park);



    } catch (err) {

        // Este catch de alto nível apanha erros críticos

        console.error("Erro ao carregar parque externo:", err);

        // O ecrã já estará limpo, mas chama de novo para garantir

        limparCamposDeDetalhe(park);

    }

}



function ocultarCardsPrivados() {

    // Usa querySelector para encontrar os cards pelos elementos filhos

    const cardTarifas = document.querySelector('.card:has(#tarifa-noite)');

    const cardRegras = document.querySelector('.card:has(#seguranca-info)');

    const cardLocalizacao = document.querySelector('.card:has(#mapa-localizacao-render)');

    const cardMapaVagas = document.querySelector('.card:has(#mapa-vagas)');



    // Oculta os cards se existirem

    if (cardTarifas) cardTarifas.style.display = 'none';

    if (cardRegras) cardRegras.style.display = 'none';

    if (cardLocalizacao) cardLocalizacao.style.display = 'none';

    if (cardMapaVagas) cardMapaVagas.style.display = 'none';



    // Destrói o mapa Leaflet se existir

    if (leafletMap) {

        leafletMap.remove();

        leafletMap = null;

    }

}



function habilitarSimuladorExterno() {

    const btnCalc = $("btn-calc");

    if (btnCalc) {

        // Remove listeners antigos clonando o botão

        const newBtn = btnCalc.cloneNode(true);

        btnCalc.parentNode.replaceChild(newBtn, btnCalc);



        // Adiciona novo listener

        newBtn.addEventListener("click", () => calcularCusto());

    }

}



// Função auxiliar para limpar a UI após erro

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

    $("desconto-vv").textContent = defaultText;

    $("metodos-pag").textContent = defaultText;



    // Limpar detalhes

    $("seguranca-info").textContent = defaultText;

    $("tempo-max-estadia").textContent = defaultText;

    $("veiculos-permitidos").textContent = defaultText;

    $("telefone-apoio").textContent = defaultText;



    // Limpar Localização

    $("lat-value").textContent = defaultText;

    $("lon-value").textContent = defaultText;



    // Limpar mapa

    const mapContainer = $("mapa-vagas");

    if (mapContainer) {

        mapContainer.innerHTML = `<p style="color: red;">Offline. Falha de comunicação.</p>`;

    }

   

    // Limpar Mapa Leaflet

    const mapRenderContainer = document.getElementById('mapa-localizacao-render');

    if (mapRenderContainer) {

        mapRenderContainer.innerHTML = '<p style="padding: 1rem; color: red;">Mapa offline.</p>';

    }



    // Limpar custo

    $("valor").textContent = defaultText;



    if (leafletMap) {

        leafletMap.remove();

        leafletMap = null;

    }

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

             await carregarDadosParqueExterno(currentPark);

        }

    }

   

    console.log("Refresh concluído.");

}





// -------------------------

// ESTADO ONLINE / OFFLINE / LOTADO / MANUTENÇÃO (AJUSTADO)

// -------------------------



async function verificarEstadoParque(park, statusSpan) {

    // 1. O estado inicial é 'Pendente' (que no HTML é 'loading')

    statusSpan.textContent = "Pendente";

    statusSpan.className = "parks-list__status parks-list__status--loading";



    try {

        // Tentamos aceder ao endpoint principal /info

        const res = await fetch(`${park.apiBase}/info`);

       

        if (res.ok) {

            // 2. Sucesso: Parque ONLINE

            statusSpan.textContent = "Online";

            statusSpan.className = "parks-list__status parks-list__status--online";

           

            // Opcional: Se quiseres verificar se está lotado (90% ou mais),

            // terias de ler o JSON aqui e calcular, mas vamos manter o foco no Online/Offline.

        } else {

            // 3. Falha HTTP (ex: 404, 500, etc.): Parque OFFLINE (Problema de protocolo/serviço)

            statusSpan.textContent = "Offline";

            statusSpan.className = "parks-list__status parks-list__status--offline";

        }



    } catch (err) {

        // 4. Falha de Rede (ex: Failed to fetch, DNS, Timeout): Parque OFFLINE (Problema de conexão)

        statusSpan.textContent = "Offline";

        statusSpan.className = "parks-list__status parks-list__status--offline";

        console.error(`Erro de rede ao verificar estado de ${park.name}:`, err);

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



// CORRIGIDO: Carregar /details agora usa os IDs individuais do novo formato de parágrafo

async function carregarDetalhes(park = currentPark, useTryCatch = false) {

    if (!park) return;

   

    const runFetch = async () => {

        const res = await fetch(`${park.apiBase}/details`);

        if (!res.ok) throw new Error(`HTTP ${res.status}`);

        const data = await res.json();



        // Atualiza os campos individuais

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



// =========================================

// SUBSTITUA a função carregarMapa() no main.js

// =========================================



async function carregarMapa(park = currentPark, useTryCatch = false) {

    if (!park) return;



    const runFetch = async () => {

        const res = await fetch(`${park.apiBase}/map`);

        if (!res.ok) throw new Error(`HTTP ${res.status}`);

        const data = await res.json();



        // Buscar também a taxa de ocupação

        const resOcupacao = await fetch(`${park.apiBase}/stats/occupancy`);

        let taxaOcupacao = 0;

        let ocupados = 0;

        let total = 0;



        if (resOcupacao.ok) {

            const dataOcupacao = await resOcupacao.json();

            taxaOcupacao = dataOcupacao.percentagem_ocupacao ?? 0;

            ocupados = dataOcupacao.ocupados ?? 0;

            total = dataOcupacao.lotação_total ?? 0;

        }



        const mapContainer = $("mapa-vagas");

        if (!mapContainer) return;



        // Determinar cor da barra

        const corBarra = getCorBarra(taxaOcupacao);



        // Construir HTML completo

        let htmlContent = `

            <div class="parking-map">

                <div class="parking-map__wrapper">



                    <!-- Lado Esquerdo: Abas + Grid -->

                    <div class="parking-map__left">

                        <div class="parking-map__tabs">

                            ${Object.keys(data.resumo_pisos)

                                .sort((a, b) => {

                                    const numA = parseInt(a);

                                    const numB = parseInt(b);

                                    return numA - numB;   // garante -1, -2, 0, 1, 2…

                                })

                                .map((piso, index) => `

                                <button class="parking-map__tab ${index === 0 ? 'parking-map__tab--active' : ''}"

                                        data-piso="${piso}">

                                    Piso ${piso}

                                </button>

                        `).join('')}

                        </div>



                        <div class="parking-map__content">

                            ${Object.keys(data.resumo_pisos)

                                .sort((a, b) => parseInt(a) - parseInt(b))

                                .map((piso, index) =>

                                    criarGridDePiso(piso, data.mapa_completo_vagas, index === 0)

                                ).join('')}

                        </div>

                    </div>



                    <!-- Lado Direito: Barra de Ocupação -->

                    <div class="parking-map__right">

                        <span class="parking-map__bar-label">Ocupação</span>



                        <div class="parking-map__bar-container">

                            <div class="parking-map__bar-fill parking-map__bar-fill--${corBarra}"

                                 style="height: ${taxaOcupacao}%">

                            </div>

                            <div class="parking-map__bar-percent">

                                ${taxaOcupacao.toFixed(0)}%

                            </div>

                        </div>



                        <div class="parking-map__bar-info">

                            <span>${ocupados}/${total}</span>

                            <span>ocupados</span>

                        </div>

                    </div>



                </div>



                <!-- Legenda -->

                <div class="parking-map__legend">

                    <div class="parking-map__legend-item">

                        <div class="parking-map__legend-color parking-map__legend-color--livre"></div>

                        <span>Livre</span>

                    </div>

                    <div class="parking-map__legend-item">

                        <div class="parking-map__legend-color parking-map__legend-color--ocupado"></div>

                        <span>Ocupado</span>

                    </div>

                    <div class="parking-map__legend-item">

                        <i class="fa-solid fa-wheelchair"></i>

                        <span>Acessibilidade</span>

                    </div>

                    <div class="parking-map__legend-item">

                        <i class="fa-solid fa-leaf"></i>

                        <span>V. Elétrico</span>

                    </div>

                </div>

            </div>

        `;



        mapContainer.innerHTML = htmlContent;



        // Adicionar event listeners para as abas

        const tabs = mapContainer.querySelectorAll('.parking-map__tab');

        const contents = mapContainer.querySelectorAll('.parking-map__piso');



        tabs.forEach(tab => {

            tab.addEventListener('click', () => {

                tabs.forEach(t => t.classList.remove('parking-map__tab--active'));

                contents.forEach(c => c.classList.remove('parking-map__piso--active'));



                tab.classList.add('parking-map__tab--active');

                const piso = tab.dataset.piso;

                const content = mapContainer.querySelector(`.parking-map__piso[data-piso="${piso}"]`);

                if (content) content.classList.add('parking-map__piso--active');

            });

        });

    }



    if (useTryCatch) {

        try {

            await runFetch();

        } catch (err) {

            console.error("Erro ao carregar /map:", err);

            $("mapa-vagas").innerHTML = '<p style="color: red;">Falha ao carregar o mapa detalhado.</p>';

        }

    } else {

        await runFetch();

    }

}



// =========================================

// FUNÇÕES AUXILIARES (adicione abaixo)

// =========================================



function criarGridDePiso(piso, todasVagas, isActive) {

    const vagasDoPiso = todasVagas.filter(vaga => vaga.piso == piso);



    return `

        <div class="parking-map__piso ${isActive ? 'parking-map__piso--active' : ''}" data-piso="${piso}">

            <div class="parking-map__grid">

                ${vagasDoPiso.map(vaga => criarCelulaVaga(vaga)).join('')}

            </div>

        </div>

    `;

}



function criarCelulaVaga(vaga) {

    const isLivre = vaga.status === 'FREE';

    const cor = isLivre ? 'livre' : 'ocupado';



    let icone = '';

    if (vaga.tipo === 'acessibilidade') {

        icone = '<i class="fa-solid fa-wheelchair"></i>';

    } else if (vaga.tipo === 'veiculo_eletrico') {

        icone = '<i class="fa-solid fa-leaf"></i>';

    }



    return `

        <div class="parking-map__spot parking-map__spot--${cor}" data-id="${vaga.id}">

            ${icone}

            <span class="parking-map__spot-id">ID ${vaga.id}</span>

        </div>

    `;

}



function getCorBarra(taxa) {

    if (taxa < 50) return 'verde';

    if (taxa < 80) return 'amarelo';

    return 'vermelho';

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

// NOVO: Carregar Localização (Lat/Lon) - com inicialização Leaflet

// -------------------------

async function carregarLocalizacao(park = currentPark, useTryCatch = false) {

    if (!park) return;

    const mapElementId = 'mapa-localizacao-render';



    const runFetch = async () => {

        // Reutiliza o endpoint /info que contém Lat/Lon

        let infoRes = await fetch(`${park.apiBase}/info`);

        if (!infoRes.ok) throw new Error(`HTTP ${infoRes.status}`);

        const info = await infoRes.json();



        // Extrai Lat/Lon

        const lat = info.latitude;

        const lon = info.longitude;

        const coords = [lat, lon];

       

        // Preenche os spans do esqueleto

        $("lat-value").textContent = lat !== undefined ? lat.toFixed(6) : "N/D";

        $("lon-value").textContent = lon !== undefined ? lon.toFixed(6) : "N/D";



        // ----------------------------------------------------

        // LÓGICA LEAFLET

        // ----------------------------------------------------



        // 1. Destruir mapa anterior se existir

        if (leafletMap) {

            leafletMap.remove();

            leafletMap = null;

        }

       

        // 2. Inicializar o mapa (CRIAMOS UM NOVO DIV TEMPORÁRIO PARA INICIALIZAÇÃO)

        const mapContainer = document.getElementById('mapa-localizacao-render');

        if (!mapContainer) return;



        // Se houver coordenadas válidas

        if (lat !== undefined && lon !== undefined) {

             // 2.1 Criar uma div temporária para o Leaflet usar (necessário se o container é reutilizado)

            mapContainer.innerHTML = ''; // Limpar o container de qualquer HTML anterior

           

            // 2.2 Inicializar o mapa (Cria o mapa no div com zoom e centro nas coordenadas)

            leafletMap = L.map(mapContainer).setView(coords, 17); // Zoom 17 é bom para estacionamentos



            // 2.3 Adiciona a camada de tiles (OpenStreetMap)

            L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {

                attribution: '&copy; <a href="http://www.openstreetmap.org/copyright">OpenStreetMap</a>'

            }).addTo(leafletMap);



            // 2.4 Adiciona um marcador na localização do parque

            L.marker(coords)

             .addTo(leafletMap)

             .bindPopup(`<b>${park.name}</b>`)

             .openPopup();

             

             leafletMap.invalidateSize();

        }

    }



    if (useTryCatch) {

        try { await runFetch(); } catch (err) {

            console.error("Erro ao carregar Localização:", err);

            $("lat-value").textContent = "Erro";

            $("lon-value").textContent = "Erro";

            const mapContainer = document.getElementById('mapa-localizacao-render');

            if(mapContainer) mapContainer.innerHTML = '<p style="padding: 1rem; color: red;">Não foi possível carregar o mapa. Verifique as coordenadas e a ligação.</p>';

        }

    } else {

        await runFetch(); // Erro delegado

    }

}





// -------------------------

// SIMULADOR DE CUSTO

// -------------------------



async function calcularCusto() {

    if (!currentPark) return; // ✅ Remove verificação de isMine

    const tempo = $("tempo").value || 0;



    try {

        const res = await fetch(`${currentPark.apiBase}/cost?tempo=${tempo}`);



        if (!res.ok) {

            if (res.status === 400) {

                const errorData = await res.json();

                alert(`Erro de Simulação (400): ${errorData.erro || 'Valor Inválido.'}`);

                $("valor").textContent = "-";

                return;

            }

            throw new Error(`HTTP ${res.status}`);

        }



        const data = await res.json();



        if (data.valor !== undefined) {

            $("valor").textContent = data.valor.toFixed(2);

        } else {

            $("valor").textContent = "-";

        }

    } catch (err) {

        console.error("Erro no cálculo de custo:", err);

        $("valor").textContent = "-";

        alert(`Erro ao calcular custo: ${err.message}`);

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

   

    // Ligar o novo botão de refresh global

    const btnRefreshGlobal = $("btn-refresh-global");

    if (btnRefreshGlobal) {

        btnRefreshGlobal.addEventListener("click", refreshAll);

    }



    // Configurar o refresh automático (a cada 30 segundos)

    setInterval(refreshAll, 30000);

});