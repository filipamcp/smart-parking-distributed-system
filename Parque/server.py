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

from config import HOST, PORT, BUFFER, MAX_WORKERS, API_PORT
from Parque.ParkingLot import ParkingLot
from api_rest import create_api
from gestor_registration import register_periodically


# =========================================================
# FUNÇÃO LOCAL — VERIFICAÇÃO DE CERTIFICADO E ASSINATURA
# (implementa pontos 1 e 2)
# =========================================================

def verify_certificate_and_message(mensagem: str, assinatura_cp437: str, cert_pem: str):
    # --- carregar certificado do Parque ---
    park_cert = x509.load_pem_x509_certificate(cert_pem.encode())

    now = datetime.now(timezone.utc)
    if not (
        park_cert.not_valid_before.replace(tzinfo=timezone.utc)
        <= now
        <= park_cert.not_valid_after.replace(tzinfo=timezone.utc)
    ):
        raise ValueError("Certificado do Parque fora do período de validade")

    # --- carregar certificado do Gestor (CA) ---
    with open("certs/manager_cert.pem", "rb") as f:
        manager_cert = x509.load_pem_x509_certificate(f.read())

    # Verificar assinatura do certificado do Parque
    manager_cert.public_key().verify(
        signature=park_cert.signature,
        data=park_cert.tbs_certificate_bytes,
        padding=padding.PKCS1v15(),
        algorithm=hashes.SHA256(),
    )

    # --- verificar assinatura da mensagem ---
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
# PROTOCOLO LEGADO (sensores antigos)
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
        except ValueError:
            return "ERROR BAD_ID"

        st = st.upper()
        if st not in ("FREE", "OCCUPIED"):
            return "ERROR BAD_STATE"

        ok = lot.state.update_status(sid, st)
        return "ACK_STATUS OK" if ok else "ERROR INVALID_ID"

    elif msg == "INFO":
        return lot.info().replace("\n", " | ")

    else:
        return "ERROR UNKNOWN_CMD"


# =========================================================
# HANDLER DE MENSAGENS SEGURAS
# =========================================================

def handle_secure_message(data: dict, lot: ParkingLot) -> str:
    try:
        verify_certificate_and_message(
            mensagem=data["mensagem"],
            assinatura_cp437=data["assinatura"],
            cert_pem=data["certificado"],
        )
        logging.info("[SECURITY] Mensagem verificada com sucesso.")
        return "ACK SECURE_OK"

    except Exception as e:
        logging.warning(f"[SECURITY] Falha: {e}")
        return "ERROR INVALID_SIGNATURE"


# =========================================================
# HANDLER TCP (ThreadPoolExecutor)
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

                    if msg.strip().upper() == "BYE":
                        conn.shutdown(socket.SHUT_RDWR)
                        return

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
        logging.info(f"[-] Ligação terminada com {addr}")


# =========================================================
# MAIN
# =========================================================

def main():
    logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")

    lot = ParkingLot(
        name="Parque do Campus de Azurem",
        latitude=41.45043889,
        longitude=-8.29391111,
        base_rate=2.00,
        hourly_rate=1.00,
        max_rate=24.00,
    )

    lot.location_ip = HOST
    lot.api_port = API_PORT

    app_flask = create_api(lot)
    Thread(target=app_flask.run, kwargs={"host": HOST, "port": API_PORT}, daemon=True).start()

    Thread(target=register_periodically, args=(lot,), daemon=True).start()

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((HOST, PORT))
        server.listen()

        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            try:
                while True:
                    conn, addr = server.accept()
                    executor.submit(handle_space, conn, addr, lot)
            except KeyboardInterrupt:
                logging.info("[SERVIDOR] Interrompido pelo utilizador.")


if __name__ == "__main__":
    main()