# Gestão de Parques de Estacionamento
## Como Executar o Projeto

Para que tudo funcione corretamente, o servidor e o cliente devem ser executados a partir da pasta **raiz** do projeto (`Projeto-FSD/`).

### Pré-requisitos

1.  **Instalar Dependências:**
    O projeto usa a biblioteca `Flask` para a API REST.
    
    `pip install Flask`
    
    (Podes adicionar `Flask` ao teu `requirements.txt` e usar `pip install -r requirements.txt`)

2.  **Configurar o `config.py`:**
    Este ficheiro está no `.gitignore`. Cada membro do grupo deve criar o seu. O conteúdo depende se és o servidor ou o cliente.

    **Se fores correr o SERVIDOR:**
    Usa `HOST = "0.0.0.0"` para "ouvir" em todas as redes (incluindo a VPN).
    
    ```python
    # config.py (para a MÁQUINA SERVIDOR)
    HOST = "0.0.0.0"      # IP para "ouvir"
    PORT = 5002           # Porta para os Sensores (TCP)
    API_PORT = 5000       # Porta para a API REST (HTTP)
    
    BUFFER = 1024
    MAX_WORKERS = 25  # Número de threads ativas
    INTERVAL = 5   
    ```

    **Se fores correr um CLIENTE (e ligar a outro PC):**
    Usa o IP da VPN da máquina que está a correr o servidor.
    
    ```python
    # config.py (para a MÁQUINA CLIENTE)
    HOST = "10.8.0.250"  # <-- MUDAR: Pôr o IP da VPN do Servidor
    PORT = 5002          # Porta para os Sensores (TCP)
    API_PORT = 5000
    # ... (BUFFER, MAX_WORKERS, etc.)
    ```

### 1. Arrancar o Servidor (Parque)

1.  Confirma que o teu `config.py` tem `HOST = "0.0.0.0"`.
2.  Abre um terminal na raiz do projeto (`Projeto-FSD/`).
3.  Executa o comando:

    `python -m Parque.server`

4.  Deverás ver o log a indicar que os servidores TCP e REST estão a correr.
5.  **(Importante)** Se estiveres em rede (VPN), vê qual é o teu IP da VPN (ex: com `ipconfig` ou `ifconfig`). Anota-o. Vais precisar de o dar aos teus clientes.

### 2. Arrancar o Cliente (Sensores)

O `client.py` simula múltiplos sensores (`Lugar`) que se ligam ao servidor.

**Modo Local (Servidor e Cliente no mesmo PC):**
1.  Confirma que o `config.py` tem `HOST = "127.0.0.1"` ou `HOST = "localhost"`.
2.  Abre um **novo terminal** na raiz do projeto.
3.  Executa:

    `python -m Lugar.client`


**Modo Rede (Servidor e Clientes em PCs diferentes):**
1.  Obtém o IP da VPN da máquina que está a correr o servidor.
2.  Edita o teu `config.py` e coloca esse IP no `HOST`.
3.  Abre um terminal na raiz do projeto.
4.  Executa:
    
    `python -m Lugar.client`
    
5.  (Opcional) Pode-se fazer isto em várias máquinas cliente em simultâneo.

---

## Como Testar a API REST

Após o servidor arrancar, podes testar os *endpoints* da API (que corre na `API_PORT`, ex: 5000) usando o Postman ou o teu browser.

**URL Base (Exemplo Local):** `http://localhost:5000`
**URL Base (Exemplo Rede/VPN):** `http://10.8.0.250:5000` (substituir pelo IP do teu servidor)

### Endpoints Disponíveis

Aqui está a lista completa de todos os *endpoints* que a API suporta:

#### Endpoints Obrigatórios (Fase 2)

* **`GET /info`**
    * **Descrição:** Devolve a informação principal do parque (nome, lotação total, livres, tarifas base, localização).
    * **Exemplo:** `http://localhost:5000/info`

* **`GET /cost?tempo=X`**
    * **Descrição:** Calcula o custo de uma estadia. Requer um parâmetro `tempo` em minutos. (Anteriormente `/custo`).
    * **Exemplo:** `http://localhost:5000/cost?tempo=90`
    * **Exemplo Erro 400:** `http://localhost:5000/cost` (devolve erro se faltar o `?tempo=`)

#### Endpoints Adicionais (Enriquecimento Fase 3)

* **`GET /tariffs`**
    * **Descrição:** Devolve um JSON com todos os detalhes de tarifas, descontos (Via Verde) e métodos de pagamento.
    * **Exemplo:** `http://localhost:5000/tariffs`

* **`GET /map`**
    * **Descrição:** Devolve a estrutura detalhada do parque, incluindo resumo por pisos, vagas especiais (acessibilidade, elétricos) e a lista completa de todas as vagas.
    * **Exemplo:** `http://localhost:5000/map`

* **`GET /details`**
    * **Descrição:** Devolve informações de segurança, regras (tempo máximo, veículos) e contactos de apoio.
    * **Exemplo:** `http://localhost:5000/details`

#### Endpoints de Estatística

* **`GET /stats/occupancy`**
    * **Descrição:** Devolve um resumo estatístico da ocupação atual, incluindo a percentagem.
    * **Exemplo:** `http://localhost:5000/stats/occupancy`

* **`GET /spots/available`**
    * **Descrição:** Devolve uma lista "leve" apenas com os IDs das vagas que estão "FREE" no momento.
    * **Exemplo:** `http://localhost:5000/spots/available`

* **`GET /stats/prediction`**
    * **Descrição:** Devolve uma previsão da tendência do parque (a encher/a esvaziar) com base na hora do dia do servidor.
    * **Exemplo:** `http://localhost:5000/stats/prediction`

#### Endpoint de Sistema

* **`GET /health`**
    * **Descrição:** Endpoint simples para verificar se a API está "viva" e a responder.
    * **Exemplo:** `http://localhost:5000/health`

## Como Confirmar Registo no Gestor

*(Esta secção será preenchida quando o Ponto 7 - Registo no Gestor - estiver implementado.)*