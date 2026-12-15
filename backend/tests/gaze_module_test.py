
import cv2

from computer_vision.camera import Camera
from computer_vision.gaze_estimation import GazeEstimator


camera = Camera()
gaze_estimator = GazeEstimator()

try:

    camera.start()

    print("Gaze Estimation Module Started!")

    while True:

        frame = camera.get_frame()

        if frame is None:
            break

        gaze = gaze_estimator.estimate(frame)

        if gaze is not None:
            frame = gaze_estimator.draw(frame, gaze)

        cv2.imshow(
            "AI Desk Robot - Gaze Module",
            frame
        )

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

finally:

    gaze_estimator.close()
    camera.release()
