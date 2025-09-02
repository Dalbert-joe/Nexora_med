# backend/ShowBooks_Priority_API.py
import mysql.connector
from flask import Flask, request, jsonify
import google.generativeai as genai
import os

app = Flask(__name__)

DB_CFG = {"host":"localhost","user":"root","passwd":"admin123","database":"nexora_medassist"}

# Configure Gemini AI
API_KEY = os.environ.get("GEMINI_API_KEY") or "AIzaSyDym3m9_ThrdIMzT9kbmKSW5U-rA5DKpqw"
genai.configure(api_key=API_KEY)
model = genai.GenerativeModel("gemini-1.5-flash")

# Helper: Analyze priority using AI
def analyze_priority(issue, percentage, note=""):
    prompt = f"""
    You are a triage assistant for hospital bookings.
    Given the following booking details, assign a priority score (0-100) based on urgency:
    - Issue: {issue}
    - Probability/Severity percentage: {percentage}%
    - Note: {note if note else "None"}

    Return ONLY a number between 0-100 representing priority (higher = more urgent).
    """
    try:
        resp = model.generate_content(prompt)
        # Extract integer from response
        txt = resp.text.strip()
        num = "".join(c for c in txt if c.isdigit())
        return int(num) if num else int(percentage)  # fallback to percentage if parsing fails
    except:
        return int(percentage)  # fallback

# Endpoint: Fetch prioritized bookings
@app.route("/api/bookings/prioritized", methods=["GET"])
def fetch_prioritized_bookings():
    hospital = request.args.get("hospital")
    session = request.args.get("session")
    if not hospital or not session:
        return jsonify({"status":"error","message":"Missing hospital or session"}), 400

    # Fetch bookings from DB
    conn = mysql.connector.connect(**DB_CFG)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, username, issue, age, sex, contact_email, note, date, percentage
        FROM BookForHosp
        WHERE hospital=%s AND session=%s
    """, (hospital, session))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()

    bookings = []
    for row in rows:
        bid, username, issue, age, sex, contact, note, date, percentage = row
        priority_score = analyze_priority(issue, percentage or 50, note)
        bookings.append({
            "token": bid,
            "name": username,
            "issue": issue,
            "percentage": percentage or 50,
            "age": age,
            "sex": sex,
            "contact_email": contact,
            "note": note,
            "date": date.strftime("%Y-%m-%d") if date else "",
            "priority": priority_score
        })

    # Sort descending by priority
    bookings.sort(key=lambda x: x["priority"], reverse=True)

    return jsonify({"status":"success", "bookings": bookings})

if __name__ == "__main__":
    app.run(debug=True, port=5002)
