# Smart Parking Distributed System

![Python](https://img.shields.io/badge/Python-3.8%2B-blue?style=for-the-badge&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-REST%20API-green?style=for-the-badge&logo=flask&logoColor=white)
![Security](https://img.shields.io/badge/Security-RSA%20%7C%20X.509-red?style=for-the-badge&logo=letsencrypt&logoColor=white)
![Architecture](https://img.shields.io/badge/Architecture-Distributed%20System-purple?style=for-the-badge)

Um sistema distribuído, seguro e concorrente para a gestão inteligente de parques de estacionamento. O projeto integra comunicação de baixo nível com sensores IoT via TCP, uma API REST pública desenvolvida em Flask, validação criptográfica de dados com chaves RSA/certificados X.509 e um cliente Web em tempo real (Single Page Application).


## 🏗️ Arquitetura do Sistema

O sistema foi desenhado com base numa arquitetura unificada e thread-safe, garantindo que o estado global dos lugares é partilhado de forma atómica entre os diferentes protocolos de comunicação:

1. **Servidor Central (`Parque/`):** Gere a concorrência através de multithreading (`ThreadPoolExecutor`), escutando sensores via TCP e servindo a API REST em threads dedicadas sem bloqueios.
2. **Cliente de Sensores (`Lugar/`):** Simula nós IoT que monitorizam o estado das vagas (`FREE`/`OCCUPIED`) e comunicam eventos via TCP em formato Request-Reply.
3. **Gestor de Parques (Serviço de Descoberta):** Atua como ponto central para registo (Heartbeat) e como Autoridade de Certificação (CA) para emissão de certificados X.509.
4. **Cliente Web (`static/` & `templates/`):** Interface gráfica responsiva com mapas interativos (Leaflet), verificação em tempo real de assinaturas digitais e simulador de tarifas.

---

## ✨ Funcionalidades Principais

- **Concorrência Segura:** Proteção de dados partilhados recorrendo a `threading.Lock` para evitar condições de corrida na atribuição de IDs e alteração de estados.
- **Protocolo TCP Customizado:** Comunicação leve com sensores suportando comandos como `REQ_ID`, `STATUS <id> <state>` e `BYE`.
- **Criptografia Assimétrica (RSA-PSS + SHA256):** Geração local de pares de chaves e assinatura digital de payloads JSON para garantir a integridade e inrepudiabilidade dos dados.
- **Tolerância a Faltas e Degradação Graciosa:** Mecanismo de heartbeat automático a cada 3 minutos e modo de resiliência caso o serviço central fique offline.

---

## ⚙️ Pré-requisitos e Instalação

1. Certifica-te de que tens o **Python 3.8+** instalado no teu sistema.
2. Clona este repositório e navega para a pasta raiz:
```bash
git clone [https://github.com/teu-utilizador/distributed-parking-management-system.git](https://github.com/teu-utilizador/distributed-parking-management-system.git)
cd distributed-parking-management-system
```

3. Instala as dependências necessárias através do `pip`:
```bash
pip install Flask requests cryptography flask-cors

```



---

## 🚀 Guia de Execução

> **Nota:** Todos os comandos devem ser executados a partir do diretório raiz do projeto.

### 1. Configuração de Rede (`config.py`)

Antes de iniciar, ajusta o ficheiro `config.py` consoante o teu ambiente de execução (Local vs. Rede/VPN):

```python
# Exemplo de configuração (config.py)
HOST = "0.0.0.0"          # "0.0.0.0" para o Servidor | IP do Servidor para os Clientes
PORT = 5002               # Porta de escuta TCP para os sensores
API_PORT = 8000           # Porta HTTP para a API REST
MANAGER_HOST = "192.168.233.151" # IP do Gestor de Parques (CA)
MANAGER_PORT = 8080       # Porta do Gestor
BUFFER = 1024
MAX_WORKERS = 25          # Limite de threads para o pool TCP

```

### 2. Iniciar o Servidor Central

Inicia o nó principal que irá levantar o servidor TCP, a API REST e a thread de registo contínuo:

```bash
python -m Parque.server

```

### 3. Iniciar os Sensores (Clientes IoT)

Em outro terminal (na mesma máquina ou em máquinas separadas ligadas à mesma rede), inicia a simulação dos sensores:

```bash
python -m Lugar.client

```

---

## 🔌 Referência da API REST

A API pública permite a integração com clientes externos e interfaces de monitorização. O servidor corre por defeito em `http://localhost:8000`.

### 🛡️ Endpoints Seguros (Envelope Criptográfico)

Retornam os dados encapsulados num objeto JSON contendo a `mensagem`, o `certificado` PEM do parque e a `assinatura` gerada via RSA-PSS.

| Método | Endpoint | Descrição |
| --- | --- | --- |
| `GET` | `/secure/info` | Retorna o estado completo do parque com assinatura digital de autenticidade. |
| `GET` | `/secure/custo?tempo={min}` | Calcula a tarifa para o tempo especificado devolvendo um recibo assinado. |

### 📊 Endpoints Públicos e Estatísticas

| Método | Endpoint | Descrição |
| --- | --- | --- |
| `GET` | `/info` | Metadados gerais (nome, lotação máxima, vagas livres, coordenadas GPS). |
| `GET` | `/cost?tempo={min}` | Simulador de custo rápido para estadias em minutos. |
| `GET` | `/tariffs` | Tabela detalhada de preços, taxas noturnas, fim de semana e descontos (Via Verde). |
| `GET` | `/map` | Mapeamento estruturado das vagas por piso e tipos especiais (Elétricos / Mobilidade Reduzida). |
| `GET` | `/stats/occupancy` | Métricas em tempo real sobre a percentagem de ocupação do parque. |
| `GET` | `/stats/prediction` | Previsão algorítmica de tendência ("A encher", "Estável", "A esvaziar"). |
| `GET` | `/spots/available` | Lista leve contendo exclusivamente os IDs das vagas livres no momento. |
| `GET` | `/health` | Health check para monitorização de estado do serviço. |

---

## 🔐 Segurança e Autenticação (Fase 4)

A arquitetura de segurança baseia-se numa **cadeia de confiança (Chain of Trust)**:

1. **Registo Único:** Ao iniciar, o servidor gera um par de chaves RSA-2048. Envia a chave pública ao Gestor via `POST /parque_certificado` e recebe em retorno um certificado digital X.509 assinado.
2. **Integridade de Dados:** O JSON das respostas seguras é serializado de forma determinística (`sort_keys=True`) e assinado com a chave privada do parque.
3. **Manutenção de Sessão:** Uma thread daemon envia um heartbeat a cada 180 segundos (`POST /parque`) para manter o nó ativo na rede de descoberta.
4. **Validação no Cliente:** O cliente Web interceta os envelopes seguros, extrai a chave pública do certificado e valida matematicamente se a informação foi adulterada por terceiros no trânsito da rede.

---

## 👥 Autores

Projeto desenvolvido no âmbito da unidade curricular de **Fundamentos de Sistemas Distribuídos (2025/2026)** da **Universidade do Minho**:

* **Filipa de Castro**
* **Maria Alves**
* **Bruno Sousa**

---

*Desenvolvido com foco em concorrência, segurança e redes distribuídas.*

```
Podes avançar com o *commit* e *push* para o GitHub sem qualquer receio. Excelente trabalho com o projeto! 🚀 Precisas de ajuda para mais alguma etapa da entrega?

```
