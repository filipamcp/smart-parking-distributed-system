import socket
import random
import time
import logging
from datetime import datetime
from config import HOST, PORT, BUFFER, INTERVAL


def get_probabilities():
    """Define PO e PL dinamicamente conforme a hora do dia."""
    hour = datetime.now().hour
    if 7 <= hour < 10:
        PO, PL = 0.7, 0.2
    elif 12 <= hour < 14:
        PO, PL = 0.5, 0.5
    elif 17 <= hour < 19:
        PO, PL = 0.6, 0.3
    elif 20 <= hour or hour < 6:
        PO, PL = 0.1, 0.8
    else:
        PO, PL = 0.3, 0.4
    return PO, PL


class ParkingSpace:
    """Simula um lugar de estacionamento que comunica com o Parque via TCP."""

    def __init__(self):
        self.id = None
        self.state = "FREE"
        self.conn = None  # socket TCP ainda não ligado

    def connect(self):
        """Liga-se ao servidor do Parque e pede um ID único."""
        self.conn = socket.socket(socket.AF_INET, socket.SOCK_STREAM)  # cria socket TCP
        self.conn.connect((HOST, PORT))
        logging.info("Ligação estabelecida com o Parque.")
        self.conn.sendall(b"REQ_ID\n")  # pede ID ao servidor
        reply = self.conn.recv(BUFFER).decode().strip()  # ACK_ID
        if reply.startswith("ACK_ID"):
            _, sid = reply.split()
            self.id = int(sid)
            logging.info(f"[{self.id}] ID atribuído pelo Parque.")
        else:
            raise ConnectionError(f"Erro ao obter ID: {reply}")

    def decide_state_change(self):
        """Decide se o estado muda, com base nas probabilidades PO e PL (relógio)."""
        PO, PL = get_probabilities()
        if self.state == "FREE":
            if random.random() < PO:
                self.state = "OCCUPIED"
                return True
        elif self.state == "OCCUPIED":
            if random.random() < PL:
                self.state = "FREE"
                return True
        return False

    def send_status(self):
        """Envia o estado atual ao Parque."""
        msg = f"STATUS {self.id} {self.state}\n"
        try:  # erros de rede
            self.conn.sendall(msg.encode())  # envia ao servidor
            reply = self.conn.recv(BUFFER).decode().strip()  # recebe resposta
            logging.info(f"[{self.id}] Estado: {self.state} → {reply}")
        except (BrokenPipeError, ConnectionResetError):
            logging.warning(f"[{self.id}] Ligação encerrada pelo servidor.")
        except Exception as e:
            logging.error(f"[{self.id}] Erro ao enviar estado: {e}")

    def run(self):
        """Simula o funcionamento contínuo do sensor."""
        if not self.conn:
            self.connect()  # liga ao servidor se ainda não estiver ligado
        try:
            # Linha 'start = time.time()' REMOVIDA
            while True:
                changed = self.decide_state_change()
                if changed:
                    self.send_status()

                # O bloco 'if time.time() - start > 60:' FOI REMOVIDO
                # O loop agora corre indefinidamente.

                time.sleep(INTERVAL)  # espera 5 segundos (ou o valor de INTERVAL)

        except KeyboardInterrupt:
            logging.info(f"[{self.id}] Sensor desligado manualmente.")
        finally:
            # Nova lógica de encerramento para garantir que o 'BYE' é enviado
            try:
                if self.conn:
                    logging.info(f"[{self.id}] A encerrar ligação (BYE).")
                    self.conn.sendall(b"BYE\n")
                    self.conn.shutdown(socket.SHUT_RDWR)
            except OSError:
                # O socket já pode ter sido fechado pelo servidor ou falhou
                pass

            if self.conn:
                self.conn.close()
            logging.info(f"[{self.id}] Ligação encerrada.")
