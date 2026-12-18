import cv2
import os
import numpy as np

dataset_path = "dataset"

faces = []
labels = []

face_detector = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
)

for student_id in os.listdir(dataset_path):

    student_folder = os.path.join(dataset_path, student_id)

    if not os.path.isdir(student_folder):
        continue

    for image_name in os.listdir(student_folder):

        image_path = os.path.join(
            student_folder,
            image_name
        )

        image = cv2.imread(image_path)

        if image is None:
            continue

        gray = cv2.cvtColor(
            image,
            cv2.COLOR_BGR2GRAY
        )

        detected_faces = face_detector.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(100, 100)
        )

        for (x, y, w, h) in detected_faces:

            face = gray[y:y+h, x:x+w]

            faces.append(face)

            labels.append(int(student_id))

print("Faces found:", len(faces))
print("Students found:", set(labels))

if len(faces) == 0:

    print("No faces found.")
    exit()

recognizer = cv2.face.LBPHFaceRecognizer_create()

recognizer.train(
    faces,
    np.array(labels)
)

os.makedirs("encodings", exist_ok=True)

recognizer.write(
    "encodings/face_model.yml"
)

print("Training completed successfully!")
print("Model saved to encodings/face_model.yml")