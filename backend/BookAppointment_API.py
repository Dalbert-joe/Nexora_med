# backend/BookAppointment_API.py
import mysql.connector
from datetime import datetime
from flask import Flask, request, jsonify

app = Flask(__name__)

DB_CFG = {"host":"localhost","user":"root","passwd":"admin123","database":"nexora_medassist"}
SLOTS = ["Morning", "Afternoon", "Evening", "Night"]

# 1️⃣ List hospitals by city
@app.route("/api/hospitals", methods=["GET"])
def list_hospitals():
    city_filter = request.args.get("city", "")
    conn = mysql.connector.connect(**DB_CFG)
    cursor = conn.cursor()
    if city_filter:
        cursor.execute("SELECT id, name, city FROM hospitals WHERE city LIKE %s", (f"%{city_filter}%",))
    else:
        cursor.execute("SELECT id, name, city FROM hospitals")
    res = cursor.fetchall()
    cursor.close()
    conn.close()
    hospitals = [{"id": hid, "name": name, "city": city} for hid, name, city in res]
    return jsonify({"status":"success", "hospitals": hospitals})

# 2️⃣ Book appointment with chatbox note
@app.route("/api/book", methods=["POST"])
def book_appointment():
    data = request.json
    required_fields = ["hospital_name", "username", "age", "sex", "issue", "date", "session", "note", "city", "contact_email"]
    for f in required_fields:
        if f not in data:
            return jsonify({"status":"error","message":f"Missing field: {f}"}), 400

    # Connect and insert into DB
    conn = mysql.connector.connect(**DB_CFG)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO BookForHosp (hospital, username, age, sex, issue, date, session, note, city, contact_email)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """, (
        data["hospital_name"], data["username"], data["age"], data["sex"],
        data["issue"], data["date"], data["session"], data["note"],  # note comes from frontend chatbox
        data["city"], data["contact_email"]
    ))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"status":"success","message":"Booking confirmed."})

# 3️⃣ List available sessions
@app.route("/api/sessions", methods=["GET"])
def list_sessions():
    return jsonify({"status":"success","sessions": SLOTS})

# Run Flask API
if __name__ == "__main__":
    app.run(debug=True, port=5000)
