import cv2
import os


def detect_face(image_path):

    image = cv2.imread(image_path)

    if image is None:
        print("ERROR: Image could not be loaded.")
        return False

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"

    print("Cascade path:", cascade_path)
    print("Cascade exists:", os.path.exists(cascade_path))

    face_cascade = cv2.CascadeClassifier(cascade_path)

    if face_cascade.empty():
        print("ERROR: Face detector could not be loaded.")
        return False

    faces = face_cascade.detectMultiScale(
        gray,
        scaleFactor=1.1,
        minNeighbors=5,
        minSize=(100, 100)
    )

    return len(faces) > 0

def train_faces():

    dataset_path = "dataset"

    if not os.path.exists(dataset_path):
        return False

    for roll_no in os.listdir(dataset_path):

        student_folder = os.path.join(
            dataset_path,
            roll_no
        )

        if not os.path.isdir(student_folder):
            continue

        for image_name in os.listdir(student_folder):

            image_path = os.path.join(
                student_folder,
                image_name
            )

            if detect_face(image_path):

                print(
                    f"Face detected for student: {roll_no}"
                )

            else:

                print(
                    f"No face detected for student: {roll_no}"
                )

    return True
if __name__ == "__main__":
    train_faces()