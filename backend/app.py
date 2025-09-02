# app.py
from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import mysql.connector
import os, json, textwrap, re
from datetime import datetime
from PIL import Image
import google.generativeai as genai

# ========================
# CONFIGURATION
# ========================
app = Flask(__name__)
app.secret_key = os.urandom(24)

DB_CFG = {"host":"localhost","user":"root","passwd":"admin123","database":"nexora_medassist"}

# GEMINI AI CONFIG
API_KEY = os.environ.get("GEMINI_API_KEY") or "AIzaSyDym3m9_ThrdIMzT9kbmKSW5U-rA5DKpqw"
genai.configure(api_key=API_KEY)
model = genai.GenerativeModel("gemini-1.5-flash")

# SLOTS
SLOTS = ["Morning", "Afternoon", "Evening", "Night"]

# ========================
# DATABASE CONNECTION
# ========================
def get_db_connection():
    return mysql.connector.connect(**DB_CFG)

# ========================
# HELPER FUNCTIONS
# ========================
def validate_email(email):
    pattern = r"^[a-zA-Z0-9._%+-]+@gmail\.com$"
    return re.match(pattern, email)

def normalize_gender(input_str):
    s = input_str.lower()
    if any(x in s for x in ["male","m","boy","man"]):
        return "Male"
    elif any(x in s for x in ["female","f","girl","woman"]):
        return "Female"
    else:
        return "Other"

# ------------------------
# AI FUNCTIONS
# ------------------------
def analyze_image(image_path):
    try:
        img = Image.open(image_path).convert("RGB")
    except Exception as e:
        return f"⚠ Could not load image {image_path}: {e}"
    response = model.generate_content([
        "Look at this image. Identify the main problem or issue shown. Reply in one line like: Issue is: <description>",
        img
    ])
    return response.text.strip()

def generate_diagnosis(
    name, age, gender, preferred_language, symptoms, taking_pills, duration, known_conditions, pain_rating, images=[]
):
    gender = normalize_gender(gender)

    # Process images
    for img_path in images:
        issue = analyze_image(img_path)
        if issue:
            symptoms.append(issue)

    SYS_INSTRUCTIONS = textwrap.dedent(f"""
    You are a professional medical triage assistant.
    Respond in {preferred_language}.
    Patient info:
    - Name: {name}, Age: {age}, Gender: {gender}
    Symptoms: {', '.join(symptoms)}
    Pain rating: {pain_rating}/10
    Taking pills: {taking_pills}
    Duration: {duration}
    Known conditions: {known_conditions}

    CRITICAL:
    For each of the top five possible conditions, provide:
    1. Name
    2. Probability (0-100 integer, sum=100)
    3. Severity: low, moderate, high
    4. Urgency: see doctor immediately or monitor 2-3 days
    5. Reason: why this condition is suspected
    6. Recommended doctor type (e.g., dermatologist, cardiologist)
    
    Output STRICT JSON ONLY.
    """).strip()

    user_payload = {
        "symptoms": symptoms,
        "mandatory": {
            "taking_pills": taking_pills,
            "duration": duration,
            "known_conditions": known_conditions,
            "pain_rating": pain_rating
        }
    }

    prompt = textwrap.dedent(f"""
    TASK:
    Return the top five differential diagnoses with all required fields (name, prob, severity, urgency, reason, doctor).
    Strict JSON output only. Input data:
    {json.dumps(user_payload, ensure_ascii=False, indent=2)}
    """).strip()

    try:
        resp = model.generate_content([SYS_INSTRUCTIONS, prompt])
        raw = resp.text.strip()
        data = json.loads(raw)
        return {"status":"success", "conditions": data.get("conditions", [])}
    except Exception as e:
        return {"status":"error", "message": f"AI generation error: {e}", "raw_output": raw if 'raw' in locals() else ""}

def get_reason_and_doctor(issue, probability, symptoms, duration="", medications="", age="", sex=""):
    prompt = f"""
    Patient details:
    - Issue: {issue} ({probability}%)
    - Symptoms: {symptoms if symptoms else 'Not provided'}
    - Duration: {duration if duration else 'Not provided'}
    - Medications: {medications if medications else 'Not taking any'}
    - Age: {age if age else 'Unknown'}
    - Sex: {sex if sex else 'Unknown'}

    Task:
    1. Explain WHY this issue ({issue}) is suspected based on symptoms & details.
    2. If probability < 30%, explain why it might NOT be this issue.
    3. Suggest the most appropriate specialist doctor.
    Return output as plain text.
    """
    try:
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        return f"⚠️ AI Error: {e}"

def get_top_hospitals(city, condition):
    prompt = f"""
    Patient’s city: {city}
    Condition: {condition}

    Task: Without searching the web, provide 5 reputable hospitals in {city} that are well-known for treating {condition}.
    Output as a JSON array only: ["Hospital 1", "Hospital 2", "Hospital 3", "Hospital 4", "Hospital 5"]
    """
    try:
        resp = model.generate_content(prompt)
        hospitals = json.loads(resp.text.strip())
        if isinstance(hospitals, list) and len(hospitals) >= 5:
            return hospitals[:5]
        return hospitals
    except Exception as e:
        return []

def analyze_priority(issue, percentage, note=""):
    prompt = f"""
    You are a triage assistant for hospital bookings.
    Given the booking details, assign a priority score (0-100) based on urgency:
    - Issue: {issue}
    - Probability/Severity: {percentage}%
    - Note: {note if note else 'None'}
    Return ONLY a number between 0-100 (higher = more urgent).
    """
    try:
        resp = model.generate_content(prompt)
        txt = "".join(c for c in resp.text.strip() if c.isdigit())
        return int(txt) if txt else int(percentage)
    except:
        return int(percentage)

# ========================
# ROOT ROUTE
# ========================
@app.route("/")
def index():
    # Redirect to a login page (or just show a welcome message)
    return redirect(url_for("login_page"))

# Example login page route
@app.route("/login_page")
def login_page():
    return "Welcome to Nexora MedAssist! Please use /login_patient or /login_doctor endpoints."

# ========================
# PATIENT / DOCTOR ROUTES
# ========================
@app.route("/signup_patient", methods=["POST"])
def signup_patient():
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    username = data.get("username")
    email = data.get("email")
    password = data.get("password")
    city = data.get("city")
    if not validate_email(email):
        return jsonify({"status":"error","message":"Invalid Gmail"})
    cursor.execute("SELECT * FROM users WHERE email=%s", (email,))
    if cursor.fetchone():
        return jsonify({"status":"error","message":"Email exists"})
    cursor.execute("INSERT INTO users (username,email,password,city) VALUES (%s,%s,%s,%s)", (username,email,password,city))
    cursor.execute("INSERT INTO Login_done_patient (username,email,city) VALUES (%s,%s,%s)", (username,email,city))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"status":"success","message":"Patient account created"})

@app.route("/login_patient", methods=["POST"])
def login_patient():
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    username = data.get("username")
    email = data.get("email")
    password = data.get("password")
    if email:
        cursor.execute("SELECT * FROM users WHERE email=%s AND password=%s", (email,password))
    else:
        cursor.execute("SELECT * FROM users WHERE username=%s AND password=%s", (username,password))
    result = cursor.fetchone()
    if result:
        cursor.execute("INSERT INTO Login_done_patient (username,email,city) VALUES (%s,%s,%s)", (result[1],result[2],result[4]))
        conn.commit()
        session["user_type"]="patient"
        session["username"]=result[1]
        cursor.close()
        conn.close()
        return jsonify({"status":"success","message":"Login successful","user":{"id":result[0],"username":result[1],"email":result[2],"city":result[4]}})
    else:
        cursor.close()
        conn.close()
        return jsonify({"status":"error","message":"Invalid credentials"})

@app.route("/signup_doctor", methods=["POST"])
def signup_doctor():
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    username = data.get("username")
    email = data.get("email")
    password = data.get("password")
    city = data.get("city")
    if not validate_email(email):
        return jsonify({"status":"error","message":"Invalid Gmail"})
    cursor.execute("SELECT * FROM doctors WHERE email=%s", (email,))
    if cursor.fetchone():
        return jsonify({"status":"error","message":"Email exists"})
    cursor.execute("INSERT INTO doctors (username,email,password,city) VALUES (%s,%s,%s,%s)", (username,email,password,city))
    cursor.execute("INSERT INTO Login_done_doctor (username,email,city) VALUES (%s,%s,%s)", (username,email,city))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"status":"success","message":"Doctor account created"})

@app.route("/login_doctor", methods=["POST"])
def login_doctor():
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    username = data.get("username")
    email = data.get("email")
    password = data.get("password")
    if email:
        cursor.execute("SELECT * FROM doctors WHERE email=%s AND password=%s", (email,password))
    else:
        cursor.execute("SELECT * FROM doctors WHERE username=%s AND password=%s", (username,password))
    result = cursor.fetchone()
    if result:
        cursor.execute("INSERT INTO Login_done_doctor (username,email,city) VALUES (%s,%s,%s)", (result[1],result[2],result[4]))
        conn.commit()
        session["user_type"]="doctor"
        session["username"]=result[1]
        cursor.close()
        conn.close()
        return jsonify({"status":"success","message":"Login successful","user":{"id":result[0],"username":result[1],"email":result[2],"city":result[4]}})
    else:
        cursor.close()
        conn.close()
        return jsonify({"status":"error","message":"Invalid credentials"})

# ========================
# HOSPITAL ROUTES
# ========================
@app.route("/api/hospitals", methods=["GET"])
def list_hospitals():
    city_filter = request.args.get("city","")
    conn = get_db_connection()
    cursor = conn.cursor()
    if city_filter:
        cursor.execute("SELECT id,name,city FROM hospitals WHERE city LIKE %s", (f"%{city_filter}%",))
    else:
        cursor.execute("SELECT id,name,city FROM hospitals")
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    hospitals = [{"id":hid,"name":name,"city":city} for hid,name,city in rows]
    return jsonify({"status":"success","hospitals":hospitals})

# Add your other routes here (book_appointment, list_sessions, fetch_bookings, etc.) exactly as in your original code

# ========================
# MAIN
# ========================
if __name__ == "__main__":
    app.run(debug=True, port=5000)
