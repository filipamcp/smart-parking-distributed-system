# parking_state.py

import threading # para criar locks

class ParkingState:
    """Contém o estado global dos lugares de estacionamento."""
    def __init__(self): # init é o método construtor
        self.next_id = 1
        self.spots = {} # valor de estado: 1- "FREE" 2- "OCCUPIED"
        self.id_lock = threading.Lock() # protege o next_id para 2 threads não incrementarem ao mesmo tempo
        self.spots_lock = threading.Lock() # protege o spots "" "" "" ""

    def atribuicao_id(self):
        """Gera um novo ID único para um lugar de estacionamento."""
        with self.id_lock:
            sid = self.next_id
            self.next_id += 1
        with self.spots_lock:
            self.spots[sid] = "FREE"
        return sid

    def update_status(self, sid, state):
        """Atualiza o estado de um espaço existente."""
        with self.spots_lock:
            if sid not in self.spots:
                return False
            self.spots[sid] = state
        return True

    def get_summary(self):
        """Devolve um resumo do número de lugares livres/ocupados."""
        with self.spots_lock:
            free = sum(1 for s in self.spots.values() if s == "FREE")
            occupied = sum(1 for s in self.spots.values() if s == "OCCUPIED")
        return free, occupied
