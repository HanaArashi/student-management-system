import smtplib
import random
import io

from dotenv import load_dotenv
import os

load_dotenv()

from reportlab.platypus import (
    SimpleDocTemplate,
    Table,
    TableStyle,
    Paragraph,
    Spacer
)
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from flask import flash
from email.mime.text import MIMEText
from flask import Flask, render_template, request, redirect, session, send_file, flash
import mysql.connector
from openpyxl import Workbook

EMAIL_ADDRESS = os.getenv("EMAIL_ADDRESS")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")
app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY")

# =========================
# DATABASE CONNECTION
# =========================

db = mysql.connector.connect(
    host=os.getenv("DB_HOST"),
    port=int(os.getenv("DB_PORT")),
    user=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    database=os.getenv("DB_NAME")
)

cursor = db.cursor()

# =========================
# LOGIN
# =========================

@app.route("/login", methods=["GET", "POST"])
def login():

    error = None

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        cursor.execute(
            "SELECT * FROM accounts WHERE username=%s AND password=%s",
            (username, password)
        )

        user = cursor.fetchone()

        if user:

            session["user"] = username

            return redirect("/")

        else:

            error = "Invalid username or password"

    return render_template(
        "login.html",
        error=error
    )



# =========================
# SIGNUP
# =========================
@app.route("/signup", methods=["GET", "POST"])
def signup():

    if request.method == "POST":

        username = request.form["username"]
        email = request.form["email"]
        password = request.form["password"]
        confirm_password = request.form["confirm_password"]
        
        if password != confirm_password:

            return render_template(
                "signup.html",
                error="Passwords do not match"
            )

        cursor.execute(
            """
            INSERT INTO accounts
            (username, email, password)
            VALUES (%s, %s, %s)
            """,
            (
                username,
                email,
                password
            )
        )

        db.commit()

        return redirect("/login")

    return render_template("signup.html")

# =========================
# FORGOT PASSWORD
# =========================

@app.route("/forgot-password", methods=["GET"])
def forgot_password():
    return render_template("forgot_password.html")

# =========================
# HOME DASHBOARD
# =========================
@app.route("/")
def home():

    if "user" not in session:
        return redirect("/login")

    cursor.execute("SELECT COUNT(*) FROM students")
    total_students = cursor.fetchone()[0]

    cursor.execute(
        "SELECT math, science, english FROM students"
    )
    grades = cursor.fetchall()

    total_average = 0
    passed_students = 0
    failed_students = 0

    if grades:

        for grade in grades:

            avg = (
                grade[0] +
                grade[1] +
                grade[2]
            ) / 3

            total_average += avg

            if avg >= 75:
                passed_students += 1
            else:
                failed_students += 1

        overall_average = round(
            total_average / len(grades),
            2
        )

    else:
        overall_average = 0

    cursor.execute("""
    SELECT
        sections.section_name,
        COUNT(students.id),
        COALESCE(sections.color, '#2563eb')
    FROM sections
    LEFT JOIN students
    ON sections.section_name = students.section
    GROUP BY sections.section_name, sections.color
    """)

    sections = cursor.fetchall()
    print(sections)

    # Always get latest students
    cursor.execute(
        "SELECT * FROM students ORDER BY id DESC LIMIT 5"
    )
    students = cursor.fetchall()

    return render_template(
        "index.html",
        total_students=total_students,
        overall_average=overall_average,
        passed_students=passed_students,
        failed_students=failed_students,
        students=students,
        sections=sections
    )

# =========================
# ADD STUDENT
# =========================

@app.route("/add", methods=["GET", "POST"])
def add():

    if "user" not in session:
        return redirect("/login")

    cursor.execute(
        "SELECT section_name FROM sections ORDER BY section_name"
    )
    sections = cursor.fetchall()

    if request.method == "POST":

        try:

            student_number = request.form["student_number"]
            name = request.form["name"]
            section = request.form["section"]

            filipino = request.form["filipino"]
            english = request.form["english"]
            math = request.form["math"]
            science = request.form["science"]
            ap = request.form["ap"]
            mapeh = request.form["mapeh"]
            tle = request.form["tle"]
            esp = request.form["esp"]

            cursor.execute("""
                INSERT INTO students
                (
                    student_number,
                    name,
                    section,
                    filipino,
                    english,
                    math,
                    science,
                    ap,
                    mapeh,
                    tle,
                    esp
                )
                VALUES
                (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """, (
                student_number,
                name,
                section,
                filipino,
                english,
                math,
                science,
                ap,
                mapeh,
                tle,
                esp
            ))

            db.commit()

            flash(
                "Student added successfully!",
                "success"
            )

            return redirect(f"/section/{section}")

        except mysql.connector.IntegrityError:

            flash(
                "Student Number already exists.",
                "danger"
            )

            return render_template(
                "add.html",
                sections=sections
            )

    return render_template(
        "add.html",
        sections=sections
    )

@app.route("/add-student-section", methods=["POST"])
def add_student_section():

    student_number = request.form["student_number"]
    student_number = request.form["student_number"]
    name = request.form["name"]
    section = request.form["section"]

    filipino = request.form["filipino"]
    english = request.form["english"]
    math = request.form["math"]
    science = request.form["science"]
    ap = request.form["ap"]
    mapeh = request.form["mapeh"]
    tle = request.form["tle"]
    esp = request.form["esp"]

    # CHECK FOR DUPLICATES
    cursor.execute("""
        SELECT *
        FROM students
        WHERE student_number=%s
           OR (
                name=%s
                AND section=%s
              )
    """, (
        student_number,
        name,
        section
    ))

    existing_student = cursor.fetchone()

    from flask import flash

    if existing_student:
        flash(
        "Student Number already exists or student is already in this section.",
        "danger"
    )
        return redirect(f"/edit-section/{section}")

    # INSERT NEW STUDENT
    cursor.execute("""
        INSERT INTO students
        (
            student_number,
            name,
            section,
            filipino,
            english,
            math,
            science,
            ap,
            mapeh,
            tle,
            esp
        )
        VALUES
        (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """, (
        student_number,
        name,
        section,
        filipino,
        english,
        math,
        science,
        ap,
        mapeh,
        tle,
        esp
    ))

    db.commit()

    flash(
    "Student added successfully!",
    "success"
    )

    return redirect(
    f"/section/{section}"
    )

# =========================
# VIEW STUDENTS
# =========================

@app.route("/view")
def view():

    if "user" not in session:
        return redirect("/login")

    cursor.execute("""
    SELECT
    sections.section_name,
    COUNT(students.id) AS total_students,
    COALESCE(sections.color,'#2563eb')
    FROM sections
    LEFT JOIN students
    ON sections.section_name = students.section
    GROUP BY sections.section_name, sections.color
    ORDER BY sections.section_name
    """)

    sections = cursor.fetchall()

    return render_template(
        "select_section.html",
        sections=sections
    )

@app.route("/section/<section_name>")
def section_view(section_name):

    if "user" not in session:
        return redirect("/login")

    search = request.args.get("search", "")

    if search:

        cursor.execute(
            """
            SELECT *
            FROM students
            WHERE section=%s
            AND (
                name LIKE %s
                OR student_number LIKE %s
            )
            """,
            (
                section_name,
                f"%{search}%",
                f"%{search}%"
            )
        )

    else:

        cursor.execute(
            "SELECT * FROM students WHERE section=%s",
            (section_name,)
        )

    students = cursor.fetchall()

    return render_template(
        "section.html",
        section_name=section_name,
        students=students
    )

# =========================
# UPDATE STUDENT
# =========================

@app.route("/update-inline/<int:id>", methods=["POST"])
def update_inline(id):

    cursor.execute("""
        UPDATE students
        SET
            student_number=%s,
            name=%s,
            filipino=%s,
            english=%s,
            math=%s,
            science=%s,
            ap=%s,
            mapeh=%s,
            tle=%s,
            esp=%s
        WHERE id=%s
    """, (
        request.form["student_number"],
        request.form["name"],
        request.form["filipino"],
        request.form["english"],
        request.form["math"],
        request.form["science"],
        request.form["ap"],
        request.form["mapeh"],
        request.form["tle"],
        request.form["esp"],
        id
    ))

    db.commit()

    return "success"

# =========================
# DELETE STUDENT
# =========================

@app.route("/delete/<int:id>")
def delete(id):

    cursor.execute(
        "SELECT section FROM students WHERE id=%s",
        (id,)
    )

    student = cursor.fetchone()

    if student:
        section = student[0]

        cursor.execute(
            "DELETE FROM students WHERE id=%s",
            (id,)
        )

        db.commit()

        return redirect(f"/edit-section/{section}")

    return redirect("/")

# =========================
# SEARCH STUDENT
# =========================

@app.route("/search")
def search():

    keyword = request.args.get(
        "keyword",
        ""
    )

    sql = """
    SELECT *
    FROM students
    WHERE name LIKE %s
    OR section LIKE %s
    """

    cursor.execute(
        sql,
        (
            f"%{keyword}%",
            f"%{keyword}%"
        )
    )

    students = cursor.fetchall()

    return render_template(
        "view.html",
        students=students
    )

# =========================
# LOGOUT
# =========================

@app.route("/reset-password", methods=["POST"])
def reset_password():

    code = request.form["code"]
    new_password = request.form["new_password"]
    confirm_password = request.form["confirm_password"]

    if code != session.get("reset_code"):
        return "Invalid verification code"

    if new_password != confirm_password:
        return render_template(
        "new_password.html",
        error="Passwords do not match"
    )

    cursor.execute(
        """
        UPDATE accounts
        SET password=%s
        WHERE email=%s
        """,
        (
            new_password,
            session["reset_email"]
        )
    )

    db.commit()

    session.pop("reset_code", None)
    session.pop("reset_email", None)

    return render_template(
        "password_success.html"
    )
@app.route("/verify-user", methods=["POST"])
def verify_user():

    username = request.form["username"]

    cursor.execute(
        "SELECT * FROM accounts WHERE username=%s",
        (username,)
    )

    user = cursor.fetchone()

    if user:
        return "Account Found"

    return "User Not Found"

@app.route("/send-code", methods=["POST"])
def send_code():

    email = request.form["email"]

    cursor.execute(
        "SELECT * FROM accounts WHERE email=%s",
        (email,)
    )

    user = cursor.fetchone()

    if not user:
        return render_template(
        "forgot_password.html",
        error="Email not found"
    )

    code = str(random.randint(100000, 999999))

    session["reset_code"] = code
    session["reset_email"] = email

    msg = MIMEText(
        f"Your verification code is: {code}"
    )

    msg["Subject"] = "Password Reset Code"
    msg["From"] = EMAIL_ADDRESS
    msg["To"] = email

    server = smtplib.SMTP("smtp.gmail.com", 587)
    server.starttls()
    server.login(
        EMAIL_ADDRESS,
        EMAIL_PASSWORD
    )

    server.send_message(msg)
    server.quit()

    return render_template("verify_code.html")

@app.route("/verify-code", methods=["POST"])
def verify_code():

    code = request.form["code"]

    if code == session.get("reset_code"):
        return render_template("new_password.html")

    return render_template(
        "verify_code.html",
        error="Invalid verification code"
    )

@app.route("/logout")
def logout():

    session.clear()

    return redirect("/login")

@app.route("/download-pdf/<section>")
def download_pdf(section):

    cursor.execute(
        "SELECT * FROM students WHERE section=%s",
        (section,)
    )

    students = cursor.fetchall()

    output = io.BytesIO()

    pdf = SimpleDocTemplate(output)

    styles = getSampleStyleSheet()

    elements = []

    title = Paragraph(
        f"{section} Student Report",
        styles["Title"]
    )

    elements.append(title)
    elements.append(Spacer(1, 12))

    data = [[
        "Student No",
        "Name",
        "Filipino",
        "English",
        "Math",
        "Science",
        "AP",
        "MAPEH",
        "TLE",
        "ESP"
    ]]

    for student in students:

        data.append([
            student[11],
            student[1],
            student[6],
            student[4],
            student[2],
            student[3],
            student[7],
            student[8],
            student[9],
            student[10]
        ])

    table = Table(data)

    table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#2563eb')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('GRID', (0,0), (-1,-1), 1, colors.black),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('BACKGROUND', (0,1), (-1,-1), colors.whitesmoke),
    ]))

    elements.append(table)

    pdf.build(elements)

    output.seek(0)

    return send_file(
        output,
        as_attachment=True,
        download_name=f"{section}.pdf",
        mimetype="application/pdf"
    )

@app.route("/download-excel/<section>")
def download_excel(section):

    wb = Workbook()
    ws = wb.active
    ws.title = "Students"

    ws.append([
        "Student No",
        "Name",
        "Section",
        "Filipino",
        "English",
        "Math",
        "Science",
        "AP",
        "MAPEH",
        "TLE",
        "ESP"
    ])

    cursor.execute(
        "SELECT * FROM students WHERE section=%s",
        (section,)
    )

    students = cursor.fetchall()

    for student in students:

        ws.append([
            student[11],
            student[1],
            student[5],
            student[6],
            student[4],
            student[2],
            student[3],
            student[7],
            student[8],
            student[9],
            student[10]
        ])

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    return send_file(
        output,
        as_attachment=True,
        download_name=f"{section}.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

@app.route("/edit-section/<section_name>")
def edit_section(section_name):

    cursor.execute(
        "SELECT color FROM sections WHERE section_name=%s",
        (section_name,)
    )

    color_row = cursor.fetchone()

    current_color = (
        color_row[0]
        if color_row
        else "#2563eb"
    )

    cursor.execute(
        "SELECT * FROM students WHERE section=%s",
        (section_name,)
    )

    students = cursor.fetchall()

    return render_template(
    "edit_section.html",
    section_name=section_name,
    students=students,
    current_color=current_color
)

@app.route("/rename-section", methods=["POST"])
def rename_section():

    old_name = request.form["section"]
    new_name = request.form["new_name"]

    cursor.execute(
        """
        UPDATE students
        SET section=%s
        WHERE section=%s
        """,
        (new_name, old_name)
    )

    cursor.execute(
        """
        UPDATE sections
        SET section_name=%s
        WHERE section_name=%s
        """,
        (new_name, old_name)
    )

    db.commit()

    return redirect(f"/edit-section/{new_name}")

@app.route("/change-color", methods=["POST"])
def change_color():

    section = request.form["section"]
    color = request.form["color"]

    print("SECTION:", section)
    print("COLOR:", color)

    cursor.execute("""
        UPDATE sections
        SET color=%s
        WHERE section_name=%s
    """, (color, section))

    db.commit()

    return redirect(f"/edit-section/{section}")

@app.route("/add-section", methods=["POST"])
def add_section():

    section_name = request.form["section_name"]

    cursor.execute(
        "SELECT * FROM sections WHERE section_name=%s",
        (section_name,)
    )

    existing = cursor.fetchone()

    if existing:
        return redirect("/")

    cursor.execute(
        """
        INSERT INTO sections
        (section_name, color)
        VALUES (%s, %s)
        """,
        (
            section_name,
            "#9333ea"
        )
    )

    db.commit()

    return redirect("/")


@app.route("/delete-section/<section_name>")
def delete_section(section_name):

    cursor.execute(
        "DELETE FROM students WHERE section=%s",
        (section_name,)
    )

    cursor.execute(
        "DELETE FROM sections WHERE section_name=%s",
        (section_name,)
    )

    db.commit()

    return redirect("/")

@app.route("/profile")
def profile():

    username = session["user"]

    cursor.execute(
        "SELECT email FROM accounts WHERE username=%s",
        (username,)
    )

    account = cursor.fetchone()

    email = account[0]

    cursor.execute(
        "SELECT COUNT(*) FROM students"
    )

    total_students = cursor.fetchone()[0]

    cursor.execute(
        "SELECT COUNT(*) FROM sections"
    )

    total_sections = cursor.fetchone()[0]

    return render_template(
        "profile.html",
        email=email,
        created_at="June 2026",
        last_login="Today",
        total_students=total_students,
        total_sections=total_sections
    )


from flask import flash


@app.route("/change-password", methods=["POST"])
def change_password():

    current_password = request.form["current_password"]
    new_password = request.form["new_password"]
    confirm_password = request.form["confirm_password"]

    username = session["user"]

    cursor.execute(
        "SELECT password FROM accounts WHERE username=%s",
        (username,)
    )

    account = cursor.fetchone()

    if account[0] != current_password:
        flash("Current password is incorrect.", "danger")
        return redirect("/profile")

    if new_password != confirm_password:
        flash("Passwords do not match.", "danger")
        return redirect("/profile")

    cursor.execute(
        """
        UPDATE accounts
        SET password=%s
        WHERE username=%s
        """,
        (
            new_password,
            username
        )
    )

    db.commit()

    flash(
        "Password updated successfully!",
        "success"
    )

    return redirect("/profile")

if __name__ == "__main__":
    app.run()
