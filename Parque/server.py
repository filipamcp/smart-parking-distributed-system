import socket
import logging
import json
from concurrent.futures import ThreadPoolExecutor
from threading import Thread
from datetime import datetime, timezone

from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.exceptions import InvalidSignature

from config import HOST, PORT, BUFFER, MAX_WORKERS, API_PORT, MANAGER_CERT_PATH
from Parque.ParkingLot import ParkingLot
from api_rest import create_api
from gestor_registration import register_periodically

# =========================================================
# VERIFICAÇÃO DE SEGURANÇA
# =========================================================


def verify_certificate_and_message(mensagem: str, assinatura_cp437: str, cert_pem: str):
    park_cert = x509.load_pem_x509_certificate(cert_pem.encode())

    # Correção para avisos de depreciação usando UTC
    now = datetime.now(timezone.utc)

    not_before = park_cert.not_valid_before.replace(tzinfo=timezone.utc)
    not_after = park_cert.not_valid_after.replace(tzinfo=timezone.utc)

    if not (not_before <= now <= not_after):
        raise ValueError("Certificado do Parque fora do período de validade")

    # Carregar CA do Gestor
    with open(MANAGER_CERT_PATH, "rb") as f:
        manager_cert = x509.load_pem_x509_certificate(f.read())

    # 1. Validar que o Gestor assinou o certificado do Parque
    manager_cert.public_key().verify(
        signature=park_cert.signature,
        data=park_cert.tbs_certificate_bytes,
        padding=padding.PKCS1v15(),
        algorithm=hashes.SHA256(),
    )

    # 2. Validar que o Parque assinou a mensagem
    assinatura_bytes = assinatura_cp437.encode("cp437")
    public_key_parque = park_cert.public_key()

    public_key_parque.verify(
        signature=assinatura_bytes,
        data=mensagem.encode("utf-8"),
        padding=padding.PSS(
            mgf=padding.MGF1(hashes.SHA256()),
            salt_length=padding.PSS.MAX_LENGTH,
        ),
        algorithm=hashes.SHA256(),
    )


# =========================================================
# PROCESSAMENTO DE MENSAGENS
# =========================================================


def process_message(msg: str, lot: ParkingLot) -> str:
    msg = msg.strip()
    if msg == "REQ_ID":
        sid = lot.state.atribuicao_id()
        return f"ACK_ID {sid}"
    elif msg.startswith("STATUS"):
        parts = msg.split()
        if len(parts) != 3:
            return "ERROR BAD_FORMAT"
        _, sid_str, st = parts
        try:
            sid = int(sid_str)
            ok = lot.state.update_status(sid, st.upper())
            return "ACK_STATUS OK" if ok else "ERROR INVALID_ID"
        except ValueError:
            return "ERROR BAD_ID"
    return "ERROR UNKNOWN_CMD"


def handle_secure_message(data: dict, lot: ParkingLot) -> str:
    """
    Processa mensagem segura (com assinatura).
    MODO DEV: Se não houver certificado, processa sem validação.
    MODO PRODUÇÃO: Valida certificado e assinatura.
    """
    try:
        # Verificar se tem campo 'mensagem'
        if "mensagem" not in data:
            logging.error("[SECURITY] Payload inválido: falta 'mensagem'")
            return "ERROR BAD_FORMAT"

        mensagem = data["mensagem"]

        # ===== MODO DESENVOLVIMENTO (SEM CERTIFICADO) =====
        if not lot.certificate:
            logging.info(f"[SECURITY] DEV Mode: {mensagem}")
            reply_status = process_message(mensagem, lot)
            return f"ACK DEV_MODE | {reply_status}"

        # ===== MODO PRODUÇÃO (COM CERTIFICADO) =====
        assinatura = data.get("assinatura", "")
        certificado = data.get("certificado", "")

        if not assinatura or not certificado:
            logging.error("[SECURITY] Falta assinatura ou certificado no payload")
            return "ERROR MISSING_CREDENTIALS"

        # Validar certificado e assinatura
        verify_certificate_and_message(mensagem, assinatura, certificado)

        # Executar comando
        reply_status = process_message(mensagem, lot)
        logging.info(f"[SECURITY] Mensagem validada: {mensagem}")
        return f"ACK SECURE_OK | {reply_status}"

    except Exception as e:
        logging.error(f"[SECURITY] Erro na validação: {type(e).__name__} - {str(e)}")
        return "ERROR INVALID_SIGNATURE"


# =========================================================
# HANDLER TCP E MAIN
# =========================================================


def handle_space(conn, addr, lot: ParkingLot):
    logging.info(f"[+] Ligação estabelecida com {addr}")
    buffer = ""
    try:
        with conn:
            while True:
                data = conn.recv(BUFFER)
                if not data:
                    break
                buffer += data.decode()
                while "\n" in buffer:
                    msg, buffer = buffer.split("\n", 1)
                    if not msg.strip():
                        continue
                    try:
                        data_json = json.loads(msg)
                        reply = handle_secure_message(data_json, lot)
                    except json.JSONDecodeError:
                        reply = process_message(msg, lot)
                    conn.sendall((reply + "\n").encode())
    except Exception as e:
        logging.error(f"Erro com {addr}: {e}")
    finally:
        conn.close()


def main():
    logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")
    lot = ParkingLot("Parque do Campus de Azurem", 41.4504, -8.2939, 2.0, 1.0, 24.0)
    lot.location_ip, lot.api_port = HOST, API_PORT
    Thread(
        target=create_api(lot).run, kwargs={"host": HOST, "port": API_PORT}, daemon=True
    ).start()
    Thread(target=register_periodically, args=(lot,), daemon=True).start()

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((HOST, PORT))
        server.listen()
        logging.info(f"Servidor TCP ativo em {HOST}:{PORT}")
        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            while True:
                conn, addr = server.accept()
                executor.submit(handle_space, conn, addr, lot)


if __name__ == "__main__":
    main()
