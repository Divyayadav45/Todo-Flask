from flask import Flask, render_template, request, redirect, session, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import os

app = Flask(__name__)

# -------------------- Config --------------------
# Secret key: use env var in prod, fallback for local
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-change-me")

# Absolute path for instance folder (works on Windows & Linux)
basedir = os.path.abspath(os.path.dirname(__file__))
db_path = os.path.join(basedir, "instance", "todo.db")
os.makedirs(os.path.dirname(db_path), exist_ok=True)

# Database: Cloud SQL via DATABASE_URL, else SQLite
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
    "DATABASE_URL", f"sqlite:///{db_path}"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

# -------------------- Models --------------------
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    todos = db.relationship("Todo", backref="user", lazy=True)

class Todo(db.Model):
    sno = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    desc = db.Column(db.String(200), nullable=False)
    date_created = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)

# Create tables once
with app.app_context():
    db.create_all()

# -------------------- Routes --------------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"].strip()
        email = request.form["email"].strip()
        password = request.form["password"]

        existing_user = User.query.filter(
            (User.username == username) | (User.email == email)
        ).first()
        if existing_user:
            flash("Username or email already exists", "danger")
            return redirect(url_for("register"))

        hashed_password = generate_password_hash(password)
        user = User(username=username, email=email, password=hashed_password)
        db.session.add(user)
        db.session.commit()
        flash("Registered successfully! Please login.", "success")
        return redirect(url_for("login"))
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            session["user_id"] = user.id
            flash("Login successful!", "success")
            return redirect(url_for("home"))
        flash("Invalid username or password", "danger")
        return redirect(url_for("login"))
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.pop("user_id", None)
    flash("Logged out successfully.", "info")
    return redirect(url_for("login"))

@app.route("/", methods=["GET", "POST"])
def home():
    if "user_id" not in session:
        return redirect(url_for("login"))
    user_id = session["user_id"]

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        desc = request.form.get("desc", "").strip()
        if title:
            todo = Todo(title=title, desc=desc, user_id=user_id)
            db.session.add(todo)
            db.session.commit()
        return redirect(url_for("home"))

    allTodo = Todo.query.filter_by(user_id=user_id).all()
    return render_template("index.html", allTodo=allTodo)

@app.route("/update/<int:sno>", methods=["GET", "POST"])
def update(sno):
    if "user_id" not in session:
        return redirect(url_for("login"))
    todo = Todo.query.get_or_404(sno)
    if todo.user_id != session["user_id"]:
        flash("Unauthorized access!", "danger")
        return redirect(url_for("home"))

    if request.method == "POST":
        todo.title = request.form.get("title", "").strip()
        todo.desc = request.form.get("desc", "").strip()
        db.session.commit()
        return redirect(url_for("home"))
    return render_template("update.html", todo=todo)

@app.route("/delete/<int:sno>")
def delete(sno):
    if "user_id" not in session:
        return redirect(url_for("login"))
    todo = Todo.query.get_or_404(sno)
    if todo.user_id != session["user_id"]:
        flash("Unauthorized access!", "danger")
        return redirect(url_for("home"))
    db.session.delete(todo)
    db.session.commit()
    return redirect(url_for("home"))

# -------------------- Run (local only) --------------------
if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=8000)
