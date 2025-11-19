// -------------------------
// CONFIGURAÇÃO DOS PARQUES
// -------------------------

// Ajusta o apiBase do Gualtar se tiveres mesmo outro servidor a correr lá.
const parksConfig = [
    {
        id: "azurem",
        name: "Parque do Campus de Azurém",
        apiBase: window.location.origin,   // o parque onde corre esta interface
    },
    {
        id: "gualtar",
        name: "Parque do Campus de Gualtar",
        apiBase: "http://192.168.1.50:8000",  // EXEMPLO -> altera para o IP/porta reais (ou deixa assim e vai aparecer Offline)
    }
];

let currentPark = null;   // parque atualmente selecionado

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

function renderParksList() {
    const list = $("parks-list");
    list.innerHTML = "";

    parksConfig.forEach((park, index) => {
        const li = createEl("li", "parks-list__item");
        li.dataset.parkId = park.id;

        const nameSpan = createEl("span", "parks-list__name", park.name);
        const statusSpan = createEl("span", "parks-list__status parks-list__status--loading", "A verificar...");

        li.appendChild(nameSpan);
        li.appendChild(statusSpan);
        list.appendChild(li);

        // Primeiro parque selecionado por defeito
        if (index === 0) {
            li.classList.add("parks-list__item--active");
            currentPark = park;
        }

        li.addEventListener("click", () => {
            selecionarParque(park.id);
        });

        verificarEstadoParque(park, statusSpan);
    });
}

function selecionarParque(parkId) {
    const park = parksConfig.find(p => p.id === parkId);
    if (!park) return;
    currentPark = park;

    const items = document.querySelectorAll(".parks-list__item");
    items.forEach(li => {
        if (li.dataset.parkId === parkId) {
            li.classList.add("parks-list__item--active");
        } else {
            li.classList.remove("parks-list__item--active");
        }
    });

    carregarInfo();
    carregarOcupacao();
}

// -------------------------
// ESTADO ONLINE / OFFLINE / LOTADO / MANUTENÇÃO
// -------------------------

async function verificarEstadoParque(park, statusSpan) {
    try {
        const res = await fetch(`${park.apiBase}/health`);
        if (!res.ok) {
            statusSpan.textContent = "Manutenção";
            statusSpan.className = "parks-list__status parks-list__status--maintenance";
            return;
        }

        // Online por defeito
        statusSpan.textContent = "Online";
        statusSpan.className = "parks-list__status parks-list__status--online";

        // Verificar se está lotado
        try {
            const occRes = await fetch(`${park.apiBase}/stats/occupancy`);
            if (occRes.ok) {
                const data = await occRes.json();
                if ((data.percentagem_ocupacao ?? 0) >= 100) {
                    statusSpan.textContent = "Lotado";
                    statusSpan.className = "parks-list__status parks-list__status--full";
                }
            }
        } catch (e) {
            console.warn("Erro ao verificar ocupação para estado Lotado:", e);
        }

    } catch (err) {
        statusSpan.textContent = "Offline";
        statusSpan.className = "parks-list__status parks-list__status--offline";
        console.error(`Erro ao verificar health de ${park.name}:`, err);
    }
}

// -------------------------
// CARREGAR INFO DO PARQUE ATUAL
// -------------------------

async function carregarInfo() {
    if (!currentPark) return;

    try {
        const res = await fetch(`${currentPark.apiBase}/info`);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();

        $("park-name").textContent = data.nome || currentPark.name;
        $("lotacao").textContent = data["lotação"] ?? 0;
        $("livre").textContent = data.livre ?? 0;
        $("ocupados").textContent = (data["lotação"] ?? 0) - (data.livre ?? 0);

        $("tarifa-base").textContent =
            data.tarifa_base !== undefined ? data.tarifa_base + " €" : "-";
        $("tarifa-hora").textContent =
            data["tarifa/h"] !== undefined ? data["tarifa/h"] + " €/h" : "-";
        $("tarifa-max").textContent =
            data.tarifa_max !== undefined ? data.tarifa_max + " €" : "-";
    } catch (err) {
        console.error("Erro ao carregar /info:", err);
        $("park-name").textContent = currentPark.name + " (erro ao obter dados)";
        $("lotacao").textContent = "0";
        $("livre").textContent = "0";
        $("ocupados").textContent = "0";
        $("tarifa-base").textContent = "-";
        $("tarifa-hora").textContent = "-";
        $("tarifa-max").textContent = "-";
    }
}

async function carregarOcupacao() {
    if (!currentPark) return;

    try {
        const res = await fetch(`${currentPark.apiBase}/stats/occupancy`);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();

        $("percent").textContent = (data.percentagem_ocupacao ?? 0) + "%";
    } catch (err) {
        console.error("Erro ao carregar /stats/occupancy:", err);
        $("percent").textContent = "0%";
    }
}

// -------------------------
// SIMULADOR DE CUSTO
// -------------------------

async function calcularCusto() {
    if (!currentPark) return;
    const tempo = $("tempo").value || 0;

    try {
        const res = await fetch(`${currentPark.apiBase}/cost?tempo=${tempo}`);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();

        if (data.valor !== undefined) {
            $("valor").textContent = data.valor.toFixed(2);
        } else if (data.erro) {
            alert(data.erro);
        } else {
            $("valor").textContent = "-";
        }
    } catch (err) {
        console.error("Erro ao chamar /cost:", err);
        $("valor").textContent = "-";
    }
}

// -------------------------
// INICIALIZAÇÃO
// -------------------------

document.addEventListener("DOMContentLoaded", () => {
    renderParksList();
    carregarInfo();
    carregarOcupacao();

    const btn = $("btn-calc");
    if (btn) {
        btn.addEventListener("click", calcularCusto);
    }
});