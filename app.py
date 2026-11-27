from flask import Flask, render_template, request, jsonify, session, redirect, url_for
import os
from resume_parser import extract_text_from_file
from matcher import ResumeMatcher

app = Flask(__name__)
app.secret_key = "resume_screener_secret_key"

matcher = ResumeMatcher()
UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

users = {}

@app.route("/")
def root():
    return redirect(url_for("home"))

@app.route("/home")
def home():
    theme = session.get("theme", "dark")
    return render_template("home.html", theme=theme, logged_in=session.get("logged_in", False))

@app.route("/register", methods=["GET", "POST"])
def register():
    theme = session.get("theme", "dark")
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "").strip()

        if not email or not password:
            return render_template("register.html", theme=theme, error="Please fill all fields")

        if email in users:
            return render_template("register.html", theme=theme, error="User already exists")

        users[email] = password
        session["logged_in"] = True
        session["user"] = email
        session["theme"] = session.get("theme", "dark")
        return redirect(url_for("dashboard"))

    return render_template("register.html", theme=theme)

@app.route("/login", methods=["GET", "POST"])
def login():
    theme = session.get("theme", "dark")
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "").strip()

        if email in users and users[email] == password:
            session["logged_in"] = True
            session["user"] = email
            session["theme"] = session.get("theme", "dark")
            return redirect(url_for("dashboard"))

        return render_template("login.html", theme=theme, error="Invalid email or password")

    return render_template("login.html", theme=theme)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

@app.route("/toggle-theme", methods=["POST"])
def toggle_theme():
    current = session.get("theme", "dark")
    session["theme"] = "light" if current == "dark" else "dark"
    return jsonify({"theme": session["theme"]})

@app.route("/dashboard")
def dashboard():
    if not session.get("logged_in"):
        return redirect(url_for("login"))
    theme = session.get("theme", "dark")
    return render_template("index.html", theme=theme, user=session.get("user", ""))

@app.route("/screen", methods=["POST"])
def screen_resume():
    if not session.get("logged_in"):
        return jsonify({"error": "Unauthorized"}), 401

    if "resume" not in request.files or "job_description" not in request.form:
        return jsonify({"error": "Missing resume or job description"}), 400

    resume_file = request.files["resume"]
    job_description = request.form["job_description"]

    if resume_file.filename == "":
        return jsonify({"error": "No resume selected"}), 400

    filepath = os.path.join(UPLOAD_FOLDER, resume_file.filename)
    resume_file.save(filepath)

    resume_text = extract_text_from_file(filepath)

    if not resume_text.strip():
        os.remove(filepath)
        return jsonify({"error": "Could not extract text from resume"}), 400

    result = matcher.calculate_match(resume_text, job_description)
    os.remove(filepath)

    return jsonify({
        "resume_name": resume_file.filename,
        **result
    })

if __name__ == "__main__":
    app.run(debug=True)