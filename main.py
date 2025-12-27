from flask import Flask, render_template, request, redirect, url_for, flash
from werkzeug.security import generate_password_hash, check_password_hash
from controller.database import db
from controller.models import User, Role, QuizResult, Student, Teacher
from flask import Flask, render_template, request, redirect, url_for, flash, session
from controller.models import User, Role, QuizResult, LoginLog, Admin
from werkzeug.security import check_password_hash
from controller.models import User, Role





app = Flask(__name__)
app.secret_key = "adminsecret"

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///quiz.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.secret_key = "quizmaster123"

db.init_app(app)       #---- all database create ----
with app.app_context():
    db.create_all()

    # Create roles if not exist
    if not Role.query.filter_by(name="admin").first():
        db.session.add(Role(name="admin"))

    if not Role.query.filter_by(name="student").first():
        db.session.add(Role(name="student"))

    if not Role.query.filter_by(name="teacher").first():
        db.session.add(Role(name="teacher"))

    db.session.commit()

    # 🔥 DUMMY QUIZ RESULT INSERT (ONLY ONCE)
    if QuizResult.query.count() == 0:
        student = User.query.join(Role).filter(Role.name=="student").first()
        if student:
            r1 = QuizResult(user_id=student.id, quiz_name="Java", score=85)
            r2 = QuizResult(user_id=student.id, quiz_name="Java", score=70)
            db.session.add_all([r1, r2])
            db.session.commit()

# ---------------- HOME PAGE ----------------
@app.route("/")
def first_home():
    return render_template("home.html")

# ---------------- REGISTER ----------------
# ---------------- REGISTER ----------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")
        role_name = request.form.get("role")

        if not email or not password or not role_name:
            flash("All fields required")
            return redirect(url_for("register"))

        if User.query.filter_by(email=email).first():
            flash("Email already exists")
            return redirect(url_for("register"))

        role = Role.query.filter_by(name=role_name).first()

        if not role:
            flash("Invalid role")
            return redirect(url_for("register"))

        # ✅ Change hashing method to PBKDF2 to avoid scrypt malloc error
        hashed = generate_password_hash(password, method='pbkdf2:sha256')

        # Create user
        user = User(email=email, password=hashed, role_id=role.id)
        db.session.add(user)
        db.session.commit()

        # Create student or teacher profile
        if role_name == "student":
            db.session.add(Student(user_id=user.id, name=email))
        elif role_name == "teacher":
            db.session.add(Teacher(user_id=user.id, name=email))

        db.session.commit()

        flash("Registered successfully. Please login.")
        return redirect(url_for("login"))

    return render_template("register.html")


# ---------------- LOGIN ----------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        user = User.query.filter_by(email=email).first()

        if user is None:
            flash("User not found")
            return redirect(url_for("login"))

        if not check_password_hash(user.password, password):
            flash("Wrong password")
            return redirect(url_for("login"))

        # ✅ Login success: session setup
        session["user_id"] = user.id
        session["role"] = user.role.name.lower()
        session["email"] = user.email

        # 🔹 Login Log
        log = LoginLog(
            user_id=user.id,
            username=user.email,
            role=user.role.name
        )
        db.session.add(log)
        db.session.commit()

        # 🔹 Redirect based on role
        if user.role.name.lower() == "admin":
            return redirect(url_for("admin_dashboard"))
        elif user.role.name.lower() == "teacher":
            return redirect(url_for("teacher_dashboard"))
        else:
            return redirect(url_for("student_dashboard"))

    return render_template("login.html")


        
       # --- Login log ---
    log = LoginLog(
        user_id=user.id,
        username=user.email,
        role=user.role.name
    )
    db.session.add(log)
    db.session.commit()
    # -----------Login success
    session["user_id"] = user.id
    session["role"] = user.role.name.lower()
    session["email"] = user.email


    if user.role.name.lower() == "admin":
            return redirect(url_for("admin_dashboard"))
    elif user.role.name.lower() == "teacher":
            return redirect(url_for("teacher_dashboard"))
    else:
            return redirect(url_for("student_dashboard"))

    return render_template("login.html")


# ---------------- STUDENT DASHBOARD ----------------
@app.route("/student/dashboard")
def student_dashboard():
    quizzes = [
        {"id": 1, "subject": "Java", "chapter": "Basics", "date": "25-12-2025", "duration": "30 mins"},
        {"id": 2, "subject": "DBMS", "chapter": "ER Model", "date": "26-12-2025", "duration": "25 mins"},
        {"id": 3, "subject": "Python", "chapter": "OOP", "date": "27-12-2025", "duration": "20 mins"},
    ]
    return render_template("student_dashboard.html", quizzes=quizzes)

@app.route("/student/summary")
def student_summary():
    return render_template("student_summary.html")

@app.route("/student/profile")
def student_profile():
    return render_template("student_profile.html")

@app.route("/logout")
def logout():
    return redirect(url_for("login"))

@app.route("/student/quiz/<int:quiz_id>/view")
def view_quiz(quiz_id):
    quiz = {
        "id": quiz_id,
        "subject": "Java",
        "chapter": "Basics",
        "questions": [
            "What is Java?",
            "What is JVM?",
            "What is OOP?"
        ]
    }
    return render_template("view_quiz.html", quiz=quiz)

@app.route("/student/quiz/<int:quiz_id>/start", methods=["GET", "POST"])
def start_quiz(quiz_id):
    questions = [
        {"id": 1, "question": "What is Java?", "options": ["Programming Language", "Car", "Food", "Animal"]},
        {"id": 2, "question": "What is DBMS?", "options": ["Database", "OS", "Browser", "Game"]},
        {"id": 3, "question": "OOP stands for?", "options": ["Object Oriented", "Open Office", "Only One", "None"]}
    ]

    if request.method == "POST":
        flash("Quiz submitted successfully!")
        return redirect(url_for("student_dashboard"))

    return render_template("start_quiz.html", questions=questions)

# ---------------- TEACHER DASHBOARD ----------------
@app.route("/teacher/dashboard")
def teacher_dashboard():
    quizzes = [
        {"id": 1, "subject": "Java", "chapter": "Basics", "date": "25-12-2025", "duration": "30 mins"},
        {"id": 2, "subject": "DBMS", "chapter": "ER Model", "date": "26-12-2025", "duration": "25 mins"},
    ]
    return render_template("teacher_dashboard.html", quizzes=quizzes)

@app.route("/teacher/chapters")
def view_chapters():
    chapters = [
        {"id": 1, "name": "Basics", "description": "Java Basics"},
        {"id": 2, "name": "ER Model", "description": "DBMS ER Model"},
    ]
    return render_template("view_chapters.html", chapters=chapters)

@app.route("/teacher/chapter/edit/<int:chapter_id>", methods=["GET", "POST"])
def edit_chapter(chapter_id):
    chapter = {"id": chapter_id, "name": "Basics", "description": "Java Basics"}
    if request.method == "POST":
        flash(f"Chapter {chapter_id} updated successfully")
        return redirect(url_for("view_chapters"))
    return render_template("edit_chapter.html", chapter=chapter)

@app.route("/teacher/chapter/delete/<int:chapter_id>", methods=["POST"])
def delete_chapter(chapter_id):
    flash(f"Chapter {chapter_id} deleted successfully")
    return redirect(url_for("view_chapters"))

@app.route("/teacher/quiz/<quiz_name>/students")
def quiz_students(quiz_name):
    results = db.session.query(QuizResult, User)\
        .join(User, QuizResult.user_id == User.id)\
        .filter(QuizResult.quiz_name == quiz_name)\
        .all()
    return render_template("quiz_students.html", results=results, subject=quiz_name)

@app.route("/teacher/result/delete/<int:result_id>", methods=["POST"])
def delete_result(result_id):
    result = QuizResult.query.get_or_404(result_id)
    db.session.delete(result)
    db.session.commit()
    flash("Student result deleted")
    return redirect(request.referrer)

@app.route("/teacher/quiz/add", methods=["GET", "POST"])
def add_quiz():
    if request.method == "POST":
        subject = request.form.get("subject")
        chapter = request.form.get("chapter")
        date = request.form.get("date")
        duration = request.form.get("duration")
        flash(f"Quiz added: {subject} - {chapter}")
        return redirect(url_for("teacher_dashboard"))
    return render_template("add_quiz.html")

# ---------------- Admin Login ----------------
# ================= ADMIN LOGIN =================
@app.route("/admin/login", methods=["GET", "POST"], endpoint="admin_login")
def admin_login_page():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        if username == "admin" and password == "admin123":
            session["admin_logged_in"] = True
            return redirect(url_for("admin_dashboard"))
        else:
            flash("Wrong Admin Username or Password")

    return render_template("admin_login.html")


# ================= ADMIN DASHBOARD =================
@app.route("/admin/dashboard", endpoint="admin_dashboard")
def admin_dashboard_page():
    if not session.get("admin_logged_in"):
        return redirect(url_for("admin_login"))

    return render_template("admin_dashboard.html")


# ================= ADMIN LOGOUT =================
@app.route("/admin/logout", endpoint="admin_logout")
def admin_logout_page():
    session.pop("admin_logged_in", None)
    return redirect(url_for("admin_login"))
@app.route("/admin/students")
def admin_students():
    if not session.get("admin_logged_in"):
        return redirect(url_for("admin_login"))

    student_role = Role.query.filter_by(name="student").first()
    students = User.query.filter_by(role=student_role).all()

    return render_template("admin_students.html", students=students)
# ---------------- Delete Student ----------------
@app.route('/admin/students/delete/<int:id>')
def delete_student(id):
    student = User.query.get_or_404(id)
    db.session.delete(student)
    db.session.commit()
    flash(f"{student.name} deleted successfully!", "success")
    return redirect(url_for('admin_students'))

# ---------------- Edit Student ----------------
@app.route('/admin/students/edit/<int:id>')
def edit_student(id):
    student = User.query.get_or_404(id)
    return render_template('edit_student.html', student=student)

# ---------------- Update Student ----------------
@app.route('/admin/students/update/<int:id>', methods=['POST'])
def update_student(id):
    student = User.query.get_or_404(id)
    student.name = request.form['name']
    student.email = request.form['email']
    db.session.commit()
    flash(f"{student.name} updated successfully!", "success")
    return redirect(url_for('admin_students'))
@app.route('/admin/teachers')
def teacher_students():
    # Teacher role instance eduthu
    teacher_role = Role.query.filter_by(name='teacher').first()

    # Teacher users fetch
    teachers = User.query.filter(User.role == teacher_role).all()

    return render_template('teacher_students.html', teachers=teachers)
@app.route('/admin/teacher/edit/<int:id>', methods=['GET', 'POST'])
def edit_teacher(id):
    teacher = User.query.get_or_404(id)
    if request.method == 'POST':
        teacher.email = request.form['email']
        # innum venumna password etc update panna
        db.session.commit()
        flash("Teacher details updated successfully!", "success")
        return redirect(url_for('teacher_students'))
    return render_template('edit_teacher.html', teacher=teacher)
@app.route('/admin/teacher/delete/<int:id>')
def delete_teacher(id):
    teacher = User.query.get_or_404(id)
    db.session.delete(teacher)
    db.session.commit()
    flash("Teacher deleted successfully!", "success")
    return redirect(url_for('teacher_students'))



# ---------------- RUN ----------------
if __name__ == "__main__":
    app.run(debug=True)