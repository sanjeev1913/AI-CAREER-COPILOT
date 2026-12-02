import json
import os

from dotenv import load_dotenv
from flask import Flask, redirect, render_template, request, session

from ai import analyze_resume, extract_text_from_file
from db import Base, SessionLocal, engine, ensure_schema
import models

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY") or "dev-change-this-secret-key"

Base.metadata.create_all(bind=engine)
ensure_schema()


def _resolve_input_text(pasted_text: str | None, uploaded_file, label: str) -> tuple[str | None, str | None]:
    """Return text from an uploaded file if provided, otherwise from pasted text."""
    if uploaded_file and uploaded_file.filename:
        extracted, err = extract_text_from_file(uploaded_file)
        if err:
            return None, f"{label}: {err}"
        return extracted, None
    return (pasted_text or "").strip(), None


@app.route("/")
def home():
    if "user" in session:
        return redirect("/dashboard")
    return redirect("/login")


@app.route("/signup", methods=["GET", "POST"])
def signup():
    error = None
    if request.method == "POST":
        email = (request.form.get("email") or "").strip()
        password = request.form.get("password") or ""

        if not email or len(password) < 6:
            return render_template("signup.html", error="Please provide an email and a password of at least 6 characters.")

        db = SessionLocal()
        try:
            existing_user = db.query(models.User).filter_by(email=email).first()
            if existing_user:
                return render_template("signup.html", error="User already exists.")

            user = models.User(email=email, password=password)
            db.add(user)
            db.commit()
            return redirect("/login")
        finally:
            db.close()

    return render_template("signup.html", error=error)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = (request.form.get("email") or "").strip()
        password = request.form.get("password") or ""

        db = SessionLocal()
        try:
            user = db.query(models.User).filter_by(email=email, password=password).first()
            if user:
                session["user"] = user.email
                return redirect("/dashboard")
            return render_template("login.html", error="Invalid email or password.")
        finally:
            db.close()

    return render_template("login.html")


@app.route("/dashboard", methods=["GET", "POST"])
def dashboard():
    if "user" not in session:
        return redirect("/login")

    result = None
    jd_text = ""
    resume_text = ""

    if request.method == "POST":
        jd_text, jd_err = _resolve_input_text(
            request.form.get("jd_text"),
            request.files.get("jd_file"),
            "Job Description",
        )
        resume_text, resume_err = _resolve_input_text(
            request.form.get("resume_text"),
            request.files.get("resume_file"),
            "Resume",
        )

        if jd_err or resume_err:
            result = {"error": jd_err or resume_err}
            jd_text = jd_text or (request.form.get("jd_text") or "").strip()
            resume_text = resume_text or (request.form.get("resume_text") or "").strip()
        elif not jd_text or not resume_text:
            result = {
                "error": "Please provide both a Job Description and a Resume (paste text or upload PDF/DOCX/image)."
            }
        else:
            result = analyze_resume(resume_text, jd_text)
            if "error" not in result:
                db = SessionLocal()
                try:
                    user = db.query(models.User).filter_by(email=session["user"]).first()
                    if not user:
                        return redirect("/logout")

                    report = models.Report(
                        user_id=user.id,
                        jd_text=jd_text,
                        resume_text=resume_text,
                        result=json.dumps(result),
                    )
                    db.add(report)
                    db.commit()
                except Exception as exc:
                    result = {"error": f"Database error: {str(exc)}"}
                finally:
                    db.close()

    return render_template(
        "dashboard.html",
        user=session["user"],
        result=result,
        jd_text=jd_text,
        resume_text=resume_text,
    )


@app.route("/history")
def history():
    if "user" not in session:
        return redirect("/login")

    db = SessionLocal()
    try:
        user = db.query(models.User).filter_by(email=session["user"]).first()
        if not user:
            return redirect("/logout")

        reports = (
            db.query(models.Report)
            .filter_by(user_id=user.id)
            .order_by(models.Report.id.desc())
            .all()
        )

        passed_reports = []
        for r in reports:
            try:
                parsed_result = json.loads(r.result)
            except (TypeError, json.JSONDecodeError):
                parsed_result = {}

            passed_reports.append(
                {
                    "id": r.id,
                    "jd": r.jd_text or "",
                    "resume": r.resume_text or "",
                    "result": parsed_result,
                }
            )
    finally:
        db.close()

    return render_template("history.html", reports=passed_reports)


@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        email = (request.form.get("email") or "").strip()
        db = SessionLocal()
        try:
            existing_user = db.query(models.User).filter_by(email=email).first()
            if not existing_user:
                return render_template("Forget_Password.html", error="User not found.")
            return render_template(
                "Forget_Password.html",
                message="Password reset instructions have been queued for your email.",
            )
        finally:
            db.close()

    return render_template("Forget_Password.html")


@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect("/login")


if __name__ == "__main__":
    app.run(debug=True)
