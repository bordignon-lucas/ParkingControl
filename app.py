"""ParkingControl: cadastro e controle de estacionamento com Flask e SQLite."""

import os
import re
import sqlite3
from datetime import datetime
from math import ceil
from pathlib import Path

from flask import Flask, abort, flash, g, redirect, render_template, request, url_for


PASTA_PROJETO = Path(__file__).resolve().parent
BANCO_PADRAO = PASTA_PROJETO / "instance" / "parking.db"
FORMATO_PLACA = re.compile(r"^[A-Z]{3}[0-9][A-Z0-9][0-9]{2}$")


def normalizar_placa(placa):
    """Remove hífens e espaços e converte a placa para maiúsculas."""
    return re.sub(r"[^A-Z0-9]", "", (placa or "").upper())


def formatar_reais(centavos):
    valor = f"R$ {centavos / 100:,.2f}"
    return valor.replace(",", "X").replace(".", ",").replace("X", ".")


def calcular_cobranca(entrada, saida, preco_hora=500):
    """Cobra no mínimo uma hora e arredonda horas iniciadas para cima."""
    segundos = max(0, (saida - entrada).total_seconds())
    horas = max(1, ceil(segundos / 3600))
    return horas, horas * preco_hora


def create_app(config=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.getenv("SECRET_KEY", "dev-change-in-production"),
        DATABASE=str(BANCO_PADRAO),
        PRICE_PER_HOUR=500,
    )
    if config:
        app.config.update(config)

    def db():
        """Abre uma conexão por requisição e ativa as chaves estrangeiras."""
        if "db" not in g:
            Path(app.config["DATABASE"]).parent.mkdir(parents=True, exist_ok=True)
            g.db = sqlite3.connect(app.config["DATABASE"])
            g.db.row_factory = sqlite3.Row
            g.db.execute("PRAGMA foreign_keys=ON")
        return g.db

    @app.teardown_appcontext
    def fechar_banco(_erro):
        conexao = g.pop("db", None)
        if conexao is not None:
            conexao.close()

    def init_db():
        script = (PASTA_PROJETO / "schema.sql").read_text(encoding="utf-8")
        db().executescript(script)
        db().commit()

    # Compatibilidade com os testes já usados no projeto.
    app.init_db = init_db
    app.get_db = db
    app.jinja_env.filters["brl"] = formatar_reais

    @app.route("/")
    def dashboard():
        total = db().execute(
            "SELECT COUNT(*) AS total FROM vagas WHERE ativa=1"
        ).fetchone()["total"]
        ativos = db().execute("""
            SELECT p.id, p.entrada, v.placa, v.modelo, a.numero AS vaga
            FROM permanencias p
            JOIN veiculos v ON v.id = p.veiculo_id
            JOIN vagas a ON a.id = p.vaga_id
            WHERE p.saida IS NULL
            ORDER BY p.entrada DESC
        """).fetchall()
        receita = db().execute("""
            SELECT COALESCE(SUM(valor_centavos), 0) AS total
            FROM permanencias
            WHERE date(saida) = date('now', 'localtime')
        """).fetchone()["total"]
        return render_template(
            "dashboard.html", ativos=ativos, total=total,
            livres=max(0, total - len(ativos)), receita=receita,
        )

    @app.route("/veiculos")
    def vehicles():
        veiculos = db().execute("SELECT * FROM veiculos ORDER BY id DESC").fetchall()
        return render_template("veiculos.html", items=veiculos)

    @app.route("/veiculos/novo", methods=["GET", "POST"])
    @app.route("/veiculos/<int:vid>/editar", methods=["GET", "POST"])
    def vehicle_form(vid=None):
        veiculo = db().execute(
            "SELECT * FROM veiculos WHERE id=?", (vid,)
        ).fetchone() if vid else None
        if vid and veiculo is None:
            abort(404)

        if request.method == "POST":
            placa = normalizar_placa(request.form.get("placa"))
            modelo = request.form.get("modelo", "").strip()
            cor = request.form.get("cor", "").strip()
            proprietario = request.form.get("proprietario", "").strip()

            if not FORMATO_PLACA.fullmatch(placa) or not modelo:
                flash("Informe placa válida (ABC1D23) e modelo.", "danger")
            else:
                try:
                    dados = (placa, modelo, cor, proprietario)
                    if vid:
                        db().execute("""
                            UPDATE veiculos SET placa=?, modelo=?, cor=?, proprietario=?
                            WHERE id=?
                        """, (*dados, vid))
                    else:
                        db().execute("""
                            INSERT INTO veiculos (placa, modelo, cor, proprietario)
                            VALUES (?, ?, ?, ?)
                        """, dados)
                    db().commit()
                    flash("Veículo salvo.", "success")
                    return redirect(url_for("vehicles"))
                except sqlite3.IntegrityError:
                    db().rollback()
                    flash("Placa já cadastrada.", "danger")

        return render_template("veiculo_form.html", item=veiculo)

    @app.post("/veiculos/<int:vid>/excluir")
    def delete_vehicle(vid):
        try:
            resultado = db().execute("""
                DELETE FROM veiculos WHERE id=?
                AND NOT EXISTS (
                    SELECT 1 FROM permanencias WHERE veiculo_id=?
                )
            """, (vid, vid))
            db().commit()
            if resultado.rowcount:
                flash("Veículo excluído.", "success")
            else:
                flash("Não é possível excluir veículo com histórico de permanências.", "warning")
        except sqlite3.IntegrityError:
            db().rollback()
            flash("Veículo possui registros vinculados.", "warning")
        return redirect(url_for("vehicles"))

    @app.route("/vagas")
    def spaces():
        vagas = db().execute("""
            SELECT a.*, EXISTS (
                SELECT 1 FROM permanencias p
                WHERE p.vaga_id=a.id AND p.saida IS NULL
            ) AS ocupada
            FROM vagas a ORDER BY a.numero
        """).fetchall()
        return render_template("vagas.html", items=vagas)

    @app.post("/vagas/nova")
    def new_space():
        numero = request.form.get("numero", "").strip().upper()[:20]
        if not numero:
            flash("Informe o número da vaga.", "danger")
        else:
            try:
                db().execute("INSERT INTO vagas (numero) VALUES (?)", (numero,))
                db().commit()
                flash("Vaga criada.", "success")
            except sqlite3.IntegrityError:
                db().rollback()
                flash("Número de vaga duplicado.", "danger")
        return redirect(url_for("spaces"))

    @app.post("/vagas/<int:sid>/editar")
    def edit_space(sid):
        numero = request.form.get("numero", "").strip().upper()[:20]
        if not numero:
            flash("Número obrigatório.", "danger")
        else:
            try:
                db().execute("UPDATE vagas SET numero=? WHERE id=?", (numero, sid))
                db().commit()
                flash("Vaga atualizada.", "success")
            except sqlite3.IntegrityError:
                db().rollback()
                flash("Número já utilizado.", "danger")
        return redirect(url_for("spaces"))

    @app.post("/vagas/<int:sid>/excluir")
    def delete_space(sid):
        resultado = db().execute("""
            DELETE FROM vagas WHERE id=?
            AND NOT EXISTS (SELECT 1 FROM permanencias WHERE vaga_id=?)
        """, (sid, sid))
        db().commit()
        if resultado.rowcount:
            flash("Vaga excluída.", "success")
        else:
            flash("Vaga possui histórico e não pode ser excluída.", "warning")
        return redirect(url_for("spaces"))

    @app.route("/entrada", methods=["GET", "POST"])
    def entry():
        if request.method == "POST":
            veiculo_id = request.form.get("veiculo_id", type=int)
            vaga_id = request.form.get("vaga_id", type=int)

            if not veiculo_id or not vaga_id:
                flash("Escolha veículo e vaga.", "danger")
            else:
                try:
                    resultado = db().execute("""
                        INSERT INTO permanencias (veiculo_id, vaga_id, entrada)
                        SELECT ?, ?, ?
                        WHERE EXISTS (SELECT 1 FROM veiculos WHERE id=?)
                        AND EXISTS (SELECT 1 FROM vagas WHERE id=? AND ativa=1)
                    """, (
                        veiculo_id, vaga_id,
                        datetime.now().isoformat(timespec="seconds"),
                        veiculo_id, vaga_id,
                    ))
                    if resultado.rowcount == 0:
                        raise ValueError("Veículo ou vaga inválidos.")
                    db().commit()
                    flash("Entrada registrada.", "success")
                    return redirect(url_for("dashboard"))
                except (sqlite3.IntegrityError, ValueError):
                    db().rollback()
                    flash("Veículo ou vaga já ocupados, ou seleção inválida.", "danger")

        veiculos = db().execute("""
            SELECT id, placa, modelo FROM veiculos
            WHERE id NOT IN (
                SELECT veiculo_id FROM permanencias WHERE saida IS NULL
            ) ORDER BY placa
        """).fetchall()
        vagas = db().execute("""
            SELECT id, numero FROM vagas WHERE ativa=1
            AND id NOT IN (
                SELECT vaga_id FROM permanencias WHERE saida IS NULL
            ) ORDER BY numero
        """).fetchall()
        return render_template("entrada.html", veiculos=veiculos, vagas=vagas)

    @app.post("/saida/<int:pid>")
    def exit_vehicle(pid):
        registro = db().execute(
            "SELECT * FROM permanencias WHERE id=? AND saida IS NULL", (pid,)
        ).fetchone()
        if registro is None:
            abort(404)

        saida = datetime.now()
        entrada = datetime.fromisoformat(registro["entrada"])
        horas, valor = calcular_cobranca(
            entrada, saida, app.config["PRICE_PER_HOUR"]
        )
        db().execute("""
            UPDATE permanencias SET saida=?, valor_centavos=?
            WHERE id=? AND saida IS NULL
        """, (saida.isoformat(timespec="seconds"), valor, pid))
        db().commit()
        flash(
            f"Saída registrada. Total: {formatar_reais(valor)} ({horas} hora(s)).",
            "success",
        )
        return redirect(url_for("dashboard"))

    @app.route("/historico")
    def history():
        placa = normalizar_placa(request.args.get("placa", ""))
        data = request.args.get("data", "")
        consulta = """
            SELECT p.*, v.placa, v.modelo, a.numero AS vaga
            FROM permanencias p
            JOIN veiculos v ON v.id=p.veiculo_id
            JOIN vagas a ON a.id=p.vaga_id
            WHERE 1=1
        """
        parametros = []
        if placa:
            consulta += " AND v.placa LIKE ?"
            parametros.append(f"%{placa}%")
        if data:
            consulta += " AND date(p.entrada)=?"
            parametros.append(data)
        consulta += " ORDER BY p.entrada DESC LIMIT 500"
        registros = db().execute(consulta, parametros).fetchall()
        return render_template(
            "historico.html", items=registros, placa=placa, data=data
        )

    @app.cli.command("init-db")
    def init_command():
        init_db()
        print("Banco de dados inicializado.")

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG") == "1")
