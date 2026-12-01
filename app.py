
import os
import secrets
import uuid
from pathlib import Path

from flask import Flask, render_template, redirect, url_for, flash, request
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from sqlalchemy import inspect, text

from models import db, User, Student
from forms import RegisterForm, LoginForm


# INITIALIZE FLASK
app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY") or secrets.token_hex(32)

app.config["SQLALCHEMY_DATABASE_URI"] = (
    "sqlite:///" + os.path.join(app.instance_path, "app.db").replace("\\", "/")
)

app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
app.config["UPLOAD_FOLDER"] = os.path.join(app.static_folder, "uploads")


# INITIALIZE DATABASE
os.makedirs(app.instance_path, exist_ok=True)

db.init_app(app)
CSRFProtect(app)


# INITIALIZE LOGIN MANAGER
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"


@login_manager.user_loader
def load_user(user_id):
    try:
        return db.session.get(User, int(user_id))
    except (TypeError, ValueError):
        return None


# CREATE DATABASE TABLES
with app.app_context():
    db.create_all()
    # Keep existing SQLite databases compatible with the expanded User model.
    columns = {column["name"] for column in inspect(db.engine).get_columns("users")}
    with db.engine.begin() as connection:
        if "role" not in columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN role VARCHAR(20) NOT NULL DEFAULT 'viewer'"))
        if "display_name" not in columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN display_name VARCHAR(100) NOT NULL DEFAULT ''"))
        if "profile_image" not in columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN profile_image VARCHAR(255)"))


# HOME PAGE
@app.route("/")
def home():
    return render_template("home.html")


# ABOUT PAGE
@app.route("/about")
def about():
    return render_template("about.html")


# CONTACT PAGE
@app.route("/contact")
def contact():
    return render_template("contact.html")


@app.errorhandler(404)
def page_not_found(error):
    return render_template("404.html"), 404


@app.errorhandler(413)
def upload_too_large(error):
    flash("The uploaded image must be 5 MB or smaller.", "error")
    return redirect(url_for("profile")), 413


# REGISTRATION
@app.route("/register", methods=["GET", "POST"])
def register():
    form = RegisterForm()

    if form.validate_on_submit():
        existing_user = db.session.execute(
            db.select(User).filter_by(email=form.email.data.strip().lower())
        ).scalar_one_or_none()

        if existing_user:
            flash("Email already registered.", "error")
            return render_template("register.html", form=form)

        hashed_password = generate_password_hash(form.password.data)

        new_user = User(
            email=form.email.data.strip().lower(),
            password=hashed_password,
            role="viewer",
            display_name=form.email.data.strip().split("@")[0][:100]
        )

        db.session.add(new_user)
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
            flash("Could not create the account. Please try again.", "error")
            return render_template("register.html", form=form)

        flash("Registration successful. You can now log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html", form=form)


# LOGIN
@app.route("/login", methods=["GET", "POST"])
def login():
    form = LoginForm()

    if form.validate_on_submit():
        user = db.session.execute(
            db.select(User).filter_by(email=form.email.data.strip().lower())
        ).scalar_one_or_none()

        if user and check_password_hash(user.password, form.password.data):
            login_user(user)
            flash("Login successful.", "success")
            return redirect(url_for("students"))

        flash("Invalid email or password.", "error")

    return render_template("login.html", form=form)


# LOGOUT
@app.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("You have logged out.", "success")
    return redirect(url_for("home"))


# STUDENT RECORDS
@app.route("/students")
@login_required
def students():
    student_list = db.session.execute(
        db.select(Student).order_by(Student.full_name)
    ).scalars().all()

    return render_template("students.html", students=student_list)


def require_admin():
    if current_user.role != "admin":
        flash("Admin permission is required for that action.", "error")
        return False
    return True

# ADD STUDENT
@app.route("/add-student", methods=["POST"])
@login_required
def add_student():
    if not require_admin():
        return redirect(url_for("students"))
    full_name = request.form.get("full_name", "").strip()
    email = request.form.get("email", "").strip().lower()

    if not full_name or not email or len(full_name) > 150 or len(email) > 150:
        flash("Please complete all student fields.", "error")
        return redirect(url_for("students"))

    from email_validator import EmailNotValidError, validate_email
    try:
        email = validate_email(email, check_deliverability=False).normalized
    except EmailNotValidError:
        flash("Please enter a valid email address.", "error")
        return redirect(url_for("students"))

    existing_student = db.session.execute(
        db.select(Student).filter_by(email=email)
    ).scalar_one_or_none()

    if existing_student:
        flash("A student with that email already exists.", "error")
        return redirect(url_for("students"))

    new_student = Student(full_name=full_name, email=email)

    db.session.add(new_student)
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        flash("Could not add the student. Please try again.", "error")
        return redirect(url_for("students"))

    flash("Student added successfully.", "success")
    return redirect(url_for("students"))


# DELETE STUDENT
@app.route("/delete-student/<int:id>", methods=["POST"])
@login_required
def delete_student(id):
    if not require_admin():
        return redirect(url_for("students"))
    student = db.session.get(Student, id)

    if student is None:
        flash("Student record not found.", "error")
        return redirect(url_for("students"))

    db.session.delete(student)
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        flash("Could not delete the student. Please try again.", "error")
        return redirect(url_for("students"))
    flash("Student deleted successfully.", "success")
    return redirect(url_for("students"))


@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        display_name = request.form.get("display_name", "").strip()
        if not display_name or len(display_name) > 100:
            flash("Display name must be between 1 and 100 characters.", "error")
            return redirect(url_for("profile"))

        image = request.files.get("profile_image")
        new_image_name = None
        if image and image.filename:
            original_name = secure_filename(image.filename)
            extension = Path(original_name).suffix.lower()
            allowed_types = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png"}
            expected_type = allowed_types.get(extension)
            header = image.stream.read(8)
            image.stream.seek(0)
            valid_content = (
                (extension in (".jpg", ".jpeg") and header.startswith(b"\xff\xd8\xff")) or
                (extension == ".png" and header == b"\x89PNG\r\n\x1a\n")
            )
            if not expected_type or image.mimetype != expected_type or not valid_content:
                flash("Upload a valid JPG, JPEG, or PNG image.", "error")
                return redirect(url_for("profile"))

            os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
            new_image_name = f"{uuid.uuid4().hex}{extension}"
            image.save(os.path.join(app.config["UPLOAD_FOLDER"], new_image_name))

        # Update only the authenticated user's own profile.
        user = db.session.get(User, current_user.id)
        user.display_name = display_name
        if new_image_name:
            old_image = user.profile_image
            user.profile_image = new_image_name
            if old_image:
                old_path = os.path.join(app.config["UPLOAD_FOLDER"], secure_filename(old_image))
                if os.path.isfile(old_path):
                    os.remove(old_path)
        db.session.commit()
        flash("Profile updated successfully.", "success")
        return redirect(url_for("students"))
    return render_template("profile.html")


# RUN APPLICATION
if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG", "").lower() == "1")
