# LogSign_Doctors.py
import mysql.connector
import re
from datetime import datetime

DB_CFG = {
    "host": "localhost",
    "user": "root",
    "passwd": "admin123",
    "database": "nexora_medassist"
}

conn = mysql.connector.connect(**DB_CFG)
cursor = conn.cursor()

# --------------------------- Ensure tables exist --------------------------- #
cursor.execute("""
CREATE TABLE IF NOT EXISTS doctors (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(255) UNIQUE,
    email VARCHAR(255) UNIQUE,
    password VARCHAR(255),
    city VARCHAR(255)
)
""")
cursor.execute("""
CREATE TABLE IF NOT EXISTS Login_done_doctor (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(255),
    email VARCHAR(255),
    city VARCHAR(255),
    login_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")
conn.commit()

# --------------------------- Helper Functions --------------------------- #
def validate_email(email):
    """Validate Gmail format"""
    pattern = r"^[a-zA-Z0-9._%+-]+@gmail\.com$"
    return re.match(pattern, email)

def email_exists(email):
    cursor.execute("SELECT * FROM doctors WHERE email=%s", (email,))
    return cursor.fetchone() is not None

# --------------------------- API-ready Functions --------------------------- #
def signup(username, email, password, city):
    """Signup doctor via frontend data"""
    if not validate_email(email):
        return {"status": "error", "message": "Invalid Gmail address!"}

    if email_exists(email):
        return {"status": "error", "message": "Email already exists. Try login."}

    try:
        cursor.execute(
            "INSERT INTO doctors (username, email, password, city) VALUES (%s,%s,%s,%s)",
            (username, email, password, city)
        )
        conn.commit()

        cursor.execute(
            "INSERT INTO Login_done_doctor (username, email, city) VALUES (%s,%s,%s)",
            (username, email, city)
        )
        conn.commit()

        return {"status": "success", "message": f"Account created successfully for Dr. {username}!"}
    except mysql.connector.IntegrityError as e:
        return {"status": "error", "message": str(e)}

def login(username=None, email=None, password=None):
    """Login doctor via username/password OR Gmail + password"""
    if email:
        if not validate_email(email):
            return {"status": "error", "message": "Invalid Gmail address!"}
        cursor.execute("SELECT * FROM doctors WHERE email=%s AND password=%s", (email, password))
    elif username:
        cursor.execute("SELECT * FROM doctors WHERE username=%s AND password=%s", (username, password))
    else:
        return {"status": "error", "message": "Username or Email required"}

    result = cursor.fetchone()
    if result:
        cursor.execute(
            "INSERT INTO Login_done_doctor (username, email, city) VALUES (%s,%s,%s)",
            (result[1], result[2], result[4])
        )
        conn.commit()
        user_info = {"id": result[0], "username": result[1], "email": result[2], "city": result[4]}
        return {"status": "success", "message": "Login successful!", "user": user_info}
    else:
        return {"status": "error", "message": "Invalid credentials. Try again."}

# --------------------------- Close Connection --------------------------- #
def close_connection():
    cursor.close()
    conn.close()

# --------------------------- Optional Testing --------------------------- #
if __name__ == "__main__":
    # Test API-style calls
    print(signup("DrTest", "drtest@gmail.com", "1234", "Mumbai"))
    print(login(email="drtest@gmail.com", password="1234"))
