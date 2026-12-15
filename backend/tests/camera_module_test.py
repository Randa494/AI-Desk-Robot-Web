
import cv2
from computer_vision.camera import Camera

camera = Camera()

try:
    camera.start()

    while True:
        frame = camera.get_frame()

        if frame is None:
            print("Failed to capture frame")
            break

        cv2.imshow("AI Desk Robot - Camera Module", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

finally:
    camera.release()
