
import os

from flask import Flask, render_template, redirect, url_for, flash, request
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash

from models import db, User, Student
from forms import RegisterForm, LoginForm


# INITIALIZE FLASK
app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY", "activity10-development-key"
)

app.config["SQLALCHEMY_DATABASE_URI"] = (
    "sqlite:///" + os.path.join(app.instance_path, "app.db").replace("\\", "/")
)

app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False


# INITIALIZE DATABASE
os.makedirs(app.instance_path, exist_ok=True)

db.init_app(app)


# INITIALIZE LOGIN MANAGER
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


# CREATE DATABASE TABLES
with app.app_context():
    db.create_all()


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
            password=hashed_password
        )

        db.session.add(new_user)
        db.session.commit()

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
@app.route("/logout", methods=["GET"])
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

# ADD STUDENT
@app.route("/add-student", methods=["POST"])
@login_required
def add_student():
    full_name = request.form.get("full_name", "").strip()
    email = request.form.get("email", "").strip().lower()

    if not full_name or not email:
        flash("Please complete all student fields.", "error")
        return redirect(url_for("students"))

    existing_student = db.session.execute(
        db.select(Student).filter_by(email=email)
    ).scalar_one_or_none()

    if existing_student:
        flash("A student with that email already exists.", "error")
        return redirect(url_for("students"))

    new_student = Student(full_name=full_name, email=email)

    db.session.add(new_student)
    db.session.commit()

    flash("Student added successfully.", "success")
    return redirect(url_for("students"))


# DELETE STUDENT
@app.route("/delete-student/<int:id>", methods=["POST"])
@login_required
def delete_student(id):
    student = db.session.get(Student, id)

    if student is None:
        flash("Student record not found.", "error")
        return redirect(url_for("students"))

    db.session.delete(student)
    db.session.commit()

    flash("Student deleted successfully.", "success")
    return redirect(url_for("students"))


# RUN APPLICATION
if __name__ == "__main__":
    app.run(debug=True)
    print("Form submitted!")
else:
    if request.method == "POST":
        print("Validation failed.")