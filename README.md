# Gestão de Parques de Estacionamento
## Como Executar o Projeto

Para que tudo funcione corretamente, o servidor e o cliente devem ser executados a partir da pasta **raiz** do projeto (`Projeto-FSD/`).

### Pré-requisitos

1.  **Instalar Dependências:**
    O projeto usa a biblioteca `Flask` para a API REST.
    
    pip install Flask
    
    (Podes adicionar `Flask` ao teu `requirements.txt` e usar `pip install -r requirements.txt`)

2.  **Configurar o `config.py`:**
    Este ficheiro está no `.gitignore`. Cada membro do grupo deve criar o seu. O conteúdo depende se és o servidor ou o cliente.

    **Se fores correr o SERVIDOR:**
    Usa `HOST = "0.0.0.0"` para "ouvir" em todas as redes (incluindo a VPN).
    
    # config.py (para a MÁQUINA SERVIDOR)
    HOST = "0.0.0.0"      # IP para "ouvir"
    PORT = 5001           # Porta para os Sensores (TCP)
    API_PORT = 5000       # Porta para a API REST (HTTP)
    
    BUFFER = 1024
    MAX_WORKERS = 25  # Número de threads ativas
    INTERVAL = 5   
    

    **Se fores correr um CLIENTE (e ligar a outro PC):**
    Usa o IP da VPN da máquina que está a correr o servidor.
    
    # config.py (para a MÁQUINA CLIENTE)
    HOST = "172.26.227.102"  # <-- MUDAR: Pôr o IP da VPN do Servidor
    PORT = 5001
    API_PORT = 5000
    # ... (BUFFER, MAX_WORKERS, etc.)

### 1. Arrancar o Servidor (Parque)

1.  Confirma que o teu `config.py` tem `HOST = "0.0.0.0"`.
2.  Abre um terminal na raiz do projeto (`Projeto-FSD/`).
3.  Executa o comando:

python -m Parque.server

4.  Deverás ver o log a indicar que os servidores TCP e REST estão a correr.
5.  **(Importante)** Se estiveres em rede (VPN), vê qual é o teu IP da VPN (ex: com `ipconfig` ou `ifconfig`). Anota-o. Vais precisar de o dar aos teus clientes.

### 2. Arrancar o Cliente (Sensores)

O `client.py` simula múltiplos sensores (`Lugar`) que se ligam ao servidor.

**Modo Local (Servidor e Cliente no mesmo PC):**
1.  Confirma que o `config.py` tem `HOST = "127.0.0.1"` ou `HOST = "localhost"`.
2.  Abre um **novo terminal** na raiz do projeto.
3.  Executa:

    python -m Lugar.client


**Modo Rede (Servidor e Clientes em PCs diferentes):**
1.  Obtém o IP da VPN da máquina que está a correr o servidor.
2.  Edita o teu `config.py` e coloca esse IP no `HOST`.
3.  Abre um terminal na raiz do projeto.
4.  Executa:
    
    python -m Lugar.client
    
5.  (Opcional) Pode-se fazer isto em várias máquinas cliente em simultâneo.

## Como Testar a API REST

Após o servidor arrancar, podes testar os *endpoints* da API (que corre na `API_PORT`, ex: 5000) usando o Postman.

### Teste Local

* `GET http://localhost:5000/info`
* `GET http://localhost:5000/custo?tempo=90`

### Teste em Rede (VPN)

Se estiveres noutra máquina na VPN, **substitui `localhost` pelo IP do servidor**:

* `GET http://172.26.227.102:5000/info`
* `GET http://172.26.227.102:5000/custo?tempo=90`

### Endpoint: `GET /info`

* **Resposta (Exemplo):**
    ```json
    {
      "nome": "Parque do Campus de Azurem",
      "lotação": 25,
      "livre": 10,
      // ... etc.
    }
    ```

### Endpoint: `GET /custo`

* **Resposta (Exemplo p/ 90 min):**
    ```json
    {
      "valor": 3.50
    }
    ```

* **Resposta (Exemplo de Erro 400):**
    ```json
    {
      "erro": "Valor inválido para 'tempo': 'abc'. Deve ser um número inteiro positivo."
    }
    ```

## Como Confirmar Registo no Gestor

O Parque de Estacionamento regista-se automaticamente no serviço central **Gestor de Parques** (fornecido pelos docentes) para ser descoberto por todos os Clientes Web.

Esta funcionalidade é executada numa **thread daemon** separada no `server.py`, garantindo que o *heartbeat* não interfere com o servidor TCP.

### Detalhes do Registo Automático

* **Endereço do Gestor:** `192.168.233.151:6666` (acessível via VPN).
* **Método/URL:** O parque envia um pedido `POST` para `/parque`.
* **Periodicidade:** O registo **tem de ser renovado a cada 3 minutos** (180 segundos).

O *payload* (corpo do pedido) inclui o IP da VPN do Servidor (ex: `10.8.0.254`) e a `API_PORT` (ex: 8000), para que outros clientes saibam como nos contactar.

### Teste Manual de Registo (Postman)

Podes validar o protocolo de registo enviando o `payload` manualmente com o **Postman** (o código retorna `200 (Sucesso)` se o formato estiver correto):

1.  **Abre o Postman e envia o seguinte pedido:**
    ```
    POST [http://192.168.233.151:6666/parque](http://192.168.233.151:6666/parque)
    ```

2.  **Configura o Body como `raw -> JSON` e insere o payload do seu parque:**

    ```json
    {
      "nome": "Parque do Campus de Azurem",
      "ip": "10.8.0.254",
      "porta": 8000
    }
    ```

3.  **Resposta Esperada:** `200 OK` (Sucesso).

### Teste de Confirmação (Postman)

Confirma se o seu parque está ativo e visível no Gestor, utilizando o **Postman** para consultar a lista de parques:

1.  **Certifica-te de que o teu servidor está a correr** (para enviar o *heartbeat*).
2.  **Abre o Postman e envia o seguinte pedido `GET`:**

    ```
    GET [http://192.168.233.151:6666/parque](http://192.168.233.151:6666/parque)
    ```

* **Resposta (Exemplo de Sucesso):** O teu parque deve aparecer na lista de objetos JSON.
    ```json
    [
      {
        [{"ip": "192.168.233.151", "porta": 6667, "nome": "Parque A", "atualizado": "2025-11-10T17:36:20.976322"}, {"nome":"Parque dos Ratos", "ip": "10.8.0.238", "porta": 5000, "atualizado": "2025-11-10T17:34:00.481252"}, {"nome": "Parque do Campus de Azurem", "ip": "10.8.0.254", "porta": 8000, "atualizado": "2025-11-10T17:36:05.568762"}]  
    ]
    ```

* **(Verificação Crítica):** Se o teu servidor for desligado, o teu parque deverá ser **removido** desta lista após 3 minutos.

*(Esta secção será preenchida quando o Ponto 7 - Registo no Gestor - estiver implementado.)*