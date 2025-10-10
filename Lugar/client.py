import threading
import logging
from Lugar.ParkingSpace import ParkingSpace

def main():
    logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")

    NUM_SPACES = 25  # número de lugares simulados
    sensors = [ParkingSpace() for _ in range(NUM_SPACES)]

    for sensor in sensors:
        t = threading.Thread(target=sensor.run, daemon=True)
        t.start()

    logging.info(f"{NUM_SPACES} sensores iniciados.")

    try:
        while True:
            pass
    except KeyboardInterrupt:
        logging.info("Simulação terminada.")

if __name__ == "__main__":
    main()
