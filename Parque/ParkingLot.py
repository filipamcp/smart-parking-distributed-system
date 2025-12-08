# parking_lot.py

from Parque.ParkingState import ParkingState
from config import HOST, API_PORT

# Importações para a criptografia (Geração de Chaves e Assinatura)
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import padding  # Adicionada
from cryptography.hazmat.primitives import hashes  # Adicionada
import logging


class ParkingLot:
    """
    Representa o parque de estacionamento central, contendo o estado
    dos lugares e as informações públicas (tarifas, regras).
    É também responsável pela geração do par de chaves RSA para segurança.
    """

    def __init__(self, name, latitude, longitude, base_rate, hourly_rate, max_rate):
        self.name = name
        self.location = (latitude, longitude)
        self.base_rate = base_rate
        self.hourly_rate = hourly_rate
        self.max_rate = max_rate

        # Configuração do Layout e Estado
        self.state = ParkingState(
            # Configuração do número de vagas por piso
            pisos_config={
                -1: 15,
                -2: 15,
            },  # Total 30 vagas em 2 pisos
            # Mapeamento das vagas especiais por ID
            vagas_especiais_config={
                1: "acessibilidade",
                2: "acessibilidade",
                3: "veiculo_eletrico",
                4: "veiculo_eletrico",
                16: "acessibilidade",
                17: "acessibilidade",
                18: "veiculo_eletrico",
                19: "veiculo_eletrico",
            },  # 2 Acessibilidade + 2 Elétricos por piso
        )

        # Dados públicos para a API REST /details
        self.seguranca_info = "Vigilância 24/7 com CCTV e pessoal no local."
        self.tempo_max_estadia = "48 horas"
        self.veiculos_permitidos = ["Ligeiros", "Motos", "Velocípedes"]
        self.telefone_apoio = "+351 253 601 100"

        # Dados públicos para a API REST /tariffs
        self.metodos_pagamento = ["Dinheiro", "Cartão (Crédito/Débito)", "MB Way"]
        self.tarifas_especiais = {"noite (21h-06h)": 0.80, "fim-de-semana": 1.20}
        self.descontos = {"via_verde": "10% desconto sobre o valor final"}

        # Atributos para o registo (Heartbeat) no Gestor
        self.location_ip = HOST
        self.api_port = API_PORT

        # --- Geração de Chaves RSA para Segurança ---

        logging.info("[SEGURANÇA] A gerar par de chaves RSA...")

        # Gera a chave privada RSA de 2048 bits
        self.private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048,
        )

        # Extrai a chave pública para enviar ao Gestor
        self.public_key = self.private_key.public_key()

        # O certificado digital é recebido do Gestor após o registo
        self.certificate = None

        logging.info("[SEGURANÇA] Par de chaves RSA gerado com sucesso.")
        logging.info("[SEGURANÇA] Aguardando certificado do Gestor...")

    def info(self):
        """Devolve uma string formatada com o resumo da lotação e tarifas."""
        free, occupied = self.state.get_summary()
        return (
            f"Parque: {self.name}\n"
            f"Localização: {self.location}\n"
            f"Tarifas: base={self.base_rate:.2f}€, hora={self.hourly_rate:.2f}€, máx={self.max_rate:.2f}€\n"
            f"Lugares livres: {free} | Ocupados: {occupied}"
        )

    def sign_message(self, message: str) -> str:
        """
        Assina uma mensagem (string JSON) usando a chave privada do parque.
        Isto permite que o Gestor e outros parques verifiquem a autenticidade dos dados.
        """
        if not self.private_key:
            logging.error("[SEGURANÇA] Chave privada indisponível para assinar.")
            return ""

        # 1. Codifica a mensagem para bytes (UTF-8)
        data_to_sign = message.encode("utf-8")

        # 2. Gera a assinatura utilizando PSS padding e SHA256
        signature_bytes = self.private_key.sign(
            data_to_sign,
            padding.PSS(
                mgf=padding.MGF1(hashes.SHA256()),
                salt_length=padding.PSS.MAX_LENGTH,
            ),
            hashes.SHA256(),
        )

        # 3. Descodifica a assinatura para 'cp437' (ou similar) para poder ser transportada
        # como uma string JSON sem perda de dados binários.
        signature_str = signature_bytes.decode("cp437")

        return signature_str


# Bloco de teste local (só executa quando o ficheiro é corrido diretamente)
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    # Criar parque de teste
    lot = ParkingLot(
        name="Teste",
        latitude=41.45,
        longitude=-8.29,
        base_rate=2.0,
        hourly_rate=1.0,
        max_rate=24.0,
    )

    # Verifica o sucesso da geração de chaves
    print("\n=== TESTE DE CHAVES ===")
    print(f"Chave privada existe: {lot.private_key is not None}")
    print(f"Chave pública existe: {lot.public_key is not None}")
    print(f"Certificado: {lot.certificate}")

    # Demonstra a serialização da chave pública em formato PEM
    public_pem = lot.public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")

    print("\n=== CHAVE PÚBLICA (PEM) ===")
    print(public_pem)
