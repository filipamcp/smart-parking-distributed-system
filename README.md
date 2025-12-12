# Gestão de Parques de Estacionamento

## Como Executar o Projeto

Para que tudo funcione corretamente, executa o servidor e o cliente a partir da pasta **raiz** do projeto (`Projeto-FSD/`).

### Pré-requisitos

1.  **Instala Dependências:**
    O projeto utiliza Flask, requests, cryptography e flask-cors.

    *Instala todas as dependências com o seguinte comando:*

    `pip install Flask requests cryptography flask-cors`
    

2.  **Configura o `config.py`:**
    Define as configurações de rede cruciais, atualizando a porta do Gestor para `8080`.

    **Se fores correr o SERVIDOR:**
    Usa `HOST = "0.0.0.0"` para ouvir em todas as redes (incluindo a VPN).
    
    ```python
    # config.py (para a MÁQUINA SERVIDOR)
    # config.py (para a MÁQUINA SERVIDOR)
    HOST = "0.0.0.0"       # IP para "ouvir"
    PORT = 5002            # Porta para os Sensores (TCP)
    API_PORT = 8000          # Porta para a API REST (HTTP)

    # Endereço do Gestor (fornecido pelos docentes)
    MANAGER_HOST = "192.168.233.151"
    MANAGER_PORT = 8080    # <--- CORRIGE para a porta correta da Fase 4
    
    BUFFER = 1024
    MAX_WORKERS = 25
    INTERVAL = 5   
    ```

    **Se fores correr um CLIENTE (e ligar a outro PC):**
    Usa o IP da VPN da máquina que está a correr o servidor.
    
    ```python
    # config.py (para a MÁQUINA CLIENTE)
    # config.py (para a MÁQUINA CLIENTE)
    HOST = "10.8.0.254"   # <-- MUDA: Põe o IP da VPN do Servidor
    PORT = 5002           # Porta para os Sensores (TCP)
    API_PORT = 8000         # Porta da API (para testes)

    # Endereço do Gestor (não usado pelo cliente, mas bom para testar)
    MANAGER_HOST = "192.168.233.151"
    MANAGER_PORT = 8080    # <--- CORRIGE para a porta correta da Fase 4
    
    BUFFER = 1024
    MAX_WORKERS = 25
    INTERVAL = 5
    ```

### 1. Arranca o Servidor (Parque)

1.  Confirma que o teu `config.py` tem `HOST = "0.0.0.0"`.
2.  Abre um terminal na raiz do projeto (`Projeto-FSD/`).
3.  Executa o comando:

    `python -m Parque.server`

4.  Verifica o log para confirmar que os servidores TCP, REST e o Heartbeat (Registo Certificado) estão a correr.
5.  **(Importante)** Se estiveres em rede (VPN), verifica qual é o teu IP da VPN (ex: com `ipconfig` ou `ifconfig`) e anota-o.

### 2. Arranca o Cliente (Sensores)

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
    
5.  Corre isto com várias máquinas cliente em simultâneo.

## Como Testar a API REST

Após o servidor arrancar, testa os *endpoints* da API (que corre na `API_PORT`, ex: 8000) usando o Postman ou o teu browser.

**URL Base (Exemplo Local):** `http://localhost:8000`
**URL Base (Exemplo Rede/VPN):** `http://10.8.0.250:8000` (substitui pelo IP do teu servidor)

### Endpoints Disponíveis

Vê a lista completa de todos os *endpoints* que a API suporta:

#### Endpoints Seguros

* **`GET /secure/info`**
    * **Descrição:** Devolve a informação completa do parque, a assinatura RSA e o certificado PEM.
    * **Exemplo:** `http://localhost:8000/secure/info`
* **`GET /secure/custo?tempo=X`**
    * **Descrição:** Calcula o custo de uma estadia, devolvendo a resposta dentro do envelope seguro com assinatura e certificado.
    * **Exemplo:** `http://localhost:8000/secure/custo?tempo=90`

#### Endpoints Obrigatórios

* **`GET /info`**
    * **Descrição:** Devolve a informação principal do parque (nome, lotação total, livres, tarifas base, localização).
    * **Exemplo:** `http://localhost:8000/info`

* **`GET /cost?tempo=X`**
    * **Descrição:** Calcula o custo de uma estadia. Requer um parâmetro `tempo` em minutos. (Anteriormente `/custo`).
    * **Exemplo:** `http://localhost:8000/cost?tempo=90`
    * **Exemplo Erro 400:** `http://localhost:8000/cost` (devolve erro se faltar o `?tempo=`)

#### Endpoints Adicionais

* **`GET /tariffs`**
    * **Descrição:** Devolve um JSON com todos os detalhes de tarifas, descontos (Via Verde) e métodos de pagamento.
    * **Exemplo:** `http://localhost:8000/tariffs`

* **`GET /map`**
    * **Descrição:** Devolve a estrutura detalhada do parque, incluindo resumo por pisos, vagas especiais (acessibilidade, elétricos) e a lista completa de todas as vagas.
    * **Exemplo:** `http://localhost:8000/map`

* **`GET /details`**
    * **Descrição:** Devolve informações de segurança, regras (tempo máximo, veículos) e contactos de apoio.
    * **Exemplo:** `http://localhost:8000/details`

#### Endpoints de Estatística

* **`GET /stats/occupancy`**
    * **Descrição:** Devolve um resumo estatístico da ocupação atual, incluindo a percentagem.
    * **Exemplo:** `http://localhost:8000/stats/occupancy`

* **`GET /spots/available`**
    * **Descrição:** Devolve uma lista "leve" apenas com os IDs das vagas que estão "FREE" no momento.
    * **Exemplo:** `http://localhost:8000/spots/available`

* **`GET /stats/prediction`**
    * **Descrição:** Devolve uma previsão da tendência do parque (a encher/a esvaziar) com base na hora do dia do servidor.
    * **Exemplo:** `http://localhost:8000/stats/prediction`

#### Endpoint de Sistema

* **`GET /health`**
    * **Descrição:** Endpoint simples para verificar se a API está "viva" e a responder.
    * **Exemplo:** `http://localhost:8000/health`

## Como Confirmar Registo no Gestor

O Parque de Estacionamento regista-se automaticamente no serviço central **Gestor de Parques** (fornecido pelos docentes).

### Detalhes do Registo Automático

O processo de registo agora é de dois passos:

1.  **Registo Inicial (Certificado):** No arranque, envia um `POST` para **`/parque_certificado`** (em vez de `/parque`), incluindo a chave pública (pubKey). Isto obtém o certificado digital.
2.  **Heartbeat (Renovação):** A cada **3 minutos** (180 segundos), envia um `POST` para **`/parque`** para renovar a sua presença.

* **Endereço do Gestor:** `192.168.233.151:8080` (acessível via VPN).
* **Periodicidade:** O registo tem de ser renovado a cada 3 minutos (180 segundos).

### Teste Manual de Confirmação

Confirma se o teu parque está ativo e visível no Gestor, utilizando o Postman para consultar a lista de parques:

1.  **Confirma que o teu servidor está a correr** (para enviar o *heartbeat*).
2.  **Abre o Postman e envia o seguinte pedido `GET`:**

    ```
    GET [http://192.168.233.151:8080/parque](http://192.168.233.151:8080/parque)
    ```

* **Resposta (Exemplo de Sucesso):** O teu parque deve aparecer na lista de objetos JSON.
* **(Verificação Crítica):** Se o teu servidor for desligado, o teu parque deverá ser removido desta lista após 3 minutos.