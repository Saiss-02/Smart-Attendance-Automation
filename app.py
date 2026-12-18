from flask import Flask, render_template, request, redirect, url_for, jsonify
import sqlite3
import os
import base64
import cv2
import numpy as np
from datetime import datetime

from modules.database import create_database


# =========================================================
# FLASK APP
# =========================================================

app = Flask(__name__)

# Create database and tables
create_database()


# =========================================================
# FACE RECOGNITION MODEL
# =========================================================

face_detector = cv2.CascadeClassifier(
    cv2.data.haarcascades +
    "haarcascade_frontalface_default.xml"
)

recognizer = cv2.face.LBPHFaceRecognizer_create()

recognizer.read(
    "encodings/face_model.yml"
)

print("Face recognition model loaded.")


# =========================================================
# LOGIN
# =========================================================

@app.route("/", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        conn = sqlite3.connect("database.db")
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT *
            FROM admin
            WHERE username=? AND password=?
            """,
            (username, password)
        )

        user = cursor.fetchone()

        conn.close()

        if user:
            return redirect(url_for("dashboard"))

        return render_template(
            "login.html",
            error="Invalid Username or Password"
        )

    return render_template("login.html")


# =========================================================
# LOGOUT
# =========================================================

@app.route("/logout")
def logout():

    return redirect(url_for("login"))


# =========================================================
# DASHBOARD
# =========================================================

@app.route("/dashboard")
def dashboard():

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    # -----------------------------------------
    # TOTAL STUDENTS
    # -----------------------------------------

    cursor.execute(
        "SELECT COUNT(*) FROM students"
    )

    total_students = cursor.fetchone()[0]

    # -----------------------------------------
    # TODAY
    # -----------------------------------------

    today = datetime.now().strftime("%Y-%m-%d")

    # -----------------------------------------
    # PRESENT TODAY
    # -----------------------------------------

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM attendance
        WHERE date=? AND status='Present'
        """,
        (today,)
    )

    present_today = cursor.fetchone()[0]

    # -----------------------------------------
    # ABSENT TODAY
    # -----------------------------------------

    absent_today = total_students - present_today

    # -----------------------------------------
    # ATTENDANCE PERCENTAGE
    # -----------------------------------------

    if total_students > 0:

        attendance_percentage = round(
            (present_today / total_students) * 100,
            2
        )

    else:

        attendance_percentage = 0

    conn.close()

    return render_template(
        "dashboard.html",
        total_students=total_students,
        present_today=present_today,
        absent_today=absent_today,
        attendance_percentage=attendance_percentage
    )


# =========================================================
# REGISTER STUDENT
# =========================================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        roll_no = request.form["roll_no"]
        name = request.form["name"]
        branch = request.form["branch"]
        year = request.form["year"]
        email = request.form["email"]

        conn = sqlite3.connect("database.db")
        cursor = conn.cursor()

        try:

            cursor.execute(
                """
                INSERT INTO students
                (roll_no, name, branch, year, email)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    roll_no,
                    name,
                    branch,
                    year,
                    email
                )
            )

            conn.commit()

        except sqlite3.IntegrityError:

            conn.close()

            return render_template(
                "register.html",
                error="Roll number already exists."
            )

        conn.close()

        return redirect(url_for("students"))

    return render_template("register.html")


# =========================================================
# STUDENTS LIST
# =========================================================

@app.route("/students")
def students():

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT
            id,
            roll_no,
            name,
            branch,
            year,
            email
        FROM students
        ORDER BY id DESC
        """
    )

    students = cursor.fetchall()

    conn.close()

    return render_template(
        "students.html",
        students=students
    )


# =========================================================
# FACE REGISTRATION PAGE
# =========================================================

@app.route("/face-register/<int:student_id>")
def face_register(student_id):

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT *
        FROM students
        WHERE id=?
        """,
        (student_id,)
    )

    student = cursor.fetchone()

    conn.close()

    if not student:

        return "Student not found", 404

    return render_template(
        "face_register.html",
        student=student
    )


# =========================================================
# SAVE FACE IMAGE
# =========================================================

@app.route("/save-face/<int:student_id>", methods=["POST"])
def save_face(student_id):

    data = request.get_json()

    if not data:

        return jsonify({
            "message": "No data received."
        }), 400

    image_data = data.get("image")

    if not image_data:

        return jsonify({
            "message": "No image received."
        }), 400

    # -----------------------------------------
    # GET STUDENT ROLL NUMBER
    # -----------------------------------------

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT roll_no
        FROM students
        WHERE id=?
        """,
        (student_id,)
    )

    student = cursor.fetchone()

    conn.close()

    if not student:

        return jsonify({
            "message": "Student not found."
        }), 404

    roll_no = student[0]

    # -----------------------------------------
    # DECODE IMAGE
    # -----------------------------------------

    try:

        if "," in image_data:
            image_data = image_data.split(",", 1)[1]

        image_bytes = base64.b64decode(
            image_data
        )

    except Exception:

        return jsonify({
            "message": "Invalid image data."
        }), 400

    # -----------------------------------------
    # CREATE STUDENT FOLDER
    # -----------------------------------------

    folder = os.path.join(
        "dataset",
        str(roll_no)
    )

    os.makedirs(
        folder,
        exist_ok=True
    )

    # -----------------------------------------
    # FIND EXISTING IMAGES
    # -----------------------------------------

    existing_files = [
        file
        for file in os.listdir(folder)
        if file.lower().endswith(".jpg")
    ]

    image_number = len(existing_files) + 1

    # -----------------------------------------
    # IMAGE PATH
    # -----------------------------------------

    image_path = os.path.join(
        folder,
        f"face_{image_number}.jpg"
    )

    # -----------------------------------------
    # SAVE IMAGE
    # -----------------------------------------

    with open(
        image_path,
        "wb"
    ) as file:

        file.write(image_bytes)

    return jsonify({

        "message":
        f"Face {image_number} registered successfully! ✅"

    })


# =========================================================
# ATTENDANCE PAGE
# =========================================================

@app.route("/attendance")
def attendance():

    return render_template(
        "attendance.html"
    )


# =========================================================
# ATTENDANCE REPORTS
# =========================================================

# =========================================================
# INTERACTIVE ATTENDANCE REPORTS
# =========================================================

@app.route("/reports")
def reports():

    # -----------------------------------------------------
    # GET FILTER VALUES
    # -----------------------------------------------------

    selected_date = request.args.get(
        "date",
        datetime.now().strftime("%Y-%m-%d")
    )

    selected_branch = request.args.get(
        "branch",
        "All"
    )

    search = request.args.get(
        "search",
        ""
    ).strip()


    # -----------------------------------------------------
    # DATABASE CONNECTION
    # -----------------------------------------------------

    conn = sqlite3.connect("database.db")

    cursor = conn.cursor()


    # -----------------------------------------------------
    # GET BRANCHES
    # -----------------------------------------------------

    cursor.execute("""
        SELECT DISTINCT branch
        FROM students
        ORDER BY branch
    """)

    branches = [

        row[0]

        for row in cursor.fetchall()

    ]


    # -----------------------------------------------------
    # TOTAL ATTENDANCE DAYS
    # -----------------------------------------------------

    cursor.execute("""
        SELECT COUNT(DISTINCT date)
        FROM attendance
        WHERE status = 'Present'
    """)


    total_days = cursor.fetchone()[0]


    # -----------------------------------------------------
    # CHECK WHETHER SELECTED DATE HAS RECORDS
    # -----------------------------------------------------

    cursor.execute("""
        SELECT COUNT(*)
        FROM attendance
        WHERE date = ?
    """, (selected_date,))


    date_has_records = cursor.fetchone()[0] > 0


    # -----------------------------------------------------
    # GET STUDENTS
    # -----------------------------------------------------

    query = """
        SELECT
            id,
            roll_no,
            name,
            branch,
            year
        FROM students
        WHERE 1=1
    """


    params = []


    # -----------------------------------------------------
    # BRANCH FILTER
    # -----------------------------------------------------

    if selected_branch != "All":

        query += """
            AND branch = ?
        """

        params.append(
            selected_branch
        )


    # -----------------------------------------------------
    # SEARCH FILTER
    # -----------------------------------------------------

    if search:

        query += """
            AND (
                roll_no LIKE ?
                OR name LIKE ?
                OR branch LIKE ?
            )
        """

        search_value = f"%{search}%"


        params.extend([

            search_value,

            search_value,

            search_value

        ])


    # -----------------------------------------------------
    # SORT
    # -----------------------------------------------------

    query += """
        ORDER BY id
    """


    cursor.execute(
        query,
        params
    )


    students = cursor.fetchall()


    # -----------------------------------------------------
    # CREATE REPORT DATA
    # -----------------------------------------------------

    students_report = []


    for student in students:


        student_id = student[0]

        roll_no = student[1]

        name = student[2]

        branch = student[3]

        year = student[4]


        # -------------------------------------------------
        # PRESENT DAYS FOR THIS STUDENT
        # -------------------------------------------------

        cursor.execute("""
            SELECT COUNT(DISTINCT date)
            FROM attendance
            WHERE student_id = ?
            AND status = 'Present'
        """, (student_id,))


        present_count = cursor.fetchone()[0]


        # -------------------------------------------------
        # ABSENT DAYS
        # -------------------------------------------------

        absent_count = max(

            total_days - present_count,

            0

        )


        # -------------------------------------------------
        # ATTENDANCE PERCENTAGE
        # -------------------------------------------------

        if total_days > 0:

            percentage = round(

                (
                    present_count
                    /
                    total_days
                )
                * 100,

                1

            )

        else:

            percentage = 0


        # -------------------------------------------------
        # SELECTED DATE STATUS
        # -------------------------------------------------

        cursor.execute("""
            SELECT status
            FROM attendance
            WHERE student_id = ?
            AND date = ?
            LIMIT 1
        """, (
            student_id,
            selected_date
        ))


        status_result = cursor.fetchone()


        if status_result:

            selected_status = status_result[0]

        else:

            if date_has_records:

                selected_status = "Absent"

            else:

                selected_status = "Not Recorded"


        # -------------------------------------------------
        # ADD STUDENT REPORT
        # -------------------------------------------------

        students_report.append({

            "id": student_id,

            "roll_no": roll_no,

            "name": name,

            "branch": branch,

            "year": year,

            "present": present_count,

            "absent": absent_count,

            "percentage": percentage,

            "selected_status": selected_status

        })


    # -----------------------------------------------------
    # SELECTED DATE SUMMARY
    # -----------------------------------------------------

    present_selected = sum(

        1

        for student in students_report

        if student["selected_status"] == "Present"

    )


    absent_selected = sum(

        1

        for student in students_report

        if student["selected_status"] == "Absent"

    )


    # -----------------------------------------------------
    # OVERALL ATTENDANCE
    # -----------------------------------------------------

    total_possible = (

        len(students_report)

        *

        total_days

    )


    total_present = sum(

        student["present"]

        for student in students_report

    )


    if total_possible > 0:

        overall_percentage = round(

            (
                total_present
                /
                total_possible
            )
            * 100,

            1

        )

    else:

        overall_percentage = 0


    # -----------------------------------------------------
    # CLOSE DATABASE
    # -----------------------------------------------------

    conn.close()


    # -----------------------------------------------------
    # SEND DATA TO HTML
    # -----------------------------------------------------

    return render_template(

        "reports.html",

        students_report=students_report,

        branches=branches,

        selected_date=selected_date,

        selected_branch=selected_branch,

        search=search,

        total_days=total_days,

        date_has_records=date_has_records,

        present_selected=present_selected,

        absent_selected=absent_selected,

        overall_percentage=overall_percentage

    )

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    # =====================================================
    # TOTAL NUMBER OF ATTENDANCE DAYS
    # =====================================================

    cursor.execute(
        """
        SELECT COUNT(DISTINCT date)
        FROM attendance
        """
    )

    total_days = cursor.fetchone()[0]

    # =====================================================
    # GET ALL STUDENTS WITH ATTENDANCE
    # =====================================================

    cursor.execute(
        """
        SELECT
            s.id,
            s.roll_no,
            s.name,
            s.branch,
            s.year,

            ? AS total_days,

            COUNT(
                CASE
                    WHEN a.status = 'Present'
                    THEN 1
                END
            ) AS present_days,

            ? -
            COUNT(
                CASE
                    WHEN a.status = 'Present'
                    THEN 1
                END
            ) AS absent_days

        FROM students s

        LEFT JOIN attendance a
        ON s.id = a.student_id

        GROUP BY
            s.id,
            s.roll_no,
            s.name,
            s.branch,
            s.year

        ORDER BY s.id
        """,
        (
            total_days,
            total_days
        )
    )

    students = cursor.fetchall()

    # =====================================================
    # TODAY'S DATE
    # =====================================================

    today = datetime.now().strftime(
        "%Y-%m-%d"
    )

    # =====================================================
    # PRESENT TODAY
    # =====================================================

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM attendance
        WHERE date=?
        AND status='Present'
        """,
        (today,)
    )

    present_today = cursor.fetchone()[0]

    # =====================================================
    # ABSENT TODAY
    # =====================================================

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM students
        WHERE id NOT IN
        (
            SELECT student_id
            FROM attendance
            WHERE date=?
            AND status='Present'
        )
        """,
        (today,)
    )

    absent_today = cursor.fetchone()[0]

    # =====================================================
    # ATTENDANCE RECORDS
    # =====================================================

    cursor.execute(
        """
        SELECT
            attendance.id,
            students.roll_no,
            students.name,
            students.branch,
            students.year,
            attendance.date,
            attendance.status

        FROM attendance

        JOIN students
        ON attendance.student_id = students.id

        ORDER BY
            attendance.date DESC,
            attendance.id DESC
        """
    )

    attendance_records = cursor.fetchall()

    conn.close()

    # =====================================================
    # SEND DATA TO reports.html
    # =====================================================

    return render_template(
        "reports.html",

        students=students,

        attendance_records=attendance_records,

        total_students=len(students),

        present_today=present_today,

        absent_today=absent_today,

        today=today
    )
# =========================================================
# INDIVIDUAL STUDENT ATTENDANCE
# =========================================================

@app.route("/student-attendance/<int:student_id>")
def student_attendance(student_id):

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    # Get student details
    cursor.execute("""
        SELECT id, roll_no, name, branch, year, email
        FROM students
        WHERE id = ?
    """, (student_id,))

    student = cursor.fetchone()

    if not student:
        conn.close()
        return "Student not found", 404

    # Get attendance records
    cursor.execute("""
        SELECT date, status
        FROM attendance
        WHERE student_id = ?
        ORDER BY date DESC
    """, (student_id,))

    attendance_records = cursor.fetchall()

    # Calculate attendance
    total_days = len(attendance_records)

    present_days = sum(
        1 for record in attendance_records
        if record[1] == "Present"
    )

    absent_days = total_days - present_days

    if total_days > 0:
        attendance_percentage = round(
            (present_days / total_days) * 100,
            1
        )
    else:
        attendance_percentage = 0

    conn.close()

    return render_template(
        "student_attendance.html",
        student=student,
        attendance_records=attendance_records,
        total_days=total_days,
        present_days=present_days,
        absent_days=absent_days,
        attendance_percentage=attendance_percentage
    )

# =========================================================
# RECOGNIZE FACE FROM BROWSER CAMERA
# =========================================================

@app.route("/recognize-frame", methods=["POST"])
def recognize_frame():

    data = request.get_json()

    if not data or "image" not in data:

        return jsonify({
            "success": False,
            "message": "No image received."
        }), 400

    try:

        # =================================================
        # CAMERA IMAGE
        # =================================================

        image_data = data["image"]

        if "," in image_data:

            image_data = image_data.split(",", 1)[1]

        image_bytes = base64.b64decode(
            image_data
        )

        image_array = np.frombuffer(
            image_bytes,
            dtype=np.uint8
        )

        frame = cv2.imdecode(
            image_array,
            cv2.IMREAD_COLOR
        )

        if frame is None:

            return jsonify({
                "success": False,
                "message": "Could not read image."
            }), 400

        # =================================================
        # GRAYSCALE
        # =================================================

        gray = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2GRAY
        )

        # =================================================
        # FACE DETECTION
        # =================================================

        faces = face_detector.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(100, 100)
        )

        if len(faces) == 0:

            return jsonify({
                "success": False,
                "message": "No face detected."
            })

        # =================================================
        # FIRST FACE
        # =================================================

        x, y, w, h = faces[0]

        face = gray[
            y:y+h,
            x:x+w
        ]

        # =================================================
        # FACE RECOGNITION
        # =================================================

        student_id, confidence = recognizer.predict(
            face
        )

        print(
            "Predicted:",
            student_id,
            "Confidence:",
            confidence
        )

        # =================================================
        # UNKNOWN FACE
        # =================================================

        if confidence >= 80:

            return jsonify({
                "success": False,
                "message": "Unknown face."
            })

        # =================================================
        # GET STUDENT
        # =================================================

        roll_no = str(student_id)

        conn = sqlite3.connect(
            "database.db"
        )

        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT
                id,
                roll_no,
                name
            FROM students
            WHERE roll_no=?
            """,
            (roll_no,)
        )

        student = cursor.fetchone()

        if not student:

            conn.close()

            return jsonify({
                "success": False,
                "message":
                f"Student with roll number {roll_no} not found."
            })

        student_db_id = student[0]
        student_roll = student[1]
        student_name = student[2]

        # =================================================
        # TODAY
        # =================================================

        today = datetime.now().strftime(
            "%Y-%m-%d"
        )

        # =================================================
        # CHECK ALREADY MARKED
        # =================================================

        cursor.execute(
            """
            SELECT id
            FROM attendance
            WHERE student_id=?
            AND date=?
            """,
            (
                student_db_id,
                today
            )
        )

        already_marked = cursor.fetchone()

        # =================================================
        # ALREADY PRESENT
        # =================================================

        if already_marked:

            message = (
                f"{student_name} "
                f"already marked present today."
            )

            print(message)

        # =================================================
        # MARK PRESENT
        # =================================================

        else:

            cursor.execute(
                """
                INSERT INTO attendance
                (
                    student_id,
                    date,
                    status
                )
                VALUES (?, ?, ?)
                """,
                (
                    student_db_id,
                    today,
                    "Present"
                )
            )

            conn.commit()

            message = (
                f"{student_name} "
                f"marked present successfully! ✅"
            )

            print(message)

        # =================================================
        # CLOSE DATABASE
        # =================================================

        conn.close()

        # =================================================
        # SEND RESULT
        # =================================================

        return jsonify({

            "success": True,

            "student_id":
                student_db_id,

            "roll_no":
                student_roll,

            "name":
                student_name,

            "confidence":
                round(confidence, 2),

            "message":
                message
        })

    except Exception as e:

        print(
            "Recognition error:",
            e
        )

        return jsonify({

            "success": False,

            "message":
                str(e)

        }), 500


# =========================================================
# TEST ROUTE
# =========================================================

@app.route("/something")
def something():

    return "Something is working!"


# =========================================================
# START FLASK
# =========================================================
# =========================================================
# MONTHLY ATTENDANCE REPORT
# =========================================================

@app.route("/monthly-report")
def monthly_report():

    # Get selected month
    selected_month = request.args.get(
        "month",
        datetime.now().strftime("%Y-%m")
    )

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    # -----------------------------------------------------
    # GET STUDENTS
    # -----------------------------------------------------

    cursor.execute("""
        SELECT id, roll_no, name, branch, year
        FROM students
        ORDER BY id
    """)

    students = cursor.fetchall()

    # -----------------------------------------------------
    # GET NUMBER OF ATTENDANCE DAYS IN MONTH
    # -----------------------------------------------------

    cursor.execute("""
        SELECT COUNT(DISTINCT date)
        FROM attendance
        WHERE date LIKE ?
        AND status = 'Present'
    """, (
        selected_month + "%",
    ))

    total_days = cursor.fetchone()[0]

    # -----------------------------------------------------
    # CREATE MONTHLY REPORT
    # -----------------------------------------------------

    monthly_students = []

    for student in students:

        student_id = student[0]
        roll_no = student[1]
        name = student[2]
        branch = student[3]
        year = student[4]

        # Present days
        cursor.execute("""
            SELECT COUNT(DISTINCT date)
            FROM attendance
            WHERE student_id = ?
            AND date LIKE ?
            AND status = 'Present'
        """, (
            student_id,
            selected_month + "%"
        ))

        present = cursor.fetchone()[0]

        # Absent days
        absent = max(
            total_days - present,
            0
        )

        # Percentage
        if total_days > 0:

            percentage = round(
                (present / total_days) * 100,
                1
            )

        else:

            percentage = 0

        monthly_students.append({

            "roll_no": roll_no,

            "name": name,

            "branch": branch,

            "year": year,

            "present": present,

            "absent": absent,

            "percentage": percentage

        })

    # -----------------------------------------------------
    # SUMMARY
    # -----------------------------------------------------

    total_students = len(monthly_students)

    total_present = sum(
        student["present"]
        for student in monthly_students
    )

    total_absent = sum(
        student["absent"]
        for student in monthly_students
    )

    total_possible = (
        total_students *
        total_days
    )

    if total_possible > 0:

        overall_percentage = round(
            (total_present / total_possible) * 100,
            1
        )

    else:

        overall_percentage = 0

    conn.close()

    return render_template(
        "monthly_report.html",

        monthly_students=monthly_students,

        selected_month=selected_month,

        total_days=total_days,

        total_students=total_students,

        total_present=total_present,

        total_absent=total_absent,

        overall_percentage=overall_percentage
    )


# =========================================================
# EXPORT ATTENDANCE CSV
# =========================================================

@app.route("/export-attendance")
def export_attendance():

    import csv
    from io import StringIO
    from flask import Response

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            students.roll_no,
            students.name,
            students.branch,
            students.year,
            attendance.date,
            attendance.status
        FROM attendance
        JOIN students
        ON attendance.student_id = students.id
        ORDER BY attendance.date DESC,
                 students.roll_no
    """)

    records = cursor.fetchall()

    conn.close()

    # Create CSV
    output = StringIO()

    writer = csv.writer(output)

    # Header
    writer.writerow([
        "Roll Number",
        "Student Name",
        "Branch",
        "Year",
        "Date",
        "Status"
    ])

    # Data
    for record in records:

        writer.writerow(record)

    # Return file
    response = Response(
        output.getvalue(),
        mimetype="text/csv"
    )

    response.headers["Content-Disposition"] = (
        "attachment; filename=attendance_report.csv"
    )

    return response
if __name__ == "__main__":

    app.run(
        debug=True
    )