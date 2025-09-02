# backend/Reason.py
import os
import google.generativeai as genai

# ==========================
# CONFIGURE GEMINI AI
# ==========================
API_KEY = os.environ.get("GEMINI_API_KEY") or "AIzaSyDym3m9_ThrdIMzT9kbmKSW5U-rA5DKpqw"
genai.configure(api_key=API_KEY)
model = genai.GenerativeModel("gemini-1.5-flash")


# ==========================
# HELPER FUNCTION
# ==========================
def get_reason_and_doctor(issue, probability, symptoms, duration="", medications="", age="", sex=""):
    """
    Uses AI to give reasoning & doctor recommendation dynamically.
    Returns a string with reason + suggested doctor.
    """
    
    # Build prompt for AI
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
    3. Suggest the most appropriate specialist doctor (e.g., dermatologist, cardiologist, podiatrist, general physician).
    4. Keep the output short, clear, and user-friendly.
    Return output as plain text.
    """

    try:
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        return f"⚠️ AI Error: {e}"


# ==========================
# TEST RUN
# ==========================
if __name__ == "__main__":
    issue = input("Enter issue label (e.g., 'Fever'): ")
    probability = input("Enter probability (0-100): ")
    symptoms = input("Provide symptoms (comma-separated): ")
    duration = input("Duration (e.g., '3 days'): ")
    medications = input("Medications: ")
    age = input("Age: ")
    sex = input("Sex (Male/Female/Other): ")

    output = get_reason_and_doctor(issue, probability, symptoms, duration, medications, age, sex)
    print("\n--- AI Analysis ---")
    print(output)
