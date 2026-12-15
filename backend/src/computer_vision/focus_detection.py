
import time
import cv2
import numpy as np

from collections import deque

from computer_vision.face_mesh import create_face_mesh
from computer_vision.head_pose import HeadPoseEstimator
from computer_vision.gaze_estimation import GazeEstimator


class FocusDetector:

    def __init__(self):

        self.face_mesh = create_face_mesh()
        self.head_pose = HeadPoseEstimator()
        self.gaze_estimator = GazeEstimator()

        # Calibration
        self.calibration_samples = []
        self.neutral_yaw = None
        self.neutral_gaze = None
        self.neutral_pitch = None
        self.calibration_frames = 30

        # Smoothing
        self.yaw_history = deque(maxlen=10)
        self.gaze_history = deque(maxlen=10)
        self.pitch_history = deque(maxlen=10)

        # Detection thresholds
        self.YAW_THRESHOLD = 20
        self.GAZE_DEVIATION_THRESHOLD = 0.12
        # Degrees below the calibrated position (positive pitch = down)
        self.PITCH_DOWN_THRESHOLD = 15

        # Timing
        self.DISTRACTION_TIME = 3.0
        self.AWAY_TIME = 3.0

        self.condition_start = None
        self.condition_type = None

        self.state = "CALIBRATING"

    def calibration_progress(self):
        """(samples taken, samples needed), or None once calibrated."""

        if self.neutral_yaw is not None:
            return None

        return len(self.calibration_samples), self.calibration_frames

    def recalibrate(self):
        """Forget the neutral position and measure it again."""

        self.calibration_samples = []
        self.neutral_yaw = None
        self.neutral_gaze = None
        self.neutral_pitch = None
        self.yaw_history.clear()
        self.gaze_history.clear()
        self.pitch_history.clear()
        self.condition_start = None
        self.condition_type = None
        self.state = "CALIBRATING"

    def update_state(self, condition, now):

        if condition != self.condition_type:
            self.condition_type = condition
            self.condition_start = now

        elapsed = now - self.condition_start

        if condition == "AWAY":

            if elapsed >= self.AWAY_TIME:
                self.state = "AWAY"
            else:
                self.state = "CHECKING"

        elif condition == "DISTRACTED":

            if elapsed >= self.DISTRACTION_TIME:
                self.state = "DISTRACTED"
            else:
                self.state = "CHECKING"

        elif condition == "FOCUSED":
            self.state = "FOCUSED"

        else:
            self.state = "UNCERTAIN"

        return self.state

    def process(self, frame):

        now = time.monotonic()

        # Run FaceMesh once and share the landmarks
        results = self.face_mesh.process(
            cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        )

        pose = None
        gaze = None

        if results.multi_face_landmarks:
            landmarks = results.multi_face_landmarks[0].landmark
            pose = self.head_pose.estimate_from_landmarks(
                landmarks, frame.shape
            )
            gaze = self.gaze_estimator.estimate_from_landmarks(
                landmarks, frame.shape
            )

        # No face detected
        if pose is None or gaze is None:

            self.yaw_history.clear()
            self.gaze_history.clear()
            self.pitch_history.clear()

            state = self.update_state("AWAY", now)

            return {
                "status": state,
                "calibrated": self.neutral_yaw is not None,
                "calibration": self.calibration_progress(),
                "pose": None,
                "gaze": None
            }

        yaw = pose["yaw"]

        if self.neutral_yaw is None:

            self.calibration_samples.append({
                "yaw": yaw,
                "pitch": pose["pitch"],
                "gaze": gaze["horizontal_ratio"]
            })

            if len(self.calibration_samples) >= self.calibration_frames:
                self.neutral_yaw = float(
                    np.median([
                        sample["yaw"]
                        for sample in self.calibration_samples
                    ])
                )

                self.neutral_gaze = float(
                    np.median([
                        sample["gaze"]
                        for sample in self.calibration_samples
                    ])
                )

                self.neutral_pitch = float(
                    np.median([
                        sample["pitch"]
                        for sample in self.calibration_samples
                    ])
                )

                print("Focus calibration completed!")
                print("Neutral pitch:", self.neutral_pitch)
                print("Neutral yaw:", self.neutral_yaw)
                print("Neutral gaze:", self.neutral_gaze)

            return {
                "status": "CALIBRATING",
                "calibrated": self.neutral_yaw is not None,
                "calibration": self.calibration_progress(),
                "pose": pose,
                "gaze": gaze
            }


        # Calculate relative yaw
        relative_yaw = yaw - self.neutral_yaw

        self.yaw_history.append(relative_yaw)
        self.gaze_history.append(gaze["horizontal_ratio"])
        self.pitch_history.append(pose["pitch"] - self.neutral_pitch)

        smooth_pitch = float(np.mean(self.pitch_history))
        smooth_yaw = float(np.mean(self.yaw_history))
        smooth_gaze = float(np.mean(self.gaze_history))

        # Calculate deviation from neutral position
        gaze_deviation = smooth_gaze - self.neutral_gaze

        # Attention check: turned sideways, eyes sideways, or head down
        head_away = abs(smooth_yaw) > self.YAW_THRESHOLD

        eyes_away = (
                abs(gaze_deviation) > self.GAZE_DEVIATION_THRESHOLD
        )

        head_down = smooth_pitch > self.PITCH_DOWN_THRESHOLD

        if head_away or eyes_away or head_down:
            condition = "DISTRACTED"
        else:
            condition = "FOCUSED"

        state = self.update_state(condition, now)

        return {
            "status": state,
            "calibrated": True,
            "pose": {
                "pitch": smooth_pitch,
                "yaw": smooth_yaw,
                "roll": pose["roll"]
            },
            "gaze": {
                "horizontal_ratio": smooth_gaze,
                "vertical_ratio": gaze["vertical_ratio"],
                "horizontal_gaze": gaze["horizontal_gaze"],
                "vertical_gaze": gaze["vertical_gaze"]
            }
        }

    def draw(self, frame, result):

        status = result["status"]

        cv2.putText(
            frame,
            f"STATUS: {status}",
            (20, frame.shape[0] - 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.9,
            (0, 255, 0),
            2
        )

        if result["pose"] is not None:

            pose = result["pose"]

            cv2.putText(
                frame,
                f"Yaw: {pose['yaw']:.1f}",
                (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 255, 0),
                2
            )

        if result["pose"] is not None:

            cv2.putText(
                frame,
                f"Pitch: {result['pose']['pitch']:.1f}",
                (20, 100),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 255, 0),
                2
            )

        if result["gaze"] is not None:

            gaze = result["gaze"]

            cv2.putText(
                frame,
                f"Gaze H: {gaze['horizontal_ratio']:.2f}",
                (20, 70),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 255, 0),
                2
            )

        return frame

    def close(self):

        self.face_mesh.close()
        self.head_pose.close()
        self.gaze_estimator.close()
