import cv2
import sqlite3
from datetime import datetime


# =========================================================
# CREATE ATTENDANCE TABLE
# =========================================================

conn = sqlite3.connect("database.db")
cursor = conn.cursor()

cursor.execute("""
    CREATE TABLE IF NOT EXISTS attendance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        roll_no TEXT NOT NULL,
        date TEXT NOT NULL,
        time TEXT NOT NULL,
        status TEXT NOT NULL,
        UNIQUE(roll_no, date)
    )
""")

conn.commit()
conn.close()


# =========================================================
# FACE DETECTOR
# =========================================================

face_detector = cv2.CascadeClassifier(
    cv2.data.haarcascades +
    "haarcascade_frontalface_default.xml"
)


# =========================================================
# LOAD TRAINED MODEL
# =========================================================

recognizer = cv2.face.LBPHFaceRecognizer_create()

recognizer.read(
    "encodings/face_model.yml"
)

print("Face recognition model loaded.")


# =========================================================
# FUNCTION TO MARK ATTENDANCE
# =========================================================

def mark_attendance(roll_no):

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    today = datetime.now().strftime("%Y-%m-%d")
    current_time = datetime.now().strftime("%H:%M:%S")

    # Get student name
    cursor.execute(
        "SELECT name FROM students WHERE roll_no=?",
        (str(roll_no),)
    )

    student = cursor.fetchone()

    if student:
        name = student[0]
    else:
        name = "Unknown Student"

    # Insert attendance
    cursor.execute(
        """
        INSERT OR IGNORE INTO attendance
        (roll_no, date, time, status)
        VALUES (?, ?, ?, ?)
        """,
        (
            str(roll_no),
            today,
            current_time,
            "Present"
        )
    )

    conn.commit()

    if cursor.rowcount == 1:

        print(
            f"Attendance marked: "
            f"{roll_no} - {name} - {current_time}"
        )

        message = f"{name} - Present"

    else:

        print(
            f"{name} already marked present today."
        )

        message = f"{name} - Already Present"

    conn.close()

    return message


# =========================================================
# START CAMERA
# =========================================================

camera = cv2.VideoCapture(0)

if not camera.isOpened():

    print("Could not access camera.")

    exit()


print("Camera started.")
print("Look at the camera.")
print("Press Q to quit.")


# =========================================================
# FACE RECOGNITION
# =========================================================

while True:

    success, frame = camera.read()

    if not success:

        print("Could not read camera.")

        break


    gray = cv2.cvtColor(
        frame,
        cv2.COLOR_BGR2GRAY
    )


    faces = face_detector.detectMultiScale(
        gray,
        scaleFactor=1.1,
        minNeighbors=5,
        minSize=(100, 100)
    )


    for (x, y, w, h) in faces:

        face = gray[y:y+h, x:x+w]


        student_id, confidence = recognizer.predict(face)


        # =================================================
        # RECOGNIZED
        # =================================================

        if confidence < 80:

            roll_no = student_id

            attendance_message = mark_attendance(
                roll_no
            )

            text = f"Student {roll_no}"

            color = (0, 255, 0)


        # =================================================
        # UNKNOWN
        # =================================================

        else:

            text = "Unknown"

            color = (0, 0, 255)


        # =================================================
        # DRAW FACE BOX
        # =================================================

        cv2.rectangle(
            frame,
            (x, y),
            (x + w, y + h),
            color,
            2
        )


        # =================================================
        # DISPLAY NAME
        # =================================================

        cv2.putText(
            frame,
            text,
            (x, y - 35),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            color,
            2
        )


        # =================================================
        # DISPLAY CONFIDENCE
        # =================================================

        cv2.putText(
            frame,
            f"Confidence: {confidence:.0f}",
            (x, y - 10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            color,
            2
        )


    # =====================================================
    # SHOW CAMERA
    # =====================================================

    cv2.imshow(
        "Smart Attendance - Face Recognition",
        frame
    )


    # Press Q to quit

    if cv2.waitKey(1) & 0xFF == ord("q"):

        break


# =========================================================
# CLOSE CAMERA
# =========================================================

camera.release()

cv2.destroyAllWindows()