# gestor_registration.py

import requests
import time
import logging
import json
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

# ATENÇÃO: Importar as URLs diretamente do config.py
from config import (
    MANAGER_URL,
    MANAGER_URL_CERTIFICADO,
    REGISTER_INTERVAL,
)


def register_with_certificate_once(lot):
    """
    FASE 4: Regista o parque no Gestor e obtém o certificado digital.
    Esta função deve ser chamada UMA VEZ no início, antes do loop periódico.
    """
    logging.info("[GESTOR] A iniciar registo seguro com certificado...")

    # 1. Serializar chave pública para formato PEM
    public_key_pem = lot.public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )

    # 2. Descodificar para 'utf-8' e limpar
    public_key_str = public_key_pem.decode("utf-8")

    # --- SIMPLIFICAÇÃO / MELHORIA DE ROBUSTEZ NA LIMPEZA DA CHAVE ---
    START_DELIMITER = "-----BEGIN PUBLIC KEY-----"
    END_DELIMITER = "-----END PUBLIC KEY-----"

    public_key_base64 = public_key_str.replace(START_DELIMITER, "")
    public_key_base64 = public_key_base64.replace(END_DELIMITER, "")
    public_key_base64 = public_key_base64.replace("\n", "").strip()
    # ------------------------------------------------------------------

    # Debug: Mostrar chave limpa
    logging.debug(f"[GESTOR] Chave pública (Base64) Limpa: {public_key_base64[:50]}...")
    logging.debug(f"[GESTOR] Tamanho final: {len(public_key_base64)} chars")
    # ============================================

    ## 3. Construir payload
    payload = {
        "nome": lot.name,
        "ip": lot.location_ip,
        "porta": lot.api_port,
        "pubKey": public_key_base64,
    }

    logging.info(f"[GESTOR] Payload (dados a enviar): {payload}")
    # -----------------------------

    try:
        # 4. Enviar pedido POST
        logging.info(f"[GESTOR] A enviar POST para {MANAGER_URL_CERTIFICADO}")

        # Configurar headers para JSON
        headers = {
            "Content-Type": "application/json",
            "Accept": "text/plain, application/json",
        }

        response = requests.post(
            MANAGER_URL_CERTIFICADO,
            json=payload,
            headers=headers,
            timeout=10,
        )

        # 5. Processar resposta
        if response.status_code in [200, 201]:
            lot.certificate = response.text
            if response.status_code == 200:
                logging.info("[GESTOR] Certificado atualizado com sucesso (200).")
            else:
                logging.info(
                    "[GESTOR] Novo parque registado e certificado obtido (201)."
                )

            # Debug: Mostrar início do certificado recebido
            cert_preview = (
                response.text[:100] + "..."
                if len(response.text) > 100
                else response.text
            )
            logging.debug(f"[GESTOR] Certificado recebido: {cert_preview}")

            return True

        else:
            logging.error(
                f"[GESTOR] Falha no registo certificado → {response.status_code}"
            )
            logging.error(
                f"[GESTOR] Resposta (primeiros 500 chars): {response.text[:500]}"
            )

            # NOVO: Mostrar headers da resposta
            logging.debug(f"[GESTOR] Response Headers: {dict(response.headers)}")

            return False

    except requests.exceptions.Timeout:
        logging.error("[GESTOR] Timeout ao contactar o Gestor.")
        return False

    except Exception as e:
        logging.error(f"[GESTOR] Erro inesperado: {e}")
        import traceback

        logging.debug(traceback.format_exc())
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
