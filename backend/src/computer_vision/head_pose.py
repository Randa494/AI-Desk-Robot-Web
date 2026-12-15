
import cv2
import numpy as np

from computer_vision.face_mesh import create_face_mesh


class HeadPoseEstimator:

    def __init__(self):

        # Created on first use of estimate(); not needed when the caller
        # passes landmarks from a shared FaceMesh.
        self.face_mesh = None

        # 3D reference face points
        self.face_3d_model = np.array([
            (0.0, 0.0, 0.0),
            (0.0, -330.0, -65.0),
            (-225.0, 170.0, -135.0),
            (225.0, 170.0, -135.0),
            (-150.0, -150.0, -125.0),
            (150.0, -150.0, -125.0)
        ], dtype=np.float64)

        self.landmark_ids = [1, 152, 33, 263, 61, 291]

    def estimate(self, frame):
        """Estimate head rotation from a camera frame."""

        if self.face_mesh is None:
            self.face_mesh = create_face_mesh()

        rgb_frame = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        results = self.face_mesh.process(rgb_frame)

        if not results.multi_face_landmarks:
            return None

        return self.estimate_from_landmarks(
            results.multi_face_landmarks[0].landmark,
            frame.shape
        )

    def estimate_from_landmarks(self, landmarks, frame_shape):
        """Estimate head rotation from FaceMesh landmarks."""

        height, width, _ = frame_shape

        face_2d = []

        for index in self.landmark_ids:

            landmark = landmarks[index]

            x = int(landmark.x * width)
            y = int(landmark.y * height)

            face_2d.append([x, y])

        face_2d = np.array(
            face_2d,
            dtype=np.float64
        )

        # Approximate camera parameters
        focal_length = width
        center = (width / 2, height / 2)

        camera_matrix = np.array([
            [focal_length, 0, center[0]],
            [0, focal_length, center[1]],
            [0, 0, 1]
        ], dtype=np.float64)

        distortion = np.zeros((4, 1))

        success, rotation_vector, translation_vector = (
            cv2.solvePnP(
                self.face_3d_model,
                face_2d,
                camera_matrix,
                distortion,
                flags=cv2.SOLVEPNP_ITERATIVE
            )
        )

        if not success:
            return None

        rotation_matrix, _ = cv2.Rodrigues(
            rotation_vector
        )

        angles = cv2.RQDecomp3x3(rotation_matrix)[0]

        pitch = float(angles[0])
        yaw = float(angles[1])
        roll = float(angles[2])

        # Normalize pitch to the range [-90, 90]
        if pitch > 90:
            pitch -= 180
        elif pitch < -90:
            pitch += 180

        return {
            "pitch": pitch,
            "yaw": yaw,
            "roll": roll
        }

    def close(self):
        if self.face_mesh is not None:
            self.face_mesh.close()
            self.face_mesh = None
