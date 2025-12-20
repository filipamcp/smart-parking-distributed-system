# gestor_registration.py
import requests
import time
import logging
import os
from cryptography.hazmat.primitives import serialization
from config import (
    MANAGER_URL,
    MANAGER_URL_CERTIFICADO,
    REGISTER_INTERVAL,
    PARK_CERT_PATH,  # Importa o caminho centralizado
)


def register_with_certificate_once(lot):
    logging.info("[GESTOR] A iniciar registo seguro com certificado...")

    public_key_pem = lot.public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    public_key_str = public_key_pem.decode("utf-8")

    payload = {
        "nome": lot.name,
        "ip": lot.location_ip,
        "porta": lot.api_port,
        "pubKey": public_key_str,
    }

    try:
        headers = {"Content-Type": "application/json"}
        response = requests.post(
            MANAGER_URL_CERTIFICADO, json=payload, headers=headers, timeout=10
        )

        if response.status_code in [200, 201]:
            lot.certificate = response.text

            # --- NOVO: GRAVAR CERTIFICADO NO DISCO ---
            try:
                with open(PARK_CERT_PATH, "w") as f:
                    f.write(response.text)
                logging.info(f"[GESTOR] Certificado gravado em: {PARK_CERT_PATH}")
            except Exception as e:
                logging.error(f"[GESTOR] Erro ao gravar certificado no disco: {e}")

            return True
        else:
            logging.error(
                f"[GESTOR] Falha no registo certificado: {response.status_code}"
            )
            return False

    except Exception as e:
        logging.error(f"[GESTOR] Erro inesperado no registo: {e}")
        return False


def register_periodically(lot):
    """
    Função executada numa thread separada (daemon).
    Lida com o registo inicial (certificado) e a renovação periódica (heartbeat).
    """

    # FASE 1: REGISTO INICIAL COM CERTIFICADO

    max_tentativas = 3
    tentativa = 0

    while tentativa < max_tentativas:
        tentativa += 1
        logging.info(
            f"[GESTOR] Tentativa {tentativa}/{max_tentativas} de registo certificado..."
        )

        if register_with_certificate_once(lot):
            logging.info("[GESTOR] Parque certificado e pronto para operação segura!")
            break  # ← SAI do loop de tentativas (sucesso)
        else:
            if tentativa < max_tentativas:
                logging.warning(
                    f"[GESTOR] A aguardar 10 segundos antes da próxima tentativa..."
                )
                time.sleep(10)
            else:
                logging.critical(
                    "[GESTOR] FALHA CRÍTICA: Não foi possível obter certificado!"
                )
                logging.critical("[GESTOR] O parque vai operar SEM endpoints seguros.")

    # FASE 2: RENOVAÇÕES PERIÓDICAS (HEARTBEAT)

    while True:
        time.sleep(REGISTER_INTERVAL)  # Espera o intervalo definido (ex: 3 minutos)

        # Payload SIMPLES para renovação (SEM chave pública)
        payload = {
            "nome": lot.name,
            "ip": lot.location_ip,
            "porta": lot.api_port,
            # NÃO inclui 'pubKey'
        }

        try:
            # Renovação no endpoint NORMAL /parque (não /parque_certificado)
            response = requests.post(MANAGER_URL, json=payload, timeout=5)

            if response.status_code == 200:
                logging.info(f"[GESTOR] Heartbeat renovado → {payload}")
            else:
                logging.warning(
                    f"[GESTOR] Falha na renovação → {response.status_code} {response.text}"
                )

        except Exception as e:
            logging.error(f"[GESTOR] Erro no heartbeat: {e}")
