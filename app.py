from flask import Flask, render_template, request, redirect, session
import psycopg2
import psycopg2.extras
import os

app = Flask(__name__)
app.secret_key = "secret123"

# 🔌 PostgreSQL connection
def get_db_connection():
    conn = psycopg2.connect(
        os.environ.get("DATABASE_URL"),
        cursor_factory=psycopg2.extras.RealDictCursor
    )
    return conn


# 🏠 HOME
@app.route("/")
def home():
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("SELECT * FROM matches")
    matches = cur.fetchall()

    conn.close()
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

    if request.method == "POST":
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
        return redirect("/admin")

    cur.execute("SELECT * FROM matches")
    matches = cur.fetchall()

    cur.execute("SELECT * FROM stands")
    stands = cur.fetchall()

    conn.close()
    return render_template("admin_dashboard.html", matches=matches, stands=stands)


# ➕ ADD STAND
@app.route("/add-stand", methods=["POST"])
def add_stand():
    conn = get_db_connection()
    cur = conn.cursor()

    match_id = request.form.get("match_id")
    name = request.form.get("name")
    price = request.form.get("price")

    # 🛑 Basic validation
    if not match_id or not name or not price:
        return "❌ Missing data"

    try:
        cur.execute(
            "INSERT INTO stands (match_id, name, price) VALUES (%s,%s,%s)",
            (int(match_id), name, int(price))
        )
        conn.commit()
    except Exception as e:
        print("ERROR:", e)  # 👈 shows in Render logs
        return "❌ Error adding stand"

    conn.close()
    return redirect("/admin")

@app.route("/stands/<int:match_id>")
def stands(match_id):
    conn = get_db_connection()
    cur = conn.cursor()

    # Get match
    cur.execute("SELECT * FROM matches WHERE id=%s", (match_id,))
    match = cur.fetchone()

    if not match:
        return "❌ Match not found"

    # Get stands
    cur.execute("SELECT * FROM stands WHERE match_id=%s", (match_id,))
    stands = cur.fetchall()

    conn.close()

    return render_template("stands.html", match=match, stands=stands)


# 💾 SAVE BOOKING
@app.route("/save-booking", methods=["POST"])
def save_booking():
    conn = get_db_connection()
    cur = conn.cursor()

    price = int(request.form["price"])
    seats = int(request.form["seats"])
    total = price * seats

    cur.execute("""
        INSERT INTO bookings 
        (match_id, stand, price, seats, name, email, phone, address)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
    """, (
        request.form["match_id"],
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

    cur.execute("SELECT * FROM matches WHERE id=%s", (request.form["match_id"],))
    match = cur.fetchone()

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
    conn.close()

    return redirect("/admin")


# 🗑 DELETE STAND
@app.route("/delete-stand/<int:id>")
def delete_stand(id):
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("DELETE FROM stands WHERE id=%s", (id,))

    conn.commit()
    conn.close()

    return redirect("/admin")


# 🚪 LOGOUT
@app.route("/admin/logout")
def logout():
    session.clear()
    return redirect("/")

# 🧱 INIT DATABASE (RUN ONCE)
@app.route("/init-db")
def init_db():
    conn = get_db_connection()
    cur = conn.cursor()

    # MATCHES TABLE
    cur.execute("""
    CREATE TABLE IF NOT EXISTS matches (
        id SERIAL PRIMARY KEY,
        team1 TEXT,
        team2 TEXT,
        team1_logo TEXT,
        team2_logo TEXT,
        date TEXT,
        time TEXT,
        stadium TEXT,
        city TEXT,
        stadium_image TEXT
    );
    """)

    # STANDS TABLE
    cur.execute("""
    CREATE TABLE IF NOT EXISTS stands (
        id SERIAL PRIMARY KEY,
        match_id INTEGER,
        name TEXT,
        price INTEGER
    );
    """)

    # BOOKINGS TABLE (you forgot this earlier ⚠️)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS bookings (
        id SERIAL PRIMARY KEY,
        match_id INTEGER,
        stand TEXT,
        price INTEGER,
        seats INTEGER,
        name TEXT,
        email TEXT,
        phone TEXT,
        address TEXT
    );
    """)

    conn.commit()
    conn.close()

    return "✅ Tables created successfully!"


if __name__ == "__main__":
    app.run(debug=True)
