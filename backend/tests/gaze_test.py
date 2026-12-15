
import cv2
import mediapipe as mp
import numpy as np

mp_face_mesh = mp.solutions.face_mesh

cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("Cannot open camera")
    exit()


def get_ratio(iris_x, iris_y, corner1, corner2, upper, lower):
    # Normalize iris position inside the eye
    eye_left = min(corner1[0], corner2[0])
    eye_right = max(corner1[0], corner2[0])

    eye_top = min(upper[1], lower[1])
    eye_bottom = max(upper[1], lower[1])

    horizontal = (iris_x - eye_left) / max(eye_right - eye_left, 1)
    vertical = (iris_y - eye_top) / max(eye_bottom - eye_top, 1)

    return horizontal, vertical


with mp_face_mesh.FaceMesh(
    max_num_faces=1,
    refine_landmarks=True,
    min_detection_confidence=0.5,
    min_tracking_confidence=0.5
) as face_mesh:

    print("Gaze Estimation Started!")

    while True:
        ret, frame = cap.read()

        if not ret:
            break

        height, width, _ = frame.shape

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = face_mesh.process(rgb_frame)

        if results.multi_face_landmarks:

            landmarks = results.multi_face_landmarks[0].landmark

            def point(index):
                lm = landmarks[index]
                return (
                    int(lm.x * width),
                    int(lm.y * height)
                )

            # Iris centers
            left_iris = point(468)
            right_iris = point(473)

            # Eye corners and eyelids
            left_eye_points = [
                point(33), point(133),
                point(159), point(145)
            ]

            right_eye_points = [
                point(362), point(263),
                point(386), point(374)
            ]

            # Calculate gaze ratios for both eyes
            left_h, left_v = get_ratio(
                left_iris[0], left_iris[1],
                *left_eye_points
            )

            right_h, right_v = get_ratio(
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

            # Draw iris positions
            cv2.circle(frame, left_iris, 4, (0, 255, 0), -1)
            cv2.circle(frame, right_iris, 4, (0, 255, 0), -1)

            cv2.putText(
                frame,
                f"Horizontal: {horizontal_gaze}",
                (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7, (0, 255, 0), 2
            )

            cv2.putText(
                frame,
                f"Vertical: {vertical_gaze}",
                (20, 75),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7, (0, 255, 0), 2
            )

            cv2.putText(
                frame,
                f"H: {horizontal_ratio:.2f}  V: {vertical_ratio:.2f}",
                (20, 110),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6, (255, 255, 0), 2
            )

        cv2.imshow("AI Desk Robot - Gaze Estimation", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

cap.release()
cv2.destroyAllWindows()
