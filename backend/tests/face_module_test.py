
import cv2

from computer_vision.camera import Camera
from computer_vision.face_detection import FaceDetector


camera = Camera()
face_detector = FaceDetector()

try:
    camera.start()

    while True:

        frame = camera.get_frame()

        if frame is None:
            break

        detections = face_detector.detect(frame)

        frame = face_detector.draw_faces(
            frame,
            detections
        )

        cv2.imshow("AI Desk Robot - Face Module", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

finally:
    face_detector.close()
    camera.release()
