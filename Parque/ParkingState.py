# parking_state.py

import threading  # para criar locks


class ParkingState:
    """Contém o estado global dos lugares de estacionamento."""

    def __init__(
        self, pisos_config, vagas_especiais_config
    ):  # init - método construtor
        self.next_id = 1

        # self.spots agora guarda um dicionário para cada vaga
        # Ex: self.spots[1] = {"status": "FREE", "piso": -1, "tipo": "acessibilidade"}
        self.spots = {}

        self.id_lock = (
            threading.Lock()
        )  # protege o next_id para 2 threads não incrementarem ao mesmo tempo
        self.spots_lock = threading.Lock()  # protege o spots "" "" "" ""

        # Guarda a configuração do layout
        self.pisos_config = pisos_config
        self.vagas_especiais_config = vagas_especiais_config
        self._total_vagas_por_piso = (
            pisos_config.copy()
        )  # Usado para calcular a que piso pertence o ID

    # Função interna para descobrir o piso de um novo ID
    def _get_piso_for_sid(self, sid):
        # Itera sobre os pisos configurados (ex: {-1: 12, -2: 13})
        for piso, num_vagas in self._total_vagas_por_piso.items():
            if sid <= num_vagas:
                return piso  # Encontrou o piso

            # Se não, subtrai as vagas deste piso e continua a procurar
            sid -= num_vagas

        return "Piso Desconhecido"  # Fallback

    def atribuicao_id(self):
        """Gera um novo ID único para um lugar de estacionamento."""
        with self.id_lock:
            sid = self.next_id
            self.next_id += 1

        # Agora guarda a informação detalhada do spot
        with self.spots_lock:
            # Descobre a que piso pertence
            piso = self._get_piso_for_sid(sid)

            # Vê se é um tipo de vaga especial
            tipo = self.vagas_especiais_config.get(sid, "normal")

            # Cria o dicionário de estado para a vaga
            self.spots[sid] = {"status": "FREE", "piso": piso, "tipo": tipo}
        return sid

    def update_status(self, sid, state):
        """Atualiza o estado de um espaço existente."""
        with self.spots_lock:
            if sid not in self.spots:
                return False

            # Atualiza apenas o 'status' dentro do dicionário da vaga
            self.spots[sid]["status"] = state
        return True

    def get_summary(self):
        """Devolve um resumo do número de lugares livres/ocupados."""
        with self.spots_lock:
            # Lê o 'status' de dentro do dicionário de cada vaga
            free = sum(1 for s in self.spots.values() if s["status"] == "FREE")
            occupied = sum(1 for s in self.spots.values() if s["status"] == "OCCUPIED")
        return free, occupied

    # Nova função para o endpoint /map
    def get_detailed_map(self):
        """
        Devolve um resumo por piso e por tipo de vaga especial,
        e também uma lista de todas as vagas.
        """
        with self.spots_lock:
            # Dicionários para fazer a contagem
            pisos_info = {}  # Ex: {-1: {"total": 12, "livres": 5}}
            vagas_especiais_info = (
                {}
            )  # Ex: {"acessibilidade": {"total": 2, "livres": 1}}

            # Lista com o estado de todas as vagas (para o "Cliente Web" poder desenhar o mapa)
            lista_completa_spots = []

            # Itera sobre todas as vagas que temos
            for sid, data in self.spots.items():
                piso = data["piso"]
                tipo = data["tipo"]
                status = data["status"]
                is_free = status == "FREE"

                # 1. Adiciona à lista completa
                lista_completa_spots.append(
                    {"id": sid, "status": status, "piso": piso, "tipo": tipo}
                )

                # 2. Atualiza as contagens dos Pisos
                if piso not in pisos_info:
                    pisos_info[piso] = {"total": 0, "livres": 0}
                pisos_info[piso]["total"] += 1
                if is_free:
                    pisos_info[piso]["livres"] += 1

                # 3. Atualiza as contagens das Vagas Especiais (se for uma)
                if tipo != "normal":
                    if tipo not in vagas_especiais_info:
                        vagas_especiais_info[tipo] = {"total": 0, "livres": 0}
                    vagas_especiais_info[tipo]["total"] += 1
                    if is_free:
                        vagas_especiais_info[tipo]["livres"] += 1

            return pisos_info, vagas_especiais_info, lista_completa_spots

    # Nova função para o endpoint /spots/available
    def get_available_spots_list(self):
        """
        Devolve uma lista apenas com os IDs das vagas livres.
        """
        available_list = []
        with self.spots_lock:
            # Itera sobre as vagas
            for sid, data in self.spots.items():
                # Se o estado for "FREE", adiciona o ID à lista
                if data["status"] == "FREE":
                    available_list.append(sid)

        return available_list
