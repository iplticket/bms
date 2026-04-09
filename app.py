from flask import Flask, render_template, request, redirect, session
import psycopg2
import psycopg2.extras
import os
import Response

app = Flask(__name__)
app.secret_key = "secret123"


# 🔌 DB CONNECTION
def get_db_connection():
    return psycopg2.connect(
        os.environ.get("DATABASE_URL"),
        cursor_factory=psycopg2.extras.RealDictCursor,
        connect_timeout=5
    )

@app.route('/loaderio-64d09bde1154b68f04aa00c6fd8ab7f0.txt')
def loaderio_verification():
    return Response(
        "loaderio-64d09bde1154b68f04aa00c6fd8ab7f0",
        mimetype='text/plain'
    )
    
# 🏠 HOME
@app.route("/")
def home():
    try:
        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("SELECT * FROM matches ORDER BY id DESC")
        matches = cur.fetchall()

        cur.close()
        conn.close()
    except Exception as e:
        print("HOME ERROR:", e)
        matches = []

    return render_template("index.html", matches=matches)


# 🔐 ADMIN LOGIN
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        if request.form["username"] == "admin" and request.form["password"] == "admin123":
            session["admin"] = True
            return redirect("/admin")
    return render_template("admin_login.html")


# ⚙️ ADMIN DASHBOARD
@app.route("/admin", methods=["GET", "POST"])
def admin_dashboard():
    if not session.get("admin"):
        return redirect("/admin/login")

    conn = get_db_connection()
    cur = conn.cursor()

    # ➕ ADD MATCH
    if request.method == "POST":
        try:
            cur.execute("""
                INSERT INTO matches 
                (team1, team2, team1_logo, team2_logo, date, time, stadium, city, stadium_image)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """, (
                request.form["team1"],
                request.form["team2"],
                request.form["team1_logo"],
                request.form["team2_logo"],
                request.form["date"],
                request.form["time"],
                request.form["stadium"],
                request.form["city"],
                request.form["stadium_image"]
            ))
            conn.commit()
        except Exception as e:
            print("ADD MATCH ERROR:", e)

        return redirect("/admin")

    # 📥 FETCH DATA
    cur.execute("SELECT * FROM matches ORDER BY id DESC")
    matches = cur.fetchall()

    cur.execute("SELECT * FROM stands")
    stands = cur.fetchall()

    cur.close()
    conn.close()

    return render_template("admin_dashboard.html", matches=matches, stands=stands)


# ➕ ADD STAND
@app.route("/add-stand", methods=["POST"])
def add_stand():
    conn = get_db_connection()
    cur = conn.cursor()

    try:
        match_id = int(request.form.get("match_id"))
        name = request.form.get("name")
        price = int(request.form.get("price"))

        cur.execute(
            "INSERT INTO stands (match_id, name, price) VALUES (%s,%s,%s)",
            (match_id, name, price)
        )
        conn.commit()

    except Exception as e:
        print("ADD STAND ERROR:", e)

    cur.close()
    conn.close()

    return redirect("/admin")


# 🎫 STANDS PAGE
@app.route("/stands/<int:match_id>")
def stands(match_id):
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("SELECT * FROM matches WHERE id=%s", (match_id,))
    match = cur.fetchone()

    if not match:
        cur.close()
        conn.close()
        return "❌ Match not found"

    cur.execute("SELECT * FROM stands WHERE match_id=%s", (match_id,))
    stands = cur.fetchall()

    cur.close()
    conn.close()

    return render_template("stands.html", match=match, stands=stands)


# 💾 SAVE BOOKING
@app.route("/save-booking", methods=["POST"])
def save_booking():
    conn = get_db_connection()
    cur = conn.cursor()

    try:
        match_id = int(request.form["match_id"])
        price = int(request.form["price"])
        seats = int(request.form["seats"])
        total = price * seats

        cur.execute("""
            INSERT INTO bookings 
            (match_id, stand, price, seats, name, email, phone, address)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
        """, (
            match_id,
            request.form["stand"],
            price,
            seats,
            request.form["name"],
            request.form["email"],
            request.form["phone"],
            request.form["address"]
        ))

        conn.commit()

        cur.execute("SELECT * FROM bookings ORDER BY id DESC LIMIT 1")
        booking = cur.fetchone()

        cur.execute("SELECT * FROM matches WHERE id=%s", (match_id,))
        match = cur.fetchone()

    except Exception as e:
        print("BOOKING ERROR:", e)
        booking = None
        match = None
        total = 0

    cur.close()
    conn.close()

    return render_template("payment.html", booking=booking, match=match, total=total)


# 🗑 DELETE MATCH
@app.route("/delete-match/<int:id>")
def delete_match(id):
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("DELETE FROM stands WHERE match_id=%s", (id,))
    cur.execute("DELETE FROM matches WHERE id=%s", (id,))

    conn.commit()

    cur.close()
    conn.close()

    return redirect("/admin")


# 🗑 DELETE STAND
@app.route("/delete-stand/<int:id>")
def delete_stand(id):
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("DELETE FROM stands WHERE id=%s", (id,))

    conn.commit()

    cur.close()
    conn.close()

    return redirect("/admin")


# 🚪 LOGOUT
@app.route("/admin/logout")
def logout():
    session.clear()
    return redirect("/")


# ▶️ RUN (LOCAL ONLY)
if __name__ == "__main__":
    app.run(debug=True)
