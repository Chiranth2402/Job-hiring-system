from flask import Flask, render_template, request, redirect, url_for, session
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt

app = Flask(__name__)
app.secret_key = "secret123"
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///jobs.db'
db = SQLAlchemy(app)
bcrypt = Bcrypt(app)

# ---------- MODELS ----------
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # Worker or Employer

class Job(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(300), nullable=False)
    employer_id = db.Column(db.Integer, db.ForeignKey('user.id'))

class Application(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    worker_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    job_id = db.Column(db.Integer, db.ForeignKey('job.id'))
    status = db.Column(db.String(20), default="Pending")

# ---------- ROUTES ----------
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = bcrypt.generate_password_hash(request.form["password"]).decode("utf-8")
        role = request.form["role"]

        if User.query.filter_by(email=email).first():
            return "Email already registered!"

        user = User(name=name, email=email, password=password, role=role)
        db.session.add(user)
        db.session.commit()
        return redirect(url_for("login"))
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        user = User.query.filter_by(email=email).first()
        if user and bcrypt.check_password_hash(user.password, password):
            session["user_id"] = user.id
            session["role"] = user.role
            return redirect(url_for("worker_dashboard" if user.role == "Worker" else "employer_dashboard"))
        return "Invalid email or password!"
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))

# ---------- WORKER ----------
@app.route("/worker/dashboard")
def worker_dashboard():
    if "role" not in session or session["role"] != "Worker":
        return redirect(url_for("login"))
    jobs = Job.query.all()
    my_apps = Application.query.filter_by(worker_id=session["user_id"]).all()
    return render_template("worker_dashboard.html", jobs=jobs, applications=my_apps)

@app.route("/apply/<int:job_id>")
def apply(job_id):
    if "role" not in session or session["role"] != "Worker":
        return redirect(url_for("login"))
    existing = Application.query.filter_by(worker_id=session["user_id"], job_id=job_id).first()
    if existing:
        return "Already applied!"
    appn = Application(worker_id=session["user_id"], job_id=job_id)
    db.session.add(appn)
    db.session.commit()
    return redirect(url_for("worker_dashboard"))

# ---------- EMPLOYER ----------
@app.route("/employer/dashboard", methods=["GET", "POST"])
def employer_dashboard():
    if "role" not in session or session["role"] != "Employer":
        return redirect(url_for("login"))
    if request.method == "POST":
        title = request.form["title"]
        desc = request.form["description"]
        job = Job(title=title, description=desc, employer_id=session["user_id"])
        db.session.add(job)
        db.session.commit()
        return redirect(url_for("employer_dashboard"))
    jobs = Job.query.filter_by(employer_id=session["user_id"]).all()
    return render_template("employer_dashboard.html", jobs=jobs)

@app.route("/applications/<int:job_id>")
def applications(job_id):
    if "role" not in session or session["role"] != "Employer":
        return redirect(url_for("login"))
    apps = Application.query.filter_by(job_id=job_id).all()
    return render_template("applications.html", applications=apps)

@app.route("/update/<int:app_id>/<status>")
def update_application(app_id, status):
    if "role" not in session or session["role"] != "Employer":
        return redirect(url_for("login"))
    appn = Application.query.get(app_id)
    if appn:
        appn.status = status
        db.session.commit()
    return redirect(url_for("applications", job_id=appn.job_id))

# ---------- MAIN ----------
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
