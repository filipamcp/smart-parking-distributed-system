import threading
import logging
from Lugar.ParkingSpace import ParkingSpace
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding
import socket
import json
import os

SERVER_HOST = "127.0.0.1"
SERVER_PORT = 9000

# --- Caminhos corretos quando executado com: python -m Lugar.client
PROJECT_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..")
)

CERT_PATH = os.path.join(PROJECT_ROOT, "certs", "park_cert.pem")
PRIVATE_KEY_PATH = os.path.join(PROJECT_ROOT, "certs", "park_private_key.pem")

# Carregar chave privada UMA vez
with open(PRIVATE_KEY_PATH, "rb") as f:
    PRIVATE_KEY = serialization.load_pem_private_key(f.read(), password=None)


def send_to_server(payload: dict):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.connect((SERVER_HOST, SERVER_PORT))
        s.sendall((json.dumps(payload) + "\n").encode("utf-8"))


def sensor_task(sensor: ParkingSpace):
    estado = sensor.run_once()
    mensagem = f"Estado do lugar: {estado}"

    assinatura = PRIVATE_KEY.sign(
        mensagem.encode("utf-8"),
        padding.PSS(
            mgf=padding.MGF1(hashes.SHA256()),
            salt_length=padding.PSS.MAX_LENGTH,
        ),
        hashes.SHA256(),
    )

    with open(CERT_PATH, "r") as f:
        cert_pem = f.read()

    payload = {
        "mensagem": mensagem,
        "assinatura": assinatura.decode("cp437"),
        "certificado": cert_pem,
    }

    send_to_server(payload)


def main():
    logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")

    NUM_SPACES = 30
    sensors = [ParkingSpace() for _ in range(NUM_SPACES)]
    threads = []

    for sensor in sensors:
        t = threading.Thread(target=sensor_task, args=(sensor,))
        t.start()
        threads.append(t)

    logging.info(f"{NUM_SPACES} sensores iniciados e a enviar dados para o servidor.")

    for t in threads:
        t.join()

    logging.info("Cliente encerrado com sucesso.")


if __name__ == "__main__":
    main()