# api_rest.py
import math
from flask import Flask, jsonify, request
from Parque.ParkingLot import ParkingLot  # Precisamos disto para o type hinting


def create_api(lot: ParkingLot):
    """
    Cria e configura a aplicação Flask, recebendo o objeto 'lot' partilhado.
    """
    app = Flask(__name__)

    # Guardamos uma referência ao nosso objeto 'lot' partilhado
    app.config["PARKING_LOT"] = lot

    @app.route("/info", methods=["GET"])
    def get_info():
        """
        Endpoint /info
        Devolve o estado atual do parque, conforme.
        """
        lot = app.config["PARKING_LOT"]
        free, occupied = lot.state.get_summary()  # Thread-safe
        total_spots = free + occupied

        # Montar a resposta como pedido no enunciado
        info_data = {
            "nome": lot.name,
            "lotação": total_spots,
            "livre": free,
            "tarifa_base": lot.base_rate,
            "tarifa/h": lot.hourly_rate,
            "tarifa_max": lot.max_rate,
            "latitude": lot.location[0],
            "longitude": lot.location[1],
        }
        return jsonify(info_data), 200

    @app.route("/custo", methods=["GET"])
    def get_custo():
        """
        Endpoint /custo
        Calcula o custo de estadia, conforme.
        """
        lot = app.config["PARKING_LOT"]
        tempo_str = request.args.get("tempo")

        # 1. Validar o parâmetro 'tempo'
        if not tempo_str:
            return (
                jsonify({"erro": "Parâmetro 'tempo' (em minutos) é obrigatório."}),
                400,
            )

        try:
            tempo_min = int(tempo_str)
            if tempo_min < 0:
                raise ValueError("O tempo não pode ser negativo.")
        except ValueError:
            return (
                jsonify(
                    {
                        "erro": f"Valor inválido para 'tempo': '{tempo_str}'. Deve ser um número inteiro positivo."
                    }
                ),
                400,
            )

        # 2. Calcular o custo (esta é a nossa lógica de negócio)
        # Fórmula: base + (horas * tarifa_hora), com teto máximo
        horas = tempo_min / 60.0
        custo = lot.base_rate + (horas * lot.hourly_rate)

        # Aplicar a tarifa máxima [cite: 66, 70]
        custo_final = min(custo, lot.max_rate)

        # 3. Devolver a resposta
        return jsonify({"valor": round(custo_final, 2)}), 200

    @app.route("/health", methods=["GET"])
    def get_health():
        """
        (Extra) Endpoint de health-check para verificar se a API está viva.
        """
        return jsonify({"status": "ok"}), 200

    return app
