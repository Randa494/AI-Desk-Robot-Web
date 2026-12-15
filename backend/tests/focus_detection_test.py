
import cv2
import mediapipe as mp
import numpy as np
import time

mp_face_mesh = mp.solutions.face_mesh

cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("Cannot open camera")
    exit()

# Face model points for head pose
face_3d_model = np.array([
    (0.0, 0.0, 0.0),
    (0.0, -330.0, -65.0),
    (-225.0, 170.0, -135.0),
    (225.0, 170.0, -135.0),
    (-150.0, -150.0, -125.0),
    (150.0, -150.0, -125.0)
], dtype=np.float64)

landmark_ids = [1, 152, 33, 263, 61, 291]

# Timing thresholds in seconds
DISTRACTION_TIME = 3.0
AWAY_TIME = 3.0

state = "UNCERTAIN"
condition_start = None
condition_type = None

from collections import deque

yaw_history = deque(maxlen=10)
pitch_history = deque(maxlen=10)
gaze_h_history = deque(maxlen=10)
gaze_v_history = deque(maxlen=10)


def get_gaze_ratio(iris, corner1, corner2, upper, lower):

    eye_left = min(corner1[0], corner2[0])
    eye_right = max(corner1[0], corner2[0])

    eye_top = min(upper[1], lower[1])
    eye_bottom = max(upper[1], lower[1])

    horizontal = (iris[0] - eye_left) / max(
        eye_right - eye_left, 1
    )

    vertical = (iris[1] - eye_top) / max(
        eye_bottom - eye_top, 1
    )

    return horizontal, vertical



def update_state(condition, now):

    global state, condition_start, condition_type

    # Start a new timer when the condition changes
    if condition != condition_type:
        condition_type = condition
        condition_start = now

    elapsed = now - condition_start

    if condition == "AWAY":

        if elapsed >= AWAY_TIME:
            state = "AWAY"
        else:
            state = "CHECKING"

    elif condition == "DISTRACTED":

        if elapsed >= DISTRACTION_TIME:
            state = "DISTRACTED"
        else:
            state = "CHECKING"

    elif condition == "FOCUSED":
        state = "FOCUSED"

    else:
        state = "UNCERTAIN"


with mp_face_mesh.FaceMesh(
    max_num_faces=1,
    refine_landmarks=True,
    min_detection_confidence=0.5,
    min_tracking_confidence=0.5
) as face_mesh:

    print("Focus Detection Started!")

    while True:

        ret, frame = cap.read()

        if not ret:
            break

        now = time.monotonic()

        height, width, _ = frame.shape

        rgb_frame = cv2.cvtColor(
            frame, cv2.COLOR_BGR2RGB
        )

        results = face_mesh.process(rgb_frame)

        condition = "UNCERTAIN"

        if results.multi_face_landmarks:

            landmarks = results.multi_face_landmarks[0].landmark

            def point(index):
                lm = landmarks[index]
                return (
                    int(lm.x * width),
                    int(lm.y * height)
                )

            # Get face points
            face_2d = np.array(
                [point(i) for i in landmark_ids],
                dtype=np.float64
            )

            # Camera matrix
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
                    face_3d_model,
                    face_2d,
                    camera_matrix,
                    distortion,
                    flags=cv2.SOLVEPNP_ITERATIVE
                )
            )

            if success:

                rotation_matrix, _ = cv2.Rodrigues(
                    rotation_vector
                )

                angles = cv2.RQDecomp3x3(
                    rotation_matrix
                )[0]

                pitch = angles[0]
                yaw = angles[1]
                roll = angles[2]

                # Smooth head pose values
                yaw_history.append(yaw)
                pitch_history.append(pitch)

                yaw = np.mean(yaw_history)
                pitch = np.mean(pitch_history)

                # Gaze estimation
                left_iris = point(468)
                right_iris = point(473)

                left_h, left_v = get_gaze_ratio(
                    left_iris,
                    point(33), point(133),
                    point(159), point(145)
                )

                right_h, right_v = get_gaze_ratio(
                    right_iris,
                    point(362), point(263),
                    point(386), point(374)
                )

                h_ratio = (left_h + right_h) / 2
                v_ratio = (left_v + right_v) / 2

                # Smooth gaze values
                gaze_h_history.append(h_ratio)
                gaze_v_history.append(v_ratio)

                h_ratio = np.mean(gaze_h_history)
                v_ratio = np.mean(gaze_v_history)

                # Draw iris points
                cv2.circle(
                    frame, left_iris, 3, (0, 255, 0), -1
                )

                cv2.circle(
                    frame, right_iris, 3, (0, 255, 0), -1
                )

                # Initial heuristic rules
                # Temporarily use yaw only.
                # Pitch is not calibrated yet.

                head_away = abs(yaw) > 20

                eyes_away = (
                    h_ratio < 0.38 or h_ratio > 0.62
                    or v_ratio < 0.30 or v_ratio > 0.70
                )

                if head_away or eyes_away:
                    condition = "DISTRACTED"
                else:
                    condition = "FOCUSED"

                cv2.putText(
                    frame,
                    f"Yaw: {yaw:.1f} Pitch: {pitch:.1f}",
                    (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6, (255, 255, 0), 2
                )

                cv2.putText(
                    frame,
                    f"Gaze H: {h_ratio:.2f} V: {v_ratio:.2f}",
                    (20, 70),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6, (255, 255, 0), 2
                )

        else:
            condition = "AWAY"

        update_state(condition, now)

        # Display final state
        cv2.putText(
            frame,
            f"STATUS: {state}",
            (20, height - 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.9, (0, 255, 0), 2
        )

        cv2.imshow(
            "AI Desk Robot - Focus Detection",
            frame
        )

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

cap.release()
cv2.destroyAllWindows()
