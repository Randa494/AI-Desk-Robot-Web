
import cv2

from computer_vision.camera import Camera
from computer_vision.focus_detection import FocusDetector


camera = Camera()
focus_detector = FocusDetector()

try:

    camera.start()

    print("Focus Detection Module Started!")

    while True:

        frame = camera.get_frame()

        if frame is None:
            break

        result = focus_detector.process(frame)

        frame = focus_detector.draw(frame, result)

        cv2.imshow(
            "AI Desk Robot - Focus Detection",
            frame
        )

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

finally:

    focus_detector.close()
    camera.release()
