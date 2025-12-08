# parking_state.py

import threading  # para gerir a concorrência e proteger o estado partilhado


class ParkingState:
    """
    Contém o estado global de todos os lugares de estacionamento (vagas)
    no parque e gere a atribuição de IDs e atualizações de estado.
    Utiliza locks para garantir a segurança de threads (thread-safe).
    """

    def __init__(self, pisos_config, vagas_especiais_config):
        # O próximo ID a ser atribuído a um novo sensor (começa em 1)
        self.next_id = 1

        # Dicionário principal que armazena o estado de cada vaga.
        # Chave: ID da Vaga (sid)
        # Valor: Dicionário com {"status": "FREE"|"OCCUPIED", "piso": int, "tipo": str}
        self.spots = {}

        # Locks para garantir que as operações de escrita são atómicas
        self.id_lock = threading.Lock()  # Protege self.next_id
        self.spots_lock = threading.Lock()  # Protege self.spots

        # Configuração do layout do parque (lida do ParkingLot)
        self.pisos_config = pisos_config
        self.vagas_especiais_config = vagas_especiais_config
        # Cópia da config usada para o cálculo do piso (não é alterada)
        self._total_vagas_por_piso = pisos_config.copy()

    # --- Funções de Ajuda Internas ---

    def _get_piso_for_sid(self, sid):
        """
        Calcula a que piso um determinado ID de vaga pertence,
        com base na configuração de vagas por piso.
        """
        temp_sid = sid  # Usa uma cópia para o cálculo

        # Itera sobre os pisos por ordem (ex: -1, -2, ...)
        for piso, num_vagas in self._total_vagas_por_piso.items():
            if temp_sid <= num_vagas:
                return piso  # O ID cai neste piso

            # Se não, avança para o próximo piso
            temp_sid -= num_vagas

        return "Piso Desconhecido"  # ID ultrapassa o total de vagas configurado

    # --- Funções Públicas ---

    def atribuicao_id(self):
        """
        Gera um novo ID único para um lugar de estacionamento (sensor)
        e inicializa o estado detalhado para essa vaga.
        """
        # 1. Atribui o próximo ID de forma segura
        with self.id_lock:
            sid = self.next_id
            self.next_id += 1

        # 2. Inicializa o estado da vaga com a sua localização e tipo
        with self.spots_lock:
            # Determina o piso
            piso = self._get_piso_for_sid(sid)

            # Determina o tipo (normal ou especial)
            tipo = self.vagas_especiais_config.get(sid, "normal")

            # Cria a entrada no dicionário de vagas
            self.spots[sid] = {"status": "FREE", "piso": piso, "tipo": tipo}
        return sid

    def update_status(self, sid, state):
        """
        Atualiza o estado de ocupação de um espaço existente,
        após receber uma mensagem STATUS do sensor correspondente.
        """
        with self.spots_lock:
            if sid not in self.spots:
                return False

            # Atualiza o campo 'status'
            self.spots[sid]["status"] = state
        return True

    def get_summary(self):
        """Devolve um resumo rápido do número total de vagas livres e ocupadas."""
        with self.spots_lock:
            # Contagem eficiente das vagas
            free = sum(1 for s in self.spots.values() if s["status"] == "FREE")
            occupied = sum(1 for s in self.spots.values() if s["status"] == "OCCUPIED")
        return free, occupied

    def get_detailed_map(self):
        """
        Prepara e devolve dados detalhados para o endpoint /map:
        1. Resumo da lotação por piso.
        2. Resumo da lotação por tipo de vaga especial.
        3. Lista completa do estado de todas as vagas (para desenho).
        """
        with self.spots_lock:
            # Inicializa as estruturas de contagem
            pisos_info = {}
            vagas_especiais_info = {}
            lista_completa_spots = []

            # Itera sobre todas as vagas registadas
            for sid, data in self.spots.items():
                piso = data["piso"]
                tipo = data["tipo"]
                status = data["status"]
                is_free = status == "FREE"

                # 1. Adiciona o estado atual à lista para o mapa
                lista_completa_spots.append(
                    {"id": sid, "status": status, "piso": piso, "tipo": tipo}
                )

                # 2. Atualiza as contagens dos Pisos
                if piso not in pisos_info:
                    pisos_info[piso] = {"total": 0, "livres": 0}
                pisos_info[piso]["total"] += 1
                if is_free:
                    pisos_info[piso]["livres"] += 1

                # 3. Atualiza as contagens das Vagas Especiais
                if tipo != "normal":
                    if tipo not in vagas_especiais_info:
                        vagas_especiais_info[tipo] = {"total": 0, "livres": 0}
                    vagas_especiais_info[tipo]["total"] += 1
                    if is_free:
                        vagas_especiais_info[tipo]["livres"] += 1

            return pisos_info, vagas_especiais_info, lista_completa_spots

    def get_available_spots_list(self):
        """
        Devolve uma lista simples contendo apenas os IDs de todas as vagas atualmente livres.
        Utilizado pelo endpoint /spots/available.
        """
        available_list = []
        with self.spots_lock:
            # Filtra e recolhe os IDs das vagas com status "FREE"
            available_list = [
                sid for sid, data in self.spots.items() if data["status"] == "FREE"
            ]

        return available_list
