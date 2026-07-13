# gestor_registration.py
import requests
import time
import logging
import os
from cryptography.hazmat.primitives import serialization
from cryptography import x509
from datetime import datetime, timezone, timedelta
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


def check_certificate_expiry(lot):
    """
    Verifica se o certificado está a expirar em menos de 6 horas.

    Returns:
        True: Se precisa renovar (sem certificado OU expira em < 6h)
        False: Se certificado ainda é válido por mais de 6h
    """
    # Se não tem certificado, precisa obter um
    if not lot.certificate:
        logging.warning("[GESTOR] Sem certificado. Renovação necessária.")
        return True

    try:
        # Carregar o certificado atual
        cert = x509.load_pem_x509_certificate(lot.certificate.encode())

        # Obter data/hora atual em UTC
        now = datetime.now(timezone.utc)

        # Obter data de expiração do certificado
        expires_at = cert.not_valid_after.replace(tzinfo=timezone.utc)

        # Calcular quanto tempo falta até expirar
        time_until_expiry = expires_at - now

        # Se faltam menos de 6 horas, renovar
        if time_until_expiry < timedelta(hours=6):
            logging.warning(
                f"[GESTOR]  Certificado expira em {time_until_expiry}. "
                f"A agendar renovação..."
            )
            return True

        # Certificado ainda válido
        logging.info(
            f"[GESTOR] ✓ Certificado válido por mais "
            f"{time_until_expiry.days} dias, {time_until_expiry.seconds // 3600} horas"
        )
        return False

    except Exception as e:
        logging.error(f"[GESTOR] Erro ao verificar certificado: {e}")
        # Em caso de erro, melhor renovar para garantir
        return True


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
            break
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

    # FASE 2: RENOVAÇÕES PERIÓDICAS (HEARTBEAT + CERTIFICADO)
    while True:
        time.sleep(REGISTER_INTERVAL)  # 180 segundos = 3 minutos

        # ========== NOVO: VERIFICAR E RENOVAR CERTIFICADO ==========
        if check_certificate_expiry(lot):
            logging.info("[GESTOR] A iniciar renovação de certificado...")

            if register_with_certificate_once(lot):
                logging.info("[GESTOR] Certificado renovado com sucesso!")
            else:
                logging.error("[GESTOR] FALHA na renovação do certificado!")
                logging.error("[GESTOR] Próxima tentativa em 3 minutos...")
        # ===========================================================

        # Heartbeat normal (mantém registo ativo no Gestor)
        payload = {
            "nome": lot.name,
            "ip": lot.location_ip,
            "porta": lot.api_port,
            # Nota: NÃO inclui 'pubKey' porque não é renovação de certificado
        }

        try:
            response = requests.post(MANAGER_URL, json=payload, timeout=5)

            if response.status_code == 200:
                logging.info(f"[GESTOR] Heartbeat OK")
            else:
                logging.warning(
                    f"[GESTOR] Heartbeat falhou → {response.status_code}"
                )

        except Exception as e:
            logging.error(f"[GESTOR] Erro no heartbeat: {e}")