import mediapipe as mp


def create_face_mesh():
    """FaceMesh configured for head pose and gaze (with iris landmarks)."""

    return mp.solutions.face_mesh.FaceMesh(
        max_num_faces=1,
        refine_landmarks=True,
        min_detection_confidence=0.5,
        min_tracking_confidence=0.5
    )
