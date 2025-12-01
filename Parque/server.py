import socket
import logging
from concurrent.futures import ThreadPoolExecutor
from threading import Thread
from config import HOST, PORT, BUFFER, MAX_WORKERS, API_PORT
from Parque.ParkingLot import ParkingLot
from api_rest import create_api
from gestor_registration import register_periodically  # registo automático no Gestor
from threading import Thread  # para correr o registo numa thread separada


def process_message(msg, lot: ParkingLot):
    msg = msg.strip()

    if msg == "REQ_ID":
        sid = lot.state.atribuicao_id()
        return f"ACK_ID {sid}"

    elif msg.startswith("STATUS"):  # STATUS <id> <FREE||OCCUPIED>
        parts = msg.split()
        if len(parts) != 3:
            return "ERROR BAD_FORMAT"
        _, sid_str, st = parts
        try:
            sid = int(sid_str)  # id textual -> int
        except ValueError:
            return "ERROR BAD_ID"

        st = st.upper()  # IgnoreCase
        if st not in ("FREE", "OCCUPIED"):
            return "ERROR BAD_STATE"

        ok = lot.state.update_status(sid, st)
        return "ACK_STATUS OK" if ok else "ERROR INVALID_ID"

    elif msg == "INFO":
        return lot.info().replace("\n", " | ")

    else:
        return "ERROR UNKNOWN_CMD"


def handle_space(conn, addr, lot: ParkingLot):
    logging.info(f"[+] Ligação estabelecida com {addr}")
    buffer = ""
    try:
        with conn:
            while True:
                data = conn.recv(BUFFER)
                if not data:
                    logging.info(f"[{addr}] Cliente fechou ligação.")
                    break
                buffer += data.decode()  # decode para str
                while "\n" in buffer:
                    msg, buffer = buffer.split("\n", 1)
                    if not msg.strip():
                        continue

                    # Fecho aplicacional do cliente
                    if msg.strip().upper() == "BYE":
                        logging.info(f"[{addr}] Cliente terminou sessão com BYE.")
                        conn.shutdown(socket.SHUT_RDWR)
                        return

                    reply = process_message(msg, lot)
                    conn.sendall(
                        (reply + "\n").encode()
                    )  # envia resposta para o cliente
    except Exception as e:
        logging.error(f"Erro com {addr}: {e}")
    finally:
        conn.close()
        logging.info(f"[-] Ligação terminada com {addr}")


def main():
    logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")

    # 1. Criar o objeto ParkingLot
    lot = ParkingLot(
        name="Parque do Campus de Azurem",
        latitude=41.45043889,
        longitude=-8.29391111,
        base_rate=2.00,
        hourly_rate=1.00,
        max_rate=24.00,
    )

    lot.location_ip = HOST  # Usa o IP definido no config.py
    lot.api_port = API_PORT

    logging.info("Servidor de Estacionamento a iniciar...")
    logging.info(lot.info())

    # 2. INICIAR A API REST
    # Criamos a app Flask e passamos-lhe o 'lot'
    # NOTA: A API vai correr num 'host' e 'port' diferente do TCP
    app_flask = create_api(lot)

    api_thread = Thread(
        target=app_flask.run,
        kwargs={"host": HOST, "port": API_PORT},  # Usa HOST e API_PORT do config
        daemon=True,
    )
    api_thread.start()
    logging.info(f"API REST a correr em http://{HOST}:{API_PORT}")  # Log atualizado

    # 3. COMEÇAR O HEARTBEAT THREAD (MANAGER REGISTRATION)
    #heartbeat_thread = Thread(
    #    target=register_periodically,
    #    args=(lot,),
    #    daemon=True,
    #)

    # 3. COMEÇAR O HEARTBEAT THREAD (FASE 4: AGORA COM CERTIFICADO)
    heartbeat_thread = Thread(
        target=register_periodically,
        args=(lot,),
        daemon=True,
    )
    heartbeat_thread.start()
    logging.info("[Gestor] Thread de Heartbeat iniciada (a cada 3 minutos).")

    # 4. INICIAR O SERVIDOR TCP
    logging.info("Servidor TCP (para sensores) a iniciar...")
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind(
            (HOST, PORT)
        )  # Usa HOST e PORT do config.py, liga o socket ao endereço e à porta
        server.listen()  # socket aguarda ligações
        logging.info(
            f"A escutar (TCP) em {HOST}:{PORT}"
        )  # log para confirmar endereço/porta

        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            try:
                while True:
                    conn, addr = server.accept()
                    executor.submit(handle_space, conn, addr, lot)
            except KeyboardInterrupt:
                logging.info("[!] Servidor interrompido pelo utilizador.")
            finally:
                logging.info("[SERVIDOR] A encerrar socket principal...")
                server.close()
                logging.info("[SERVIDOR] Terminou com sucesso.")


if __name__ == "__main__":
    main()
