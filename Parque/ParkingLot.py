# parking_lot.py

from Parque.ParkingState import ParkingState
from config import HOST, API_PORT

class ParkingLot:
    """Representa o parque de estacionamento completo."""
    def __init__(self, name, latitude, longitude, base_rate, hourly_rate, max_rate):
        self.name = name
        self.location = (latitude, longitude)
        self.base_rate = base_rate
        self.hourly_rate = hourly_rate
        self.max_rate = max_rate
        self.state = ParkingState()

        # --- Atributos usados para o registo automático no Gestor ---
        self.location_ip = HOST  # Endereço IP do parque (vindo do config.py)
        self.api_port = API_PORT  # Porta da API REST (vinda do config.py)
        # ------------------------------------------------------------

    def info(self):
        """Devolve uma string com as informações principais do parque."""
        free, occupied = self.state.get_summary()
        return (f"Parque: {self.name}\n"
                f"Localização: {self.location}\n"
                f"Tarifas: base={self.base_rate:.2f}€, hora={self.hourly_rate:.2f}€, máx={self.max_rate:.2f}€\n"
                f"Lugares livres: {free} | Ocupados: {occupied}")
