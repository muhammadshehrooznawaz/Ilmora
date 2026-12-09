
import os

from flask import (
    Flask,
    render_template,
    abort,
    request,
    redirect,
    url_for,
    flash,
    session
)

from jinja2 import TemplateNotFound
from psycopg2.extras import RealDictCursor
from werkzeug.security import generate_password_hash, check_password_hash

# PostgreSQL database connection
try:
    from .db import get_db_connection
except ImportError:
    from db import get_db_connection


app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY")


# Home Page
@app.route("/")
def home():
    return render_template("index.html")


# Database Connection Test
@app.route("/db-test")
def database_test():

    connection = get_db_connection()

    if connection is None:
        return "Database Connection Failed!", 500

    try:
        cursor = connection.cursor()
        cursor.execute("SELECT current_database();")

        database_name = cursor.fetchone()[0]

        cursor.close()

        return f"Database Connected Successfully: {database_name}"

    except Exception:
        return "Database test failed!", 500

    finally:
        connection.close()


# Courses Page - Load Courses from PostgreSQL
@app.route("/courses.html")
def courses():

    connection = get_db_connection()

    if connection is None:
        return "Database Connection Failed!", 500

    try:
        cursor = connection.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            SELECT
                course_id,
                title,
                slug,
                description,
                category,
                difficulty_level,
                price_label
            FROM courses
            WHERE status = 'published'
            ORDER BY course_id;
        """)

        courses_data = cursor.fetchall()
        cursor.close()

        return render_template(
            "courses.html",
            courses=courses_data
        )

    except Exception as error:
        print("Courses Error:", error)
        return "Unable to load courses!", 500

    finally:
        connection.close()


# Study Notes Page - Load Subjects from PostgreSQL
@app.route("/notes.html")
def notes():

    connection = get_db_connection()

    if connection is None:
        return "Database Connection Failed!", 500

    try:
        cursor = connection.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            SELECT
                subject_id,
                title,
                slug,
                description
            FROM subjects
            ORDER BY subject_id;
        """)

        subjects_data = cursor.fetchall()
        cursor.close()

        return render_template(
            "notes.html",
            subjects=subjects_data
        )

    except Exception as error:
        print("Notes Error:", error)
        return "Unable to load study notes!", 500

    finally:
        connection.close()


# Computer Science Notes
@app.route("/computer-science-notes.html")
def computer_science_notes():

    connection = get_db_connection()

    if connection is None:
        return "Database Connection Failed!", 500

    try:
        cursor = connection.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            SELECT lesson_id, subject_id, title, content, display_order
            FROM lessons
            WHERE subject_id = 1
            AND status = 'published'
            ORDER BY display_order;
        """)

        lessons_data = cursor.fetchall()
        cursor.close()

        return render_template(
            "computer-science-notes.html",
            lessons=lessons_data
        )

    except Exception as error:
        print("Computer Science Notes Error:", error)
        return "Unable to load Computer Science notes!", 500

    finally:
        connection.close()


# Mathematics Notes
@app.route("/mathematics-notes.html")
def mathematics_notes():

    connection = get_db_connection()

    if connection is None:
        return "Database Connection Failed!", 500

    try:
        cursor = connection.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            SELECT lesson_id, subject_id, title, content, display_order
            FROM lessons
            WHERE subject_id = 2
            AND status = 'published'
            ORDER BY display_order;
        """)

        lessons_data = cursor.fetchall()
        cursor.close()

        return render_template(
            "mathematics-notes.html",
            lessons=lessons_data
        )

    except Exception as error:
        print("Mathematics Notes Error:", error)
        return "Unable to load Mathematics notes!", 500

    finally:
        connection.close()


# English Notes
@app.route("/english-notes.html")
def english_notes():

    connection = get_db_connection()

    if connection is None:
        return "Database Connection Failed!", 500

    try:
        cursor = connection.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            SELECT lesson_id, subject_id, title, content, display_order
            FROM lessons
            WHERE subject_id = 3
            AND status = 'published'
            ORDER BY display_order;
        """)

        lessons_data = cursor.fetchall()
        cursor.close()

        return render_template(
            "english-notes.html",
            lessons=lessons_data
        )

    except Exception as error:
        print("English Notes Error:", error)
        return "Unable to load English notes!", 500

    finally:
        connection.close()


# Data Science Notes
@app.route("/data-science-notes.html")
def data_science_notes():

    connection = get_db_connection()

    if connection is None:
        return "Database Connection Failed!", 500

    try:
        cursor = connection.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            SELECT lesson_id, subject_id, title, content, display_order
            FROM lessons
            WHERE subject_id = 4
            AND status = 'published'
            ORDER BY display_order;
        """)

        lessons_data = cursor.fetchall()
        cursor.close()

        return render_template(
            "data-science-notes.html",
            lessons=lessons_data
        )

    except Exception as error:
        print("Data Science Notes Error:", error)
        return "Unable to load Data Science notes!", 500

    finally:
        connection.close()


# Database Notes
@app.route("/database-notes.html")
def database_notes():

    connection = get_db_connection()

    if connection is None:
        return "Database Connection Failed!", 500

    try:
        cursor = connection.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            SELECT lesson_id, subject_id, title, content, display_order
            FROM lessons
            WHERE subject_id = 5
            AND status = 'published'
            ORDER BY display_order;
        """)

        lessons_data = cursor.fetchall()
        cursor.close()

        return render_template(
            "database-notes.html",
            lessons=lessons_data
        )

    except Exception as error:
        print("Database Notes Error:", error)
        return "Unable to load Database notes!", 500

    finally:
        connection.close()


# Web Development Notes
@app.route("/web-development-notes.html")
def web_development_notes():

    connection = get_db_connection()

    if connection is None:
        return "Database Connection Failed!", 500

    try:
        cursor = connection.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            SELECT
                lesson_id,
                subject_id,
                title,
                content,
                display_order
            FROM lessons
            WHERE subject_id = 6
            AND status = 'published'
            ORDER BY display_order;
        """)

        lessons_data = cursor.fetchall()
        cursor.close()

        return render_template(
            "web-development-notes.html",
            lessons=lessons_data
        )

    except Exception as error:
        print("Web Development Notes Error:", error)
        return "Unable to load Web Development notes!", 500

    finally:
        connection.close()


# Study Notes Viewer
@app.route("/view-notes.html")
def view_notes():

    lesson_id = request.args.get("lesson_id", type=int)

    if lesson_id is None:
        abort(400)

    connection = get_db_connection()

    if connection is None:
        return "Database Connection Failed!", 500

    try:
        cursor = connection.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            SELECT
                l.lesson_id,
                l.subject_id,
                l.title,
                l.content,
                s.slug AS subject_slug
            FROM lessons l
            JOIN subjects s
                ON l.subject_id = s.subject_id
            WHERE l.lesson_id = %s
            AND l.status = 'published';
        """, (lesson_id,))

        lesson_data = cursor.fetchone()

        if lesson_data is None:
            abort(404)

        # Select the correct back page
        if lesson_data["subject_slug"] == "computer-science":
            back_url = "/computer-science-notes.html"
            back_label = "Back to Computer Science Notes"

        elif lesson_data["subject_slug"] == "mathematics":
            back_url = "/mathematics-notes.html"
            back_label = "Back to Mathematics Notes"

        elif lesson_data["subject_slug"] == "english":
            back_url = "/english-notes.html"
            back_label = "Back to English Notes"

        elif lesson_data["subject_slug"] == "data-science":
            back_url = "/data-science-notes.html"
            back_label = "Back to Data Science Notes"

        elif lesson_data["subject_slug"] == "database":
            back_url = "/database-notes.html"
            back_label = "Back to Database Notes"

        elif lesson_data["subject_slug"] == "web-development":
            back_url = "/web-development-notes.html"
            back_label = "Back to Web Development Notes"

        else:
            back_url = "/notes.html"
            back_label = "Back to Study Notes"

        # Load notes related to selected lesson
        cursor.execute("""
            SELECT
                note_id,
                title,
                description,
                content,
                file_url
            FROM notes
            WHERE lesson_id = %s
            AND status = 'published'
            ORDER BY note_id;
        """, (lesson_id,))

        notes_data = cursor.fetchall()

        cursor.close()

        return render_template(
            "view-notes.html",
            lesson=lesson_data,
            notes=notes_data,
            back_url=back_url,
            back_label=back_label
        )

    except Exception as error:
        print("Study Notes Viewer Error:", error)

        if getattr(error, "code", None) == "404":
            raise

        return "Unable to load study material!", 500

    finally:
        connection.close()


# Login Backend
@app.route("/login.html", methods=["GET", "POST"])
def login():

    if request.method == "GET":
        return render_template("login.html")

    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    if not email or not password:
        return render_template(
            "login.html",
            login_message="Please enter your email and password."
        )

    connection = get_db_connection()

    if connection is None:
        return "Database Connection Failed!", 500

    try:
        cursor = connection.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            SELECT
                user_id,
                full_name,
                email,
                password_hash,
                is_active
            FROM users
            WHERE email = %s;
        """, (email,))

        user = cursor.fetchone()
        cursor.close()

        if user is None or not check_password_hash(
            user["password_hash"], password
        ):
            return render_template(
                "login.html",
                login_message="Invalid email or password."
            )

        if not user["is_active"]:
            return render_template(
                "login.html",
                login_message="Your account is currently inactive."
            )

        # Create a fresh user session
        session.clear()

        session["user_id"] = user["user_id"]
        session["full_name"] = user["full_name"]
        session["email"] = user["email"]

        # Remember me option
        if request.form.get("remember") == "on":
            session.permanent = True

        return redirect(url_for("home"))

    except Exception as error:
        print("Login Error:", error)

        return render_template(
            "login.html",
            login_message="Unable to log in. Please try again."
        )

    finally:
        connection.close()

# Logout Backend
@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))

# Signup Backend
@app.route("/signup.html", methods=["GET", "POST"])
def signup():

    if request.method == "GET":
        return render_template("signup.html")

    full_name = request.form.get("full_name", "").strip()
    email = request.form.get("email", "").strip().lower()
    phone = request.form.get("phone", "").strip()
    password = request.form.get("password", "")
    confirm_password = request.form.get("confirm_password", "")

    if not all([full_name, email, phone, password, confirm_password]):
        return render_template(
            "signup.html",
            signup_message="Please fill in all required fields."
        )

    if password != confirm_password:
        return render_template(
            "signup.html",
            signup_message="Passwords do not match."
        )

    if len(password) < 8:
        return render_template(
            "signup.html",
            signup_message="Password must be at least 8 characters long."
        )

    password_hash = generate_password_hash(password)

    connection = get_db_connection()

    if connection is None:
        return "Database Connection Failed!", 500

    try:
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO users
                (full_name, email, phone, password_hash)
            VALUES (%s, %s, %s, %s);
        """, (full_name, email, phone, password_hash))

        connection.commit()
        cursor.close()

        return render_template(
            "signup.html",
            signup_message="Your account has been created successfully! You can now log in."
        )

    except Exception as error:
        connection.rollback()
        print("Signup Error:", error)

        if getattr(error, "pgcode", None) == "23505":
            return render_template(
                "signup.html",
                signup_message="This email address is already registered."
            )

        return render_template(
            "signup.html",
            signup_message="Unable to create your account. Please try again."
        )

    finally:
        connection.close()


# Other HTML Pages
@app.route("/<page>")
def show_page(page):

    if not page.endswith(".html"):
        abort(404)

    try:
        return render_template(page)

    except TemplateNotFound:
        abort(404)


# Run Flask Application
if __name__ == "__main__":
    app.run(debug=True)
