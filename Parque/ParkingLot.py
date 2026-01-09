# Parque/ParkingLot.py

from Parque.ParkingState import ParkingState
from config import (
    HOST,
    API_PORT,
    PARK_PRIVATE_KEY_PATH,
    CERT_DIR,
)  # Importa caminhos do config

# Importações para a criptografia
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives import hashes
import logging
import os  # Necessário para garantir a criação de pastas


class ParkingLot:
    """
    Representa o parque de estacionamento central.
    Responsável pela geração e armazenamento das chaves RSA.
    """

    def __init__(self, name, latitude, longitude, base_rate, hourly_rate, max_rate):
        self.name = name
        self.location = (latitude, longitude)
        self.base_rate = base_rate
        self.hourly_rate = hourly_rate
        self.max_rate = max_rate

        # Configuração do Layout e Estado (30 vagas)
        self.state = ParkingState(
            pisos_config={-1: 15, -2: 15},
            vagas_especiais_config={
                1: "acessibilidade",
                2: "acessibilidade",
                3: "veiculo_eletrico",
                4: "veiculo_eletrico",
                16: "acessibilidade",
                17: "acessibilidade",
                18: "veiculo_eletrico",
                19: "veiculo_eletrico",
            },
        )

        # Dados para API
        self.seguranca_info = "Vigilância 24/7 com CCTV e pessoal no local."
        self.tempo_max_estadia = "48 horas"
        self.veiculos_permitidos = ["Ligeiros", "Motos", "Velocípedes"]
        self.telefone_apoio = "+351 253 601 100"
        self.metodos_pagamento = ["Dinheiro", "Cartão (Crédito/Debit)", "MB Way"]
        self.tarifas_especiais = {"noite (21h-06h)": 0.80, "fim-de-semana": 1.20}
        self.descontos = {"via_verde": "10% desconto sobre o valor final"}

        self.location_ip = HOST
        self.api_port = API_PORT

        # --- Geração de Chaves RSA ---
        logging.info("[SEGURANÇA] A gerar par de chaves RSA...")
        self.private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048,
        )
        self.public_key = self.private_key.public_key()
        self.certificate = None

        # --- NOVO: GRAVAR CHAVE PRIVADA PARA O CLIENTE ---
        try:
            os.makedirs(CERT_DIR, exist_ok=True)  # Garante que a pasta existe
            with open(PARK_PRIVATE_KEY_PATH, "wb") as f:
                f.write(
                    self.private_key.private_bytes(
                        encoding=serialization.Encoding.PEM,
                        format=serialization.PrivateFormat.TraditionalOpenSSL,
                        encryption_algorithm=serialization.NoEncryption(),
                    )
                )
            logging.info(
                f"[SEGURANÇA] Chave privada guardada em: {PARK_PRIVATE_KEY_PATH}"
            )
        except Exception as e:
            logging.error(f"[SEGURANÇA] Erro ao gravar chave privada: {e}")

        logging.info("[SEGURANÇA] Par de chaves RSA pronto.")

    def info(self):
        """Devolve resumo formatado."""
        free, occupied = self.state.get_summary()
        return (
            f"Parque: {self.name}\n"
            f"Localização: {self.location}\n"
            f"Tarifas: base={self.base_rate:.2f}€, hora={self.hourly_rate:.2f}€, máx={self.max_rate:.2f}€\n"
            f"Lugares livres: {free} | Ocupados: {occupied}"
        )

    def sign_message(self, message: str) -> str:
        """Assina uma mensagem com a chave privada usando PSS e SHA256."""
        if not self.private_key:
            return ""

        data_to_sign = message.encode("utf-8") #convertida em bytes
        signature_bytes = self.private_key.sign(
            data_to_sign,
            padding.PSS(
                mgf=padding.MGF1(hashes.SHA256()),
                salt_length=padding.PSS.MAX_LENGTH,
            ),
            hashes.SHA256(),
        )
        # Codifica para cp437 para evitar problemas no JSON
        return signature_bytes.decode("cp437") #transporte seguro em JSON
