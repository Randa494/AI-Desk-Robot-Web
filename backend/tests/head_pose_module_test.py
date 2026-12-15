import numpy as np
import cv2

from computer_vision.camera import Camera
from computer_vision.head_pose import HeadPoseEstimator


camera = Camera()
head_pose = HeadPoseEstimator()

calibration_samples = []
neutral_pose = None

try:
    camera.start()

    while True:

        frame = camera.get_frame()

        if frame is None:
            break

        pose = head_pose.estimate(frame)

        if pose is not None:

            if neutral_pose is None:

                calibration_samples.append([
                    pose["pitch"],
                    pose["yaw"],
                    pose["roll"]
                ])

                cv2.putText(
                    frame,
                    f"Calibrating: {len(calibration_samples)}/30",
                    (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7, (0, 255, 255), 2
                )

                if len(calibration_samples) == 30:
                    neutral_pose = np.mean(
                        calibration_samples,
                        axis=0
                    )

                    print("Calibration completed!")
                    print("Neutral pose:", neutral_pose)

            else:

                pitch = pose["pitch"] - neutral_pose[0]
                yaw = pose["yaw"] - neutral_pose[1]
                roll = pose["roll"] - neutral_pose[2]

                cv2.putText(
                    frame, f"Pitch: {pitch:.1f}",
                    (20, 40), cv2.FONT_HERSHEY_SIMPLEX,
                    0.7, (0, 255, 0), 2
                )

                cv2.putText(
                    frame, f"Yaw: {yaw:.1f}",
                    (20, 70), cv2.FONT_HERSHEY_SIMPLEX,
                    0.7, (0, 255, 0), 2
                )

                cv2.putText(
                    frame, f"Roll: {roll:.1f}",
                    (20, 100), cv2.FONT_HERSHEY_SIMPLEX,
                    0.7, (0, 255, 0), 2
                )

        cv2.imshow("AI Desk Robot - Head Pose Module", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

finally:
    head_pose.close()
    camera.release()
