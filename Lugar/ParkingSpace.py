import socket
import random
import time
import logging
from datetime import datetime
from config import HOST, PORT, BUFFER, INTERVAL  # Importa constantes de configuração

## Probabilidades de Mudança de Estado


def get_probabilities():
    """
    Define PO (Probabilidade de Ocupar) e PL (Probabilidade de Libertar)
    dinamicamente conforme a hora do dia, simulando o tráfego real.
    """
    hour = datetime.now().hour
    # Horário de ponta matinal: Alta PO, Baixa PL
    if 7 <= hour < 10:
        PO, PL = 0.7, 0.2
    # Hora de almoço: PO e PL equilibradas
    elif 12 <= hour < 14:
        PO, PL = 0.5, 0.5
    # Horário de ponta vespertino: Alta PO
    elif 17 <= hour < 19:
        PO, PL = 0.6, 0.3
    # Noite/Madrugada: Baixa PO, Alta PL (vagas a ficarem livres)
    elif 20 <= hour or hour < 6:
        PO, PL = 0.1, 0.8
    # Horas normais
    else:
        PO, PL = 0.3, 0.4
    return PO, PL


## Classe ParkingSpace


class ParkingSpace:
    """Simula um sensor de lugar de estacionamento que comunica com o Servidor do Parque via TCP."""

    def __init__(self):
        self.id = None
        self.state = "FREE"  # O estado inicial é sempre livre
        self.conn = None  # O socket TCP é inicializado a None

    def connect(self):
        """
        Estabelece a ligação TCP com o Servidor do Parque e solicita um ID único.
        """
        # Cria um socket TCP (AF_INET para IPv4, SOCK_STREAM para TCP)
        self.conn = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.conn.connect((HOST, PORT))
        logging.info("Ligação estabelecida com o Parque.")

        self.conn.sendall(b"REQ_ID\n")  # Envia o comando para pedir ID ao servidor
        reply = (
            self.conn.recv(BUFFER).decode().strip()
        )  # Espera a resposta (ACK_ID <id>)

        if reply.startswith("ACK_ID"):
            _, sid = reply.split()
            self.id = int(sid)
            logging.info(f"[{self.id}] ID atribuído pelo Parque.")
        else:
            raise ConnectionError(f"Erro ao obter ID: {reply}")

    def decide_state_change(self):
        """
        Usa as probabilidades dinâmicas (PO e PL) para decidir se o estado do lugar muda.
        """
        PO, PL = get_probabilities()

        # Se estiver livre, tenta ocupar com probabilidade PO
        if self.state == "FREE":
            if random.random() < PO:
                self.state = "OCCUPIED"
                return True
        # Se estiver ocupado, tenta libertar com probabilidade PL
        elif self.state == "OCCUPIED":
            if random.random() < PL:
                self.state = "FREE"
                return True
        return False

    def send_status(self):
        """
        Envia o estado atual (FREE ou OCCUPIED) ao Servidor do Parque.
        """
        msg = f"STATUS {self.id} {self.state}\n"
        try:
            self.conn.sendall(msg.encode())  # Envia a mensagem codificada
            reply = (
                self.conn.recv(BUFFER).decode().strip()
            )  # Recebe a confirmação (ACK_STATUS OK)
            logging.info(f"[{self.id}] Estado: {self.state} → {reply}")
        # Trata erros comuns de desconexão da rede (ex: servidor fechou a ligação)
        except (BrokenPipeError, ConnectionResetError):
            logging.warning(f"[{self.id}] Ligação encerrada pelo servidor.")
        except Exception as e:
            logging.error(f"[{self.id}] Erro ao enviar estado: {e}")

    def run(self):
        """
        O ciclo principal que simula o funcionamento contínuo do sensor.
        """
        # Garante que o sensor está ligado e tem um ID
        if not self.conn:
            self.connect()

        try:
            while True:
                # 1. Tenta mudar o estado
                changed = self.decide_state_change()

                # 2. Se mudou, envia o novo estado ao servidor
                if changed:
                    self.send_status()

                # O loop corre indefinidamente, simulando a operação 24/7.

                # Espera o intervalo de tempo configurado antes da próxima verificação
                time.sleep(INTERVAL)

        except KeyboardInterrupt:
            # Captura a interrupção manual (Ctrl+C) para um encerramento limpo
            logging.info(f"[{self.id}] Sensor desligado manualmente.")
        finally:
            # Lógica de encerramento para fechar a ligação
            try:
                if self.conn:
                    logging.info(f"[{self.id}] A encerrar ligação (BYE).")
                    # Envia o comando BYE antes de fechar o socket
                    self.conn.sendall(b"BYE\n")
                    # Encerra o socket para leitura e escrita
                    self.conn.shutdown(socket.SHUT_RDWR)
            except OSError:
                # Ignora se o socket já estiver fechado
                pass

            if self.conn:
                self.conn.close()
            logging.info(f"[{self.id}] Ligação encerrada.")
