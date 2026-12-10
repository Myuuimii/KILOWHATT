
import os
import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "kilowhatt.db")

app = Flask(
    __name__,
    template_folder="HTMLTEMPLATES",
    static_folder="CSSWEBSTYLE",
    static_url_path="/CSSWEBSTYLE"
)

app.secret_key = "kilowhatt-secret-key"


def get_db():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    with get_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS calculations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                previous_reading REAL NOT NULL,
                current_reading REAL NOT NULL,
                consumption REAL NOT NULL,
                rate REAL NOT NULL,
                total_bill REAL NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        db.commit()


@app.route("/")
def home():
    return render_template("home.html")


@app.route("/dashboard", methods=["GET", "POST"])
def dashboard():
    result = None

    if request.method == "POST":
        try:
            previous = float(request.form["previous_reading"])
            current = float(request.form["current_reading"])
            rate = float(request.form["rate"])

            if previous < 0 or current < 0 or rate < 0:
                raise ValueError("Values cannot be negative.")

            if current < previous:
                flash("Current reading cannot be lower than previous reading.", "error")
                return render_template("dashboard.html")

            # Electricity consumption
            consumption = current - previous

            # Estimated electricity bill
            total_bill = consumption * rate

            date = datetime.now().strftime("%B %d, %Y - %I:%M %p")

            with get_db() as db:
                cursor = db.execute("""
                    INSERT INTO calculations
                    (previous_reading, current_reading, consumption,
                     rate, total_bill, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (previous, current, consumption, rate, total_bill, date))

                db.commit()
                result_id = cursor.lastrowid

            return redirect(url_for("dashboard", result=result_id))

        except (ValueError, TypeError):
            flash("Please enter valid numbers in all fields.", "error")

    result_id = request.args.get("result")

    if result_id:
        with get_db() as db:
            result = db.execute(
                "SELECT * FROM calculations WHERE id = ?",
                (result_id,)
            ).fetchone()

    return render_template("dashboard.html", result=result)


@app.route("/history")
def history():
    with get_db() as db:
        records = db.execute(
            "SELECT * FROM calculations ORDER BY id DESC"
        ).fetchall()

    return render_template("history.html", records=records)


@app.route("/history/clear", methods=["POST"])
def clear_history():
    with get_db() as db:
        db.execute("DELETE FROM calculations")
        db.commit()

    flash("History cleared successfully!", "success")
    return redirect(url_for("history"))


if __name__ == "__main__":
    initialize_database()
    app.run(debug=True)
