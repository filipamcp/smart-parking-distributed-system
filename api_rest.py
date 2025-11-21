# api_rest.py
import math
from flask import Flask, jsonify, request, render_template
from Parque.ParkingLot import ParkingLot  # Precisamos disto para o type hinting
from datetime import datetime  # Para o endpoint de previsão
from flask_cors import CORS


# Lógica copiada de ParkingSpace.py para o /stats/prediction
def get_probabilities():
    """Define PO e PL dinamicamente conforme a hora do dia."""
    hour = datetime.now().hour

    if 7 <= hour < 10:
        tendencia = "A encher"
        desc = "Hora de ponta da manhã."
    elif 12 <= hour < 14:
        tendencia = "Estável"
        desc = "Hora de almoço."
    elif 17 <= hour < 19:
        tendencia = "A encher"
        desc = "Fim de tarde."
    elif 20 <= hour or hour < 6:
        tendencia = "A esvaziar"
        desc = "Período noturno."
    else:
        tendencia = "Estável"
        desc = "Horário normal."

    return hour, tendencia, desc


def create_api(lot: ParkingLot):
    """
    Cria e configura a aplicação Flask, recebendo o objeto 'lot' partilhado.
    """
    app = Flask(__name__)

    # CORREÇÃO CORS: Adiciona os cabeçalhos para permitir comunicação Cross-Origin
    CORS(app)

    # Guardamos uma referência ao nosso objeto 'lot' partilhado
    app.config["PARKING_LOT"] = lot

    # ... (Rotas /info, /cost, /tariffs, /map, /details permanecem iguais)

    @app.route("/info", methods=["GET"])
    def get_info():
        """
        Endpoint /info
        Devolve o estado atual do parque, conforme.
        """
        lot = app.config["PARKING_LOT"]  # recupera o objeto guardado na config
        free, occupied = (
            lot.state.get_summary()
        )  # Thread-safe - devolve o nº de vagas livres e ocupadas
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

    @app.route("/cost", methods=["GET"])
    def get_cost():
        """
        Endpoint /cost
        Calcula o custo de estadia, conforme.
        """
        lot = app.config["PARKING_LOT"]
        tempo_str = request.args.get("tempo")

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

        horas = tempo_min / 60.0

        # Primeira hora = tarifa base, horas adicionais = hourly_rate
        if horas <= 1:
            custo = lot.base_rate
        else:
            custo = lot.base_rate + ((horas - 1) * lot.hourly_rate)

        # Aplicar tarifa máxima
        custo_final = min(custo, lot.max_rate)

        return jsonify({"valor": round(custo_final, 2)}), 200

    @app.route("/tariffs", methods=["GET"])
    def get_tariffs():
        """
        Endpoint /tariffs
        Devolve todas as tarifas, métodos de pagamento e descontos.
        """
        lot = app.config["PARKING_LOT"]

        tariffs_data = {
            "tarifa_base": lot.base_rate,
            "tarifa_hora": lot.hourly_rate,
            "tarifa_max_diaria": lot.max_rate,
            "tarifas_especiais": lot.tarifas_especiais,
            "metodos_pagamento": lot.metodos_pagamento,
            "descontos": lot.descontos,
        }
        return jsonify(tariffs_data), 200

    @app.route("/map", methods=["GET"])
    def get_map():
        """
        Endpoint /map
        Devolve o estado detalhado por piso, vagas especiais e a lista total.
        """
        lot = app.config["PARKING_LOT"]

        pisos, especiais, lista_spots = lot.state.get_detailed_map()

        map_data = {
            "resumo_pisos": pisos,
            "resumo_vagas_especiais": especiais,
            "mapa_completo_vagas": lista_spots,
        }
        return jsonify(map_data), 200

    @app.route("/details", methods=["GET"])
    def get_details():
        """
        Endpoint /details
        Devolve regras, informações de segurança e apoio ao cliente.
        """
        lot = app.config["PARKING_LOT"]

        details_data = {
            "seguranca": lot.seguranca_info,
            "regras": {
                "tempo_max_estadia": lot.tempo_max_estadia,
                "veiculos_permitidos": lot.veiculos_permitidos,
            },
            "apoio_cliente": {"telefone": lot.telefone_apoio},
        }
        return jsonify(details_data), 200

    # Pacote de Endpoints de Estatística

    @app.route("/stats/occupancy", methods=["GET"])
    def get_stats_occupancy():
        """
        Endpoint /stats/occupancy
        Devolve a taxa de ocupação atual em percentagem.
        """
        lot = app.config["PARKING_LOT"]
        # 🌟 CORREÇÃO APLICADA AQUI 🌟
        free, occupied = lot.state.get_summary()  # Usa a função correta do ParkingState

        total = free + occupied

        # Evitar divisão por zero se o parque estiver vazio (total=0)
        if total == 0:
            percent_ocupacao = 0.0
        else:
            percent_ocupacao = round((occupied / total) * 100, 2)

        stats_data = {
            "lotação_total": total,
            "ocupados": occupied,
            "livres": free,
            "percentagem_ocupacao": percent_ocupacao,
        }
        return jsonify(stats_data), 200

    # ... (Rotas /spots/available, /stats/prediction, /health, / permanecem iguais)

    @app.route("/spots/available", methods=["GET"])
    def get_spots_available():
        """
        Endpoint /spots/available
        Devolve uma lista apenas com os IDs das vagas livres.
        """
        lot = app.config["PARKING_LOT"]
        # Chama a nova função que criámos no ParkingState
        lista_vagas = lot.state.get_available_spots_list()

        available_data = {
            "total_livres": len(lista_vagas),
            "vagas_livres_ids": lista_vagas,
        }
        return jsonify(available_data), 200

    @app.route("/stats/prediction", methods=["GET"])
    def get_stats_prediction():
        """
        Endpoint /stats/prediction
        Devolve a tendência de ocupação (encher/esvaziar) com base na hora.
        """
        # Chama a função de probabilidades que adicionámos no topo deste ficheiro
        hora, tendencia, desc = get_probabilities()

        prediction_data = {
            "hora_atual_servidor": hora,
            "tendencia": tendencia,
            "descricao": desc,
        }
        return jsonify(prediction_data), 200

    # Fim dos Endpoints de Estatística

    @app.route("/health", methods=["GET"])
    def get_health():
        """
        (Extra) Endpoint de health-check para verificar se a API está viva.
        """
        return jsonify({"status": "ok"}), 200

    @app.route("/")
    def home():
        """
        Página principal da interface web do parque.
        """
        return render_template("index.html")

    return app
