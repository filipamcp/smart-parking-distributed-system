import socket
import logging
from concurrent.futures import ThreadPoolExecutor
from threading import Thread  # Necessária para correr threads
from config import HOST, PORT, BUFFER, MAX_WORKERS, API_PORT
from Parque.ParkingLot import ParkingLot
from api_rest import create_api
from gestor_registration import register_periodically


def process_message(msg: str, lot: ParkingLot) -> str:
    """
    Processa uma mensagem de comando recebida de um sensor ou cliente TCP.
    Suporta REQ_ID, STATUS e INFO.
    """
    msg = msg.strip()

    if msg == "REQ_ID":
        # 1. Atribui um novo ID de vaga e inicializa o seu estado
        sid = lot.state.atribuicao_id()
        logging.info(f"[SENSOR] Nova atribuição de ID: {sid}")
        return f"ACK_ID {sid}"

    elif msg.startswith("STATUS"):  # STATUS <id> <FREE||OCCUPIED>
        parts = msg.split()
        if len(parts) != 3:
            return "ERROR BAD_FORMAT"

        _, sid_str, st = parts

        # Validação e conversão do ID
        try:
            sid = int(sid_str)
        except ValueError:
            return "ERROR BAD_ID"

        # Validação do estado
        st = st.upper()
        if st not in ("FREE", "OCCUPIED"):
            return "ERROR BAD_STATE"

        # 2. Atualiza o estado na estrutura de dados do parque
        ok = lot.state.update_status(sid, st)

        if ok:
            logging.debug(f"[SENSOR {sid}] Estado atualizado para {st}")
            return "ACK_STATUS OK"
        else:
            logging.warning(f"[SENSOR {sid}] Tentativa de atualização de ID inválido.")
            return "ERROR INVALID_ID"

    elif msg == "INFO":
        # Devolve o resumo do parque (substitui newlines por barras para uma linha)
        return lot.info().replace("\n", " | ")

    else:
        # Comando não reconhecido
        return "ERROR UNKNOWN_CMD"


def handle_space(conn, addr, lot: ParkingLot):
    """
    Função dedicada ao tratamento de cada nova ligação TCP (um sensor/cliente).
    Corre numa thread separada (ou worker do ThreadPoolExecutor).
    """
    logging.info(f"[+] Ligação estabelecida com {addr}")
    buffer = ""  # Buffer para guardar dados incompletos
    try:
        with conn:
            while True:
                data = conn.recv(BUFFER)
                if not data:
                    logging.info(f"[{addr}] Cliente fechou ligação.")
                    break

                buffer += data.decode()  # Adiciona dados ao buffer

                # Processa todas as mensagens completas no buffer
                while "\n" in buffer:
                    msg, buffer = buffer.split("\n", 1)
                    if not msg.strip():
                        continue

                    # Comando de fecho aplicacional
                    if msg.strip().upper() == "BYE":
                        logging.info(f"[{addr}] Cliente terminou sessão com BYE.")
                        # Tenta um fecho mais limpo (shutdown)
                        conn.shutdown(socket.SHUT_RDWR)
                        return

                    # Processa o comando e envia a resposta
                    reply = process_message(msg, lot)
                    conn.sendall((reply + "\n").encode())

    except Exception as e:
        # Registo de erros de rede ou processamento
        logging.error(f"Erro com {addr}: {e}")
    finally:
        conn.close()
        logging.info(f"[-] Ligação terminada com {addr}")


def main():
    """Função principal que inicializa o Parque e os três serviços (TCP, API, Heartbeat)."""
    # Configuração básica do log
    logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")

    # 1. Inicializa o objeto Parking Lot (o estado do parque e chaves de segurança)
    lot = ParkingLot(
        name="Parque do Campus de Azurem",
        latitude=41.45043889,
        longitude=-8.29391111,
        base_rate=2.00,
        hourly_rate=1.00,
        max_rate=24.00,
    )

    # Configurações de registo
    lot.location_ip = HOST
    lot.api_port = API_PORT

    logging.info("Servidor de Estacionamento a iniciar...")
    logging.info(lot.info())

    # --- 2. INICIAR A API REST (HTTP) ---

    # Cria a aplicação Flask, passando o objeto 'lot' para acesso ao estado
    app_flask = create_api(lot)

    # Inicia a API numa thread separada para não bloquear o servidor TCP
    api_thread = Thread(
        target=app_flask.run,
        kwargs={
            "host": HOST,
            "port": API_PORT,
        },  # Usa configurações de API do config.py
        daemon=True,
    )
    api_thread.start()
    logging.info(f"API REST a correr em http://{HOST}:{API_PORT}")

    # --- 3. INICIAR A THREAD DE HEARTBEAT (REGISTO NO GESTOR) ---

    # Inicia a rotina de registo periódico e espera pela atribuição do certificado
    heartbeat_thread = Thread(
        target=register_periodically,
        args=(lot,),  # Passa a instância do parque para a função
        daemon=True,
    )
    heartbeat_thread.start()
    logging.info("[Gestor] Thread de Heartbeat iniciada (a cada 3 minutos).")

    # --- 4. INICIAR O SERVIDOR TCP (PARA SENSORES) ---
    logging.info("Servidor TCP (para sensores) a iniciar...")

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        # Permite reutilizar a porta imediatamente após o fecho
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

        # Liga o socket ao endereço e porta definidos no config.py
        server.bind((HOST, PORT))
        server.listen()  # Começa a escutar por ligações

        logging.info(f"A escutar (TCP) em {HOST}:{PORT}")

        # Cria um pool de threads para lidar com múltiplas ligações concorrentes
        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            try:
                # Loop principal de aceitação de ligações
                while True:
                    conn, addr = server.accept()
                    # Submete a nova ligação para ser tratada por uma thread do pool
                    executor.submit(handle_space, conn, addr, lot)
            except KeyboardInterrupt:
                logging.info("[!] Servidor interrompido pelo utilizador (Ctrl+C).")
            finally:
                logging.info("[SERVIDOR] A encerrar socket principal...")
                server.close()
                logging.info("[SERVIDOR] Terminou com sucesso.")


if __name__ == "__main__":
    main()
