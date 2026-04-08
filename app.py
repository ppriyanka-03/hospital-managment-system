from flask import Flask, render_template, request, redirect, session
import sqlite3
import os

app = Flask(__name__)
app.secret_key = "hospital_secret"
DB_FILE = "hospital.db"

# ---------------- Database Setup ----------------
if not os.path.exists(DB_FILE):
    conn = sqlite3.connect(DB_FILE)
    conn.execute("""
    CREATE TABLE users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT,
        role TEXT
    )
    """)
    conn.execute("""
    CREATE TABLE appointments(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient TEXT,
        doctor TEXT,
        date TEXT,
        time TEXT,
        amount INTEGER
    )
    """)
    # Default admin
    conn.execute("INSERT INTO users(username,password,role) VALUES (?,?,?)", ("admin","admin","admin"))
    conn.commit()
    conn.close()

def get_db():
    return sqlite3.connect(DB_FILE)

# ---------------- LOGIN -----------------
@app.route("/", methods=["GET","POST"])
def login():
    if request.method=="POST":
        username = request.form["username"]
        password = request.form["password"]
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE username=? AND password=?", (username,password))
        user = cur.fetchone()
        conn.close()
        if user:
            session["user"] = username
            session["role"] = user[3]
            if user[3]=="admin":
                return redirect("/admin")
            return redirect("/dashboard")
        else:
            return "Invalid credentials!"
    return render_template("login.html")

# ---------------- REGISTER -----------------
@app.route("/register", methods=["GET","POST"])
def register():
    if request.method=="POST":
        username = request.form["username"]
        password = request.form["password"]
        conn = get_db()
        cur = conn.cursor()
        try:
            cur.execute("INSERT INTO users(username,password,role) VALUES (?,?,?)", (username,password,"patient"))
            conn.commit()
        except sqlite3.IntegrityError:
            conn.close()
            return "Username already exists!"
        conn.close()
        return redirect("/")
    return render_template("register.html")

# ---------------- DASHBOARD -----------------
@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect("/")
    return render_template("dashboard.html", user=session["user"])

# ---------------- BOOK APPOINTMENT -----------------
@app.route("/book", methods=["GET","POST"])
def book():
    if "user" not in session:
        return redirect("/")
    if request.method=="POST":
        doctor = request.form["doctor"]
        date = request.form["date"]
        time = request.form["time"]
        amount = 500  # fixed consultation fee
        session["appointment"] = (doctor,date,time,amount)
        return redirect("/payment")
    return render_template("book_appointment.html")

# ---------------- PAYMENT -----------------
@app.route("/payment", methods=["GET","POST"])
def payment():
    if "appointment" not in session:
        return redirect("/book")
    if request.method=="POST":
        doctor,date,time,amount = session["appointment"]
        patient = session["user"]
        conn = get_db()
        conn.execute("INSERT INTO appointments(patient,doctor,date,time,amount) VALUES (?,?,?,?,?)",
                     (patient,doctor,date,time,amount))
        conn.commit()
        conn.close()
        return redirect("/success")
    return render_template("payment.html", data=session["appointment"])

# ---------------- SUCCESS -----------------
@app.route("/success")
def success():
    return render_template("success.html")

# ---------------- ADMIN PANEL -----------------
@app.route("/admin")
def admin():
    if "role" not in session or session["role"]!="admin":
        return redirect("/")
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM appointments")
    appointments = cur.fetchall()
    conn.close()
    return render_template("admin.html", appointments=appointments)

# ---------------- LOGOUT -----------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

if __name__=="__main__":
    app.run(debug=True)
