# backend/ShowBooks_API.py
import mysql.connector
from flask import Flask, request, jsonify

app = Flask(__name__)

DB_CFG = {"host":"localhost","user":"root","passwd":"admin123","database":"nexora_medassist"}

# 1️⃣ List all hospitals (for frontend dropdown/buttons)
@app.route("/api/hospitals", methods=["GET"])
def get_hospitals():
    conn = mysql.connector.connect(**DB_CFG)
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT name, city FROM hospitals")
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    hospitals = [{"name": name, "city": city} for name, city in rows]
    return jsonify({"status":"success", "hospitals": hospitals})

# 2️⃣ Fetch bookings for a hospital and session
@app.route("/api/bookings", methods=["GET"])
def fetch_bookings():
    hospital = request.args.get("hospital")
    session = request.args.get("session")
    if not hospital or not session:
        return jsonify({"status":"error","message":"Missing hospital or session"}), 400

    conn = mysql.connector.connect(**DB_CFG)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, username, issue, age, sex, contact_email, note, date
        FROM BookForHosp
        WHERE hospital=%s AND session=%s
        ORDER BY booking_time ASC
    """, (hospital, session))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()

    bookings = []
    for row in rows:
        bookings.append({
            "token": row[0],
            "name": row[1],
            "issue": row[2],
            "age": row[3],
            "sex": row[4],
            "contact_email": row[5],
            "note": row[6],
            "date": row[7].strftime("%Y-%m-%d") if row[7] else ""
        })

    return jsonify({"status":"success", "bookings": bookings})

# Run Flask API
if __name__ == "__main__":
    app.run(debug=True, port=5001)
