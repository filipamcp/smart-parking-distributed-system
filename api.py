from flask import Flask, jsonify, request
app = Flask(__name__)
# Dados simulados (como se fosse uma base de dados)
utilizadores = [
{"id": 1, "nome": "Maria"},
{"id": 2, "nome": "João"}
]

# --- Rota GET: obter todos os utilizadores ---
@app.route('/utilizadores', methods=['GET'])
def get_utilizadores():
    return jsonify(utilizadores), 200

# --- Rota GET: obter um utilizador específico ---
@app.route('/utilizadores/<int:id>', methods=['GET'])
def get_utilizador(id):
    for u in utilizadores:
        if u["id"] == id:
            return jsonify(u), 200
    return jsonify({"erro": "Utilizador não encontrado"}), 404

# --- Rota POST: criar um novo utilizador ---
@app.route('/utilizadores', methods=['POST'])
def criar_utilizador():
    novo = request.get_json()
    novo["id"] = len(utilizadores) + 1
    utilizadores.append(novo)
    return jsonify(novo), 201

# --- Rota PUT: atualizar um utilizador existente ---
@app.route('/utilizadores/<int:id>', methods=['PUT'])
def atualizar_utilizador(id):
    for u in utilizadores:
        if u["id"] == id:
            dados = request.get_json()
            u.update(dados)
            return jsonify(u), 200
    return jsonify({"erro": "Utilizador não encontrado"}), 404


# --- Rota DELETE: eliminar um utilizador ---
@app.route('/utilizadores/<int:id>', methods=['DELETE'])
def eliminar_utilizador(id):
    for u in utilizadores:
        if u["id"] == id:
         utilizadores.remove(u)
        return jsonify({"mensagem": "Utilizador eliminado"}), 200
    return jsonify({"erro": "Utilizador não encontrado"}), 404

# --- Executar a aplicação ---
if __name__ == '__main__':
    app.run(debug=True)