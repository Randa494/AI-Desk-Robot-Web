
import cv2
import mediapipe as mp


class FaceDetector:

    def __init__(self, min_confidence=0.5):

        self.mp_face_detection = mp.solutions.face_detection

        self.detector = self.mp_face_detection.FaceDetection(
            model_selection=0,
            min_detection_confidence=min_confidence
        )

    def detect(self, frame):
        """Detect faces and return detection results."""

        rgb_frame = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        results = self.detector.process(rgb_frame)

        return results.detections

    def draw_faces(self, frame, detections):
        """Draw bounding boxes around detected faces."""

        height, width, _ = frame.shape

        if detections:

            for detection in detections:

                bbox = detection.location_data.relative_bounding_box

                x = int(bbox.xmin * width)
                y = int(bbox.ymin * height)

                box_width = int(bbox.width * width)
                box_height = int(bbox.height * height)

                cv2.rectangle(
                    frame,
                    (x, y),
                    (x + box_width, y + box_height),
                    (0, 255, 0),
                    2
                )

                confidence = detection.score[0]

                cv2.putText(
                    frame,
                    f"Face: {confidence:.2f}",
                    (x, max(y - 10, 20)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 255, 0),
                    2
                )

        return frame

    def close(self):
        self.detector.close()
