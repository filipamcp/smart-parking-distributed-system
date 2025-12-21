import threading
import logging
import socket
import json
import os
import time
from Lugar.ParkingSpace import ParkingSpace
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding

# Importação centralizada do config
from config import HOST, PORT, PARK_CERT_PATH, PARK_PRIVATE_KEY_PATH

# Configurações do Servidor vindas do config
SERVER_HOST = HOST
SERVER_PORT = PORT


def load_private_key():
    """Carrega a chave privada RSA."""
    try:
        with open(PARK_PRIVATE_KEY_PATH, "rb") as f:
            return serialization.load_pem_private_key(f.read(), password=None)
    except FileNotFoundError:
        logging.critical(
            f"ERRO: Chave privada não encontrada em {PARK_PRIVATE_KEY_PATH}."
        )
        return None


def obter_id_do_servidor(sensor_index):
    """Pede um ID ao servidor via protocolo legado."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(10.0)
            s.connect((SERVER_HOST, SERVER_PORT))
            s.sendall(b"REQ_ID\n")
            resposta = s.recv(1024).decode().strip()
            if resposta.startswith("ACK_ID"):
                sid = int(resposta.split()[1])
                logging.info(f"Sensor {sensor_index} registado com ID: {sid}")
                return sid
    except socket.timeout:
        logging.error(f" Timeout ao obter ID para sensor {sensor_index}")
    except Exception as e:
        logging.error(f" Erro ao obter ID para sensor {sensor_index}: {e}")
    return None


def send_secure_update(sensor: ParkingSpace, private_key, sid):
    """Envia o estado atual do sensor (com ou sem assinatura)."""
    estado_texto = "FREE" if sensor.state == "FREE" else "OCCUPIED"
    mensagem = f"STATUS {sid} {estado_texto}"

    # ===== VERIFICAR SE EXISTE CERTIFICADO =====
    try:
        with open(PARK_CERT_PATH, "r") as f:
            cert_pem = f.read()
        has_certificate = True
    except FileNotFoundError:
        has_certificate = False

    # ===== MODO DESENVOLVIMENTO (SEM CERTIFICADO) =====
    if not has_certificate:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(10.0)
                s.connect((SERVER_HOST, SERVER_PORT))
                s.sendall((mensagem + "\n").encode("utf-8"))
                res = s.recv(1024)
                if res:
                    response = res.decode().strip()
                    if "OK" in response:
                        logging.info(f"[{sid}]  {response}")
                    else:
                        logging.warning(f"[{sid}]  {response}")
        except socket.timeout:
            logging.error(f"[{sid}] Timeout ao comunicar com servidor")
        except Exception as e:
            logging.error(f"[{sid}] Erro: {e}")
        return

    # ===== MODO PRODUÇÃO (COM CERTIFICADO) =====
    try:
        # Assinatura RSA-PSS
        assinatura_bytes = private_key.sign(
            mensagem.encode("utf-8"),
            padding.PSS(
                mgf=padding.MGF1(hashes.SHA256()),
                salt_length=padding.PSS.MAX_LENGTH,
            ),
            hashes.SHA256(),
        )

        # Construir payload JSON
        payload = {
            "mensagem": mensagem,
            "assinatura": assinatura_bytes.decode("cp437"),
            "certificado": cert_pem,
        }

        # Enviar via TCP
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(10.0)
            s.connect((SERVER_HOST, SERVER_PORT))
            s.sendall((json.dumps(payload) + "\n").encode("utf-8"))
            res = s.recv(1024)
            if res:
                logging.info(f"[{sid}] Servidor: {res.decode().strip()}")

    except socket.timeout:
        logging.error(f"[{sid}] Timeout ao enviar atualização segura")
    except Exception as e:
        logging.error(f"[{sid}] Erro no envio seguro: {e}")


def main():
    logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")
    key = load_private_key()
    if not key:
        return

    NUM_SPACES = 30
    sensors = [ParkingSpace() for _ in range(NUM_SPACES)]

    # PASSO 1: Obter IDs Reais apenas UMA VEZ para todos os sensores
    sensor_map = {}  # Dicionário para guardar {index_da_lista: id_real_do_servidor}
    for i in range(NUM_SPACES):
        sid = obter_id_do_servidor(i)
        if sid is not None:
            sensor_map[i] = sid
        time.sleep(0.1)  # Pequena pausa para não sobrecarregar o socket

    logging.info("Simulação dinâmica iniciada. Prima Ctrl+C para parar.")

    # PASSO 2: Loop contínuo de simulação
    try:
        while True:
            threads = []
            for i in range(NUM_SPACES):
                # Se o sensor ainda não tem ID (falhou no arranque), tenta obter
                if i not in sensor_map:
                    sensor_map[i] = obter_id_do_servidor(i)
                    continue

                # O sensor decide se muda de estado
                if sensors[i].decide_state_change():
                    t = threading.Thread(
                        target=send_secure_update, args=(sensors[i], key, sensor_map[i])
                    )
                    t.start()
                    threads.append(t)

            for t in threads:
                t.join()

            # Espera 10 segundos antes da próxima verificação de estado
            time.sleep(10)
    except KeyboardInterrupt:
        logging.info("Simulação interrompida.")


if __name__ == "__main__":
    main()
