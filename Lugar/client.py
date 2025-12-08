import threading
import logging
from Lugar.ParkingSpace import (
    ParkingSpace,
)  # Importa a classe que simula o sensor de estacionamento


def main():
    # Configura o sistema de logging para exibir mensagens informativas
    logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")

    NUM_SPACES = 30  # Define o número total de lugares de estacionamento a simular

    # Cria uma lista de objetos ParkingSpace, um para cada lugar
    sensors = [ParkingSpace() for _ in range(NUM_SPACES)]
    threads = []  # Lista para armazenar as referências das threads criadas

    # Criação e arranque das threads, uma para cada sensor
    for sensor in sensors:
        # Cria uma nova thread cujo alvo é o método 'run' do objeto sensor
        t = threading.Thread(target=sensor.run)
        t.start()  # Inicia a execução do sensor em segundo plano
        threads.append(t)  # Adiciona a thread à lista para posterior sincronização

    logging.info(
        f"{NUM_SPACES} sensores iniciados. A simulação decorre de forma contínua. Pressione Ctrl+C para terminar..."
    )

    # Esperar que todas as threads terminem.
    # Isto só é alcançado quando o utilizador pressiona Ctrl+C, pois sensor.run() corre num loop infinito.
    for t in threads:
        t.join()  # Bloqueia a thread principal até que a thread do sensor termine

    logging.info("Todos os sensores terminaram. Cliente encerrado com sucesso.")


if __name__ == "__main__":
    main()
