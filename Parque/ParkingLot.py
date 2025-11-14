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

        # Instancia o ParkingState e passa-lhe a configuração do layout
        # (Isto é para o /map funcionar)
        self.state = ParkingState(
            pisos_config={
                -1: 12,
                -2: 13,
            },  # Piso -1: 12 vagas, Piso -2: 13 vagas (Total 25)
            vagas_especiais_config={
                1: "acessibilidade",
                2: "acessibilidade",
                3: "veiculo_eletrico",
                4: "veiculo_eletrico",
            },  # Vaga 1 e 2 são acessibilidade, 3 e 4 são para elétricos
        )

        # Informações para o GET /details
        self.seguranca_info = "Vigilância 24/7 com CCTV e pessoal no local."
        self.tempo_max_estadia = "48 horas"
        self.veiculos_permitidos = ["Ligeiros", "Motos", "Velocípedes"]
        self.telefone_apoio = "+351 253 601 100"

        # Informações para o GET /tariffs
        self.metodos_pagamento = ["Dinheiro", "Cartão (Crédito/Débito)", "MB Way"]
        self.tarifas_especiais = {"noite (21h-06h)": 0.80, "fim-de-semana": 1.20}
        self.descontos = {"via_verde": "10% desconto sobre o valor final"}

        # --- Atributos usados para o registo automático no Gestor ---
        self.location_ip = HOST  # Endereço IP do parque (vindo do config.py)
        self.api_port = API_PORT  # Porta da API REST (vinda do config.py)
        # ------------------------------------------------------------

    def info(self):
        """Devolve uma string com as informações principais do parque."""
        free, occupied = self.state.get_summary()
        return (
            f"Parque: {self.name}\n"
            f"Localização: {self.location}\n"
            f"Tarifas: base={self.base_rate:.2f}€, hora={self.hourly_rate:.2f}€, máx={self.max_rate:.2f}€\n"
            f"Lugares livres: {free} | Ocupados: {occupied}"
        )
