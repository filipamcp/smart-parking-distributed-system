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

# ATENÇÃO: Importar as URLs diretamente do config.py
from config import (
    MANAGER_URL,
    MANAGER_URL_CERTIFICADO,
    REGISTER_INTERVAL,
)
from cryptography.hazmat.primitives import serialization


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

    # 2. Descodificar para 'utf-8' (para enviar no JSON)
    public_key_str = public_key_pem.decode("utf-8")

    # ===== NOVO: Tentar diferentes formatos =====
    # Alguns servidores podem ser sensíveis a whitespace extra
    public_key_str_clean = public_key_str.strip()  # Remove espaços no início/fim

    # Debug: Mostrar primeiras/últimas linhas
    lines = public_key_str_clean.split("\n")
    logging.debug(f"[GESTOR] Primeira linha: {lines[0]}")
    logging.debug(f"[GESTOR] Última linha: {lines[-1]}")
    logging.debug(f"[GESTOR] Total de linhas: {len(lines)}")
    logging.debug(f"[GESTOR] Tamanho total: {len(public_key_str_clean)} chars")
    # ============================================

    # 3. Construir payload
    payload = {
        "nome": lot.name,
        "ip": lot.location_ip,
        "porta": lot.api_port,
        "pubKey": public_key_str_clean,
    }

    try:
        # 4. Enviar pedido POST
        logging.info(f"[GESTOR] A enviar POST para {MANAGER_URL_CERTIFICADO}")

        # ===== NOVO: Headers explícitos =====
        headers = {
            "Content-Type": "application/json; charset=utf-8",
            "Accept": "text/plain, application/json",  # Aceita certificado PEM
        }

        response = requests.post(
            MANAGER_URL_CERTIFICADO,
            json=payload,
            headers=headers,  # ← Headers explícitos
            timeout=10,
        )
        # ====================================

        # 5. Processar resposta
        if response.status_code == 200:
            lot.certificate = response.text
            logging.info("[GESTOR] Certificado atualizado com sucesso (200).")

            # Debug: Mostrar início do certificado recebido
            cert_preview = (
                response.text[:100] + "..."
                if len(response.text) > 100
                else response.text
            )
            logging.debug(f"[GESTOR] Certificado recebido: {cert_preview}")

            return True

        elif response.status_code == 201:
            lot.certificate = response.text
            logging.info("[GESTOR] Novo parque registado e certificado obtido (201).")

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

            # ===== NOVO: Mostrar headers da resposta =====
            logging.debug(f"[GESTOR] Response Headers: {dict(response.headers)}")
            # ============================================

            return False

    except requests.exceptions.Timeout:
        logging.error("[GESTOR] Timeout ao contactar o Gestor.")
        return False

    except Exception as e:
        logging.error(f"[GESTOR] Erro: {e}")
        import traceback

        logging.debug(traceback.format_exc())
        return False


def register_periodically(lot):
    """
    Função executada numa thread separada (daemon).
    É responsável por enviar periodicamente um pedido POST ao Gestor,
    contendo as informações básicas do parque: nome, IP e porta da API REST.

    FASE 4: Agora faz DOIS tipos de registo:
    1. Registo inicial com certificado (/parque_certificado) - UMA VEZ
    2. Renovações periódicas simples (/parque) - A CADA 3 MINUTOS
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
        time.sleep(REGISTER_INTERVAL)  # Espera 3 minutos

        # Payload SIMPLES para renovação (SEM chave pública)
        payload = {
            "nome": lot.name,
            "ip": lot.location_ip,
            "porta": lot.api_port,
            # ← DIFERENÇA: NÃO inclui pubKey (renovação simples)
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
