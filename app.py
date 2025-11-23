from flask import Flask, render_template, request, redirect, session, jsonify
import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "your_secret_key"

# MySQL Connection
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="1234",
    database="chatbot_db"
)
cursor = db.cursor(dictionary=True)

# Home Page
@app.route("/")
def home():
    return render_template("home.html")

# Register
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        email = request.form["email"].strip().lower()
        password = generate_password_hash(request.form["password"])

        try:
            cursor.execute("INSERT INTO users (username, email, password) VALUES (%s, %s, %s)",
                           (username, email, password))
            db.commit()
            return redirect("/signin")
        except Exception as e:
            # Log the exception and show a friendly message
            print(f"Register error: {e}")
            return render_template('register.html', error='Could not register user. Maybe the email is already used.')
    return render_template("register.html")

# Signin
@app.route("/signin", methods=["GET", "POST"])
def signin():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        cursor.execute("SELECT * FROM users WHERE email=%s", (email,))
        user = cursor.fetchone()

        if not user:
            return render_template('signin.html', error='User not found. Please register first.')

        if check_password_hash(user["password"], password):
            session["user"] = user["username"]
            return redirect("/main")
        else:
            return render_template('signin.html', error='Invalid credentials. Please check your email and password.')
    return render_template("signin.html")

# Main Page (after login)
@app.route("/main")
def main():
    if "user" in session:
        return render_template("main.html", username=session["user"])
    return redirect("/signin")


@app.route('/mockup')
def mockup():
    return render_template('mockup.html')


# Logout
@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect("/")

# Chat endpoint to connect to Rasa
import requests

@app.route("/chat", methods=["POST"]) 
def chat(): 
    raw_message = request.json.get("message", "")
    # Normalize incoming message: strip whitespace and surrounding quotes (straight or curly)
    if isinstance(raw_message, str):
        user_message = raw_message.strip()
        # Replace curly quotes with straight quotes
        user_message = user_message.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")
        # Remove a single pair of surrounding quotes if present
        if (user_message.startswith('"') and user_message.endswith('"')) or (
            user_message.startswith("'") and user_message.endswith("'")
        ):
            user_message = user_message[1:-1].strip()
    else:
        user_message = str(raw_message)

    rasa_url = "http://localhost:5006/webhooks/rest/webhook"  # Updated port to 5006 
    payload = {"sender": session.get("user", "user"), "message": user_message} 
    try: 
        print(f"/chat received: sender={payload['sender']} message={user_message}") 
        # Debug: log NLU prediction (intent + confidence)
        try:
            parse_resp = requests.post("http://localhost:5006/model/parse", json={"text": user_message}, timeout=5)
            if parse_resp.status_code == 200:
                parsed = parse_resp.json()
                top_intent = parsed.get("intent", {}).get("name")
                conf = parsed.get("intent", {}).get("confidence")
                print(f"NLU parse -> intent={top_intent} confidence={conf}")
            else:
                print(f"/model/parse status {parse_resp.status_code}: {parse_resp.text}")
        except Exception as pe:
            print(f"/model/parse error: {pe}")
        response = requests.post(rasa_url, json=payload, timeout=10) 
        if response.status_code != 200: 
            print(f"Rasa returned status {response.status_code}: {response.text}") 
            return jsonify({"reply": "Sorry, I couldn't reach the bot right now."}), 502 
        bot_responses = response.json() 
        # Rasa may return multiple messages, join them 
        bot_reply = " ".join([r.get("text", "") for r in bot_responses]) 
        print(f"/chat reply: {bot_reply}") 
        return jsonify({"reply": bot_reply}) 
    except Exception as e: 
        print(f"/chat error: {e}") 
        return jsonify({"reply": f"Error: {str(e)}"}), 500

if __name__ == "__main__":
    app.run(debug=True)
