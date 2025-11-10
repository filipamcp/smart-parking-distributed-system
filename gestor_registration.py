# gestor_registration.py
"""
Módulo responsável por registar periodicamente o Parque de Estacionamento
no Gestor central fornecido pelos docentes.

O registo é renovado a cada 3 minutos, de modo a que o parque seja mantivo
ativo e visível para todos os grupos.
"""

import requests
import time
import logging
from config import MANAGER_HOST, MANAGER_PORT

# URL completa do Gestor (a partir dos dados do enunciado)
MANAGER_URL = f"http://{MANAGER_HOST}:{MANAGER_PORT}/parque"


# Intervalo de tempo entre registos sucessivos (em segundos)
REGISTER_INTERVAL = 180  # 3 minutos

def register_periodically(lot):
    """
    Função executada numa thread separada (daemon).
    É responsável por enviar periodicamente um pedido POST ao Gestor,
    contendo as informações básicas do parque: nome, IP e porta da API REST.
    """
    while True:
        # Corpo do pedido em formato JSON (conforme especificação)
        payload = {
            "nome": lot.name,
            "ip": lot.location_ip,
            "porta": lot.api_port
        }

        try:
            # Envio do pedido POST para o Gestor
            response = requests.post(MANAGER_URL, json=payload, timeout=5)

            # Verificação da resposta do servidor
            if response.status_code == 200:
                logging.info(f"[Gestor] Registo bem-sucedido → {payload}")
            else:
                logging.warning(f"[Gestor] Falha no registo → {response.status_code} {response.text}")

        except Exception as e:
            # Em caso de erro (ex: falha de ligação ou timeout)
            logging.error(f"[Gestor] Erro ao contactar o Gestor: {e}")

        # Espera 3 minutos antes de repetir o registo
        time.sleep(REGISTER_INTERVAL)

