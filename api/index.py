import os
import psycopg2
from psycopg2.extras import RealDictCursor
from flask import Flask, request, jsonify

app = Flask(__name__)

# Pega a URL do banco nas variáveis de ambiente da Vercel
DATABASE_URL = os.environ.get("DATABASE_URL")


def get_db():
    if not DATABASE_URL:
        raise RuntimeError("A variável DATABASE_URL não foi configurada.")
    return psycopg2.connect(DATABASE_URL, cursor_factory=RealDictCursor)


def init_db():
    conn = get_db()
    with conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS jogadores (
                id SERIAL PRIMARY KEY,
                nome VARCHAR(20) UNIQUE NOT NULL,
                criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
    conn.commit()
    conn.close()


# Libera CORS (equivalente aos headers Access-Control-Allow-* do seu código)
@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, DELETE, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return response


@app.route("/api/jogadores", methods=["GET", "POST", "OPTIONS"])
def jogadores():
    if request.method == "OPTIONS":
        return ("", 204)

    init_db()

    if request.method == "GET":
        conn = get_db()
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id, nome, TO_CHAR(criado_em, 'YYYY-MM-DD HH24:MI:SS') AS criado_em
                FROM jogadores
                ORDER BY LOWER(nome)
            """)
            lista = cur.fetchall()
        conn.close()
        return jsonify({"jogadores": lista})

    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        nome = (data.get("nome") or "").strip()

        if not nome:
            return jsonify({"erro": "Nome obrigatório"}), 400
        if len(nome) < 2:
            return jsonify({"erro": "Mínimo 2 letras"}), 400
        if len(nome) > 20:
            return jsonify({"erro": "Máximo 20 letras"}), 400

        conn = get_db()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO jogadores (nome)
                    VALUES (%s)
                    RETURNING id, nome, TO_CHAR(criado_em, 'YYYY-MM-DD HH24:MI:SS') AS criado_em
                    """,
                    (nome,),
                )
                jogador = cur.fetchone()
            conn.commit()
            conn.close()
            return jsonify({"ok": True, "jogador": jogador})
        except psycopg2.IntegrityError:
            conn.rollback()
            conn.close()
            return jsonify({"erro": "Nome já cadastrado"}), 409


@app.route("/api/jogadores/<int:jid>", methods=["DELETE", "OPTIONS"])
def deletar_jogador(jid):
    if request.method == "OPTIONS":
        return ("", 204)

    init_db()
    conn = get_db()
    with conn.cursor() as cur:
        cur.execute("DELETE FROM jogadores WHERE id = %s", (jid,))
        deletados = cur.rowcount
    conn.commit()
    conn.close()

    if deletados == 0:
        return jsonify({"erro": "Não encontrado"}), 404

    return jsonify({"ok": True, "id": jid})


# Para rodar localmente no VS Code (python api/index.py)
if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
