import threading
import logging
from Lugar.ParkingSpace import ParkingSpace


def main():
    logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")

    NUM_SPACES = 25  # número de lugares simulados
    sensors = [ParkingSpace() for _ in range(NUM_SPACES)]  # cria uma lista com
    threads = []  # 25 lugares (executa ParkingSpace() 25 vezes)

    # Criação e arranque das threads
    for sensor in sensors:
        t = threading.Thread(target=sensor.run)  # cria thread para o sensor
        t.start()
        threads.append(t)  # guarda a referência para sincronizar

    logging.info(
        f"{NUM_SPACES} sensores iniciados. A simulação decorre de forma contínua. Pressione Ctrl+C para terminar..."
    )

    # Esperar que todas as threads terminem
    for t in threads:
        t.join()  # bloqueia a main thread até o sensor.run() retornar

    logging.info("Todos os sensores terminaram. Cliente encerrado com sucesso.")


if __name__ == "__main__":
    main()
