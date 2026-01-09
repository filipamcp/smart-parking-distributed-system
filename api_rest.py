# api_rest.py
import math
from flask import Flask, jsonify, request, render_template, abort
from Parque.ParkingLot import ParkingLot
from datetime import datetime
from flask_cors import CORS
import json
from functools import wraps
import logging

# Configuração de Logging para debug
logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")


# ----------------------------------------------------
# LÓGICA DE APOIO
# ----------------------------------------------------


def get_probabilities():
    """Define a tendência de ocupação dinamicamente conforme a hora do dia."""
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


# ----------------------------------------------------
# DECORATOR: Estrutura a resposta segura (FASE 4)
# ----------------------------------------------------


def lot_security_response(f):
    """
    Decorator para endpoints seguros:
    1. Executa a função do endpoint para obter a mensagem JSON.
    2. Adiciona a assinatura da mensagem (CRUCIAL: json.dumps com sort_keys=True).
    3. Adiciona o certificado em formato PEM.
    """

    @wraps(f)
    def wrapper(*args, **kwargs):
        lot = args[0]  # Assume-se que 'lot' é o primeiro argumento passado pela lambda

        # 1. Obter a mensagem de dados (JSON) do endpoint
        message_json = f(*args, **kwargs)

        # Serializar o JSON para string para assinar. sort_keys=True é OBRIGATÓRIO.
        message_str = json.dumps(message_json, sort_keys=True)
        #mesma ordem no servidor e cliente, mesmo hash

        # 2. Gerar a assinatura
        try:
            signature = lot.sign_message(message_str) #API não sabe criptografia
        except Exception as e:
            logging.error(f"[SEGURANÇA] Falha ao assinar mensagem: {e}")
            signature = "Erro na Assinatura"

        # 3. Obter o certificado (PEM)
        certificate_pem = (
            lot.certificate if lot.certificate else "Certificado Indisponível"
        )

        # 4. Construir a resposta final (envelope seguro)
        secure_response = {
            "assinatura": signature,
            "certificado": certificate_pem,
            "mensagem": message_json,
        }

        return jsonify(secure_response), 200  # Resposta HTTP 200 OK

    return wrapper


# ----------------------------------------------------
# ENDPOINTS SEGUROS (FASE 4)
# ----------------------------------------------------


@lot_security_response
def get_secure_park_info(lot: ParkingLot):
    """
    Endpoint /secure/info. Devolve a informação completa do parque
    exatamente como pedido no enunciado para interoperabilidade.
    """
    free, occupied = lot.state.get_summary()
    total_spots = free + occupied

    # Estrutura JSON "achatada" (flat) conforme as tabelas do enunciado
    message_json = {
        "nome": lot.name,
        "lotação": total_spots,
        "livre": free,
        "tarifa_base": f"{lot.base_rate:.2f}",
        "tarifa/h": f"{lot.hourly_rate:.2f}",
        "tarifa_max": f"{lot.max_rate:.2f}",
        "latitude": lot.location[0],
        "longitude": lot.location[1],
        # Extras
        "estado": (
            lot.state.get_all_spots_info()
            if hasattr(lot.state, "get_all_spots_info")
            else []
        ),
    }
    return message_json


@lot_security_response
def calculate_secure_cost(lot: ParkingLot):
    """
    Endpoint /secure/custo?tempo=X. Calcula o custo de estadia (em minutos)
    e devolve a resposta segura.
    """
    # 1. Obter 'tempo' (em minutos) do query string: /secure/custo?tempo=X
    try:
        tempo_min_str = request.args.get("tempo")
        if not tempo_min_str:
            # Não podemos usar jsonify aqui porque o decorator espera o corpo
            # da mensagem, por isso usamos abort() para parar o pedido antes.
            return abort(
                400, description="O parâmetro 'tempo' (em minutos) é obrigatório."
            )

        tempo_min = int(tempo_min_str)
        if tempo_min < 0:
            return abort(400, description="O tempo não pode ser negativo.")

    except ValueError:
        return abort(
            400,
            description=f"O valor de 'tempo' é inválido: '{tempo_min_str}'. Deve ser um número inteiro positivo.",
        )

    horas = tempo_min / 60.0

    # Lógica de cálculo de custo (copiada de /cost, mas usando horas)
    if horas <= 1:
        custo = lot.base_rate
    else:
        custo = lot.base_rate + ((horas - 1) * lot.hourly_rate)

    # Aplicar tarifa máxima
    custo_final = min(custo, lot.max_rate)

    # Estrutura JSON que será a 'mensagem'
    message_json = {
        "tempo_minutos": tempo_min,
        "tempo_horas": horas,
        "valor": round(custo_final, 2),
    }
    return message_json  # Retorna apenas a mensagem


# ----------------------------------------------------
# CRIAÇÃO DA API
# ----------------------------------------------------


def create_api(lot: ParkingLot):
    """
    Cria e configura a aplicação Flask, recebendo o objeto 'lot' partilhado.
    """
    app = Flask(__name__)

    CORS(app)
    app.config["PARKING_LOT"] = lot

    # --- ROTAS NORMAIS (EXISTENTES) ---

    @app.route("/info", methods=["GET"])
    def get_info():
        lot = app.config["PARKING_LOT"]
        free, occupied = lot.state.get_summary()
        total_spots = free + occupied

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
    def get_cost():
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

        if horas <= 1:
            custo = lot.base_rate
        else:
            custo = lot.base_rate + ((horas - 1) * lot.hourly_rate)

        custo_final = min(custo, lot.max_rate)

        return jsonify({"valor": round(custo_final, 2)}), 200

    @app.route("/tariffs", methods=["GET"])
    def get_tariffs():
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
        lot = app.config["PARKING_LOT"]
        pisos, especiais, lista_spots = lot.state.get_detailed_map()

        # Converter todas as chaves de piso para string para evitar erro de ordenação JSON
        pisos_limpos = {str(k): v for k, v in pisos.items()}
        especiais_limpos = {str(k): v for k, v in especiais.items()}

        map_data = {
            "resumo_pisos": pisos_limpos,
            "resumo_vagas_especiais": especiais_limpos,
            "mapa_completo_vagas": lista_spots,
        }
        return jsonify(map_data), 200

    @app.route("/details", methods=["GET"])
    def get_details():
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

    # --- ROTAS DE ESTATÍSTICA ---

    @app.route("/stats/occupancy", methods=["GET"])
    def get_stats_occupancy():
        lot = app.config["PARKING_LOT"]
        free, occupied = lot.state.get_summary()

        total = free + occupied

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

    @app.route("/spots/available", methods=["GET"])
    def get_spots_available():
        lot = app.config["PARKING_LOT"]
        lista_vagas = lot.state.get_available_spots_list()

        available_data = {
            "total_livres": len(lista_vagas),
            "vagas_livres_ids": lista_vagas,
        }
        return jsonify(available_data), 200

    @app.route("/stats/prediction", methods=["GET"])
    def get_stats_prediction():
        hora, tendencia, desc = get_probabilities()

        prediction_data = {
            "hora_atual_servidor": hora,
            "tendencia": tendencia,
            "descricao": desc,
        }
        return jsonify(prediction_data), 200

    # --- ROTAS DE HEALTH CHECK E HOME ---

    @app.route("/health", methods=["GET"])
    def get_health():
        return jsonify({"status": "ok"}), 200

    @app.route("/")
    def home():
        return render_template("index.html")

    # --- REGISTO DOS ENDPOINTS SEGUROS ---

    # 1. Endpoint /secure/info
    app.route("/secure/info", methods=["GET"], endpoint="secure_info_endpoint")(
        lambda: get_secure_park_info(app.config["PARKING_LOT"])
    )

    # 2. Endpoint /secure/custo
    app.route("/secure/custo", methods=["GET"], endpoint="secure_custo_endpoint")(
        lambda: calculate_secure_cost(app.config["PARKING_LOT"])
    )

    # 3. Endpoint de Validação para o Cliente Web (Proxy de Segurança)
    @app.route("/verify_secure_data", methods=["POST"])
    def verify_secure_data():
        data = request.json
        if not data:
            return jsonify({"status": "invalid", "error": "No data provided"}), 400

        try:
            # CORREÇÃO: Importa o módulo server que está dentro da pasta Parque
            from Parque import server

            # O enunciado exige serializar com utf-8 [cite: 176]
            msg_str = json.dumps(data["mensagem"], sort_keys=True)

            # Chama a função de verificação definida no server.py
            server.verify_certificate_and_message(
                msg_str, data["assinatura"], data["certificado"]
            )

            return (
                jsonify(
                    {
                        "status": "valid",
                        "message": "Assinatura e Certificado íntegros. Dados confiáveis.",
                    }
                ),
                200,
            )
        except ImportError as e:
            logging.error(
                f"Erro de importação: {e}. Verifique se a pasta 'Parque' contém o ficheiro '__init__.py'."
            )
            return (
                jsonify(
                    {"status": "error", "error": "Módulo de segurança não encontrado"}
                ),
                500,
            )
        except Exception as e:
            logging.warning(f"Falha na validação solicitada pelo Cliente Web: {e}")
            return jsonify({"status": "invalid", "error": str(e)}), 400

    @app.route("/auth_status", methods=["GET"])
    def get_auth_status():
        lot = app.config["PARKING_LOT"]
        # Verifica se o certificado foi obtido do gestor
        is_secure = lot.certificate is not None
        return jsonify({"secure_mode": is_secure}), 200

    return app  # O return deve ser SEMPRE a última linha da função create_api
