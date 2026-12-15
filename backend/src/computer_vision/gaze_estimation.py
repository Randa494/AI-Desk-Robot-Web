
import cv2

from computer_vision.face_mesh import create_face_mesh


class GazeEstimator:

    def __init__(self):

        # Created on first use of estimate(); not needed when the caller
        # passes landmarks from a shared FaceMesh.
        self.face_mesh = None

    @staticmethod
    def get_ratio(iris_x, iris_y, corner1, corner2, upper, lower):

        eye_left = min(corner1[0], corner2[0])
        eye_right = max(corner1[0], corner2[0])

        eye_top = min(upper[1], lower[1])
        eye_bottom = max(upper[1], lower[1])

        horizontal = (
            (iris_x - eye_left) /
            max(eye_right - eye_left, 1)
        )

        vertical = (
            (iris_y - eye_top) /
            max(eye_bottom - eye_top, 1)
        )

        return horizontal, vertical

    def estimate(self, frame):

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
        """Estimate gaze direction from FaceMesh landmarks."""

        height, width, _ = frame_shape

        def point(index):
            lm = landmarks[index]

            return (
                int(lm.x * width),
                int(lm.y * height)
            )

        # Iris centers
        left_iris = point(468)
        right_iris = point(473)

        # Eye landmarks
        left_eye_points = [
            point(33), point(133),
            point(159), point(145)
        ]

        right_eye_points = [
            point(362), point(263),
            point(386), point(374)
        ]

        # Calculate ratios
        left_h, left_v = self.get_ratio(
            left_iris[0], left_iris[1],
            *left_eye_points
        )

        right_h, right_v = self.get_ratio(
            right_iris[0], right_iris[1],
            *right_eye_points
        )

        horizontal_ratio = (left_h + right_h) / 2
        vertical_ratio = (left_v + right_v) / 2

        # Classify horizontal gaze
        if horizontal_ratio < 0.38:
            horizontal_gaze = "IMAGE LEFT"

        elif horizontal_ratio > 0.62:
            horizontal_gaze = "IMAGE RIGHT"

        else:
            horizontal_gaze = "CENTER"

        # Classify vertical gaze
        if vertical_ratio < 0.30:
            vertical_gaze = "UP"

        elif vertical_ratio > 0.70:
            vertical_gaze = "DOWN"

        else:
            vertical_gaze = "CENTER"

        return {
            "horizontal_ratio": horizontal_ratio,
            "vertical_ratio": vertical_ratio,
            "horizontal_gaze": horizontal_gaze,
            "vertical_gaze": vertical_gaze,
            "left_iris": left_iris,
            "right_iris": right_iris
        }

    def draw(self, frame, gaze):

        if gaze is None:
            return frame

        cv2.circle(
            frame, gaze["left_iris"],
            4, (0, 255, 0), -1
        )

        cv2.circle(
            frame, gaze["right_iris"],
            4, (0, 255, 0), -1
        )

        cv2.putText(
            frame,
            f'Horizontal: {gaze["horizontal_gaze"]}',
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7, (0, 255, 0), 2
        )

        cv2.putText(
            frame,
            f'Vertical: {gaze["vertical_gaze"]}',
            (20, 75),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7, (0, 255, 0), 2
        )

        cv2.putText(
            frame,
            f'H: {gaze["horizontal_ratio"]:.2f} '
            f'V: {gaze["vertical_ratio"]:.2f}',
            (20, 110),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6, (255, 255, 0), 2
        )

        return frame

    def close(self):
        if self.face_mesh is not None:
            self.face_mesh.close()
            self.face_mesh = None
