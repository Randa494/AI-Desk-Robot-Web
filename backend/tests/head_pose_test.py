
import cv2
import mediapipe as mp
import numpy as np

# Initialize MediaPipe Face Mesh
mp_face_mesh = mp.solutions.face_mesh

# Open laptop camera
cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("Error: Cannot open camera")
    exit()

# 3D reference points of a generic face
face_3d_model = np.array([
    (0.0, 0.0, 0.0),          # Nose tip
    (0.0, -330.0, -65.0),     # Chin
    (-225.0, 170.0, -135.0),  # Left eye corner
    (225.0, 170.0, -135.0),   # Right eye corner
    (-150.0, -150.0, -125.0), # Left mouth corner
    (150.0, -150.0, -125.0)   # Right mouth corner
], dtype=np.float64)

# MediaPipe landmark indexes
landmark_ids = [1, 152, 33, 263, 61, 291]

with mp_face_mesh.FaceMesh(
    max_num_faces=1,
    refine_landmarks=True,
    min_detection_confidence=0.5,
    min_tracking_confidence=0.5
) as face_mesh:

    print("Head Pose Estimation Started!")

    while True:
        ret, frame = cap.read()

        if not ret:
            print("Failed to capture frame")
            break

        height, width, _ = frame.shape

        # Convert BGR to RGB
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        # Detect facial landmarks
        results = face_mesh.process(rgb_frame)

        if results.multi_face_landmarks:

            face_landmarks = results.multi_face_landmarks[0]

            # Extract selected 2D facial points
            face_2d = []

            for idx in landmark_ids:
                landmark = face_landmarks.landmark[idx]

                x = int(landmark.x * width)
                y = int(landmark.y * height)

                face_2d.append([x, y])

                cv2.circle(frame, (x, y), 3, (0, 255, 0), -1)

            face_2d = np.array(face_2d, dtype=np.float64)

            # Camera parameters (approximation)
            focal_length = width
            center = (width / 2, height / 2)

            camera_matrix = np.array([
                [focal_length, 0, center[0]],
                [0, focal_length, center[1]],
                [0, 0, 1]
            ], dtype=np.float64)

            distortion_coefficients = np.zeros((4, 1))

            # Estimate head rotation
            success, rotation_vector, translation_vector = cv2.solvePnP(
                face_3d_model,
                face_2d,
                camera_matrix,
                distortion_coefficients,
                flags=cv2.SOLVEPNP_ITERATIVE
            )

            if success:
                rotation_matrix, _ = cv2.Rodrigues(rotation_vector)

                angles = cv2.RQDecomp3x3(rotation_matrix)[0]

                pitch = angles[0]
                yaw = angles[1]
                roll = angles[2]

                # Display angles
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

                # Draw a 3D direction axis from the nose
                nose = face_2d[0]

                axis_length = 100.0

                axis_3d = np.array([
                    (axis_length, 0, 0),
                    (0, axis_length, 0),
                    (0, 0, axis_length)
                ], dtype=np.float64)

                projected_axis, _ = cv2.projectPoints(
                    axis_3d,
                    rotation_vector,
                    translation_vector,
                    camera_matrix,
                    distortion_coefficients
                )

                projected_axis = projected_axis.reshape(-1, 2).astype(int)

                nose_point = tuple(nose.astype(int))

                cv2.line(
                    frame, nose_point,
                    tuple(projected_axis[0]),
                    (0, 0, 255), 3
                )

                cv2.line(
                    frame, nose_point,
                    tuple(projected_axis[1]),
                    (0, 255, 0), 3
                )

                cv2.line(
                    frame, nose_point,
                    tuple(projected_axis[2]),
                    (255, 0, 0), 3
                )

        cv2.imshow("AI Desk Robot - Head Pose", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

cap.release()
cv2.destroyAllWindows()
