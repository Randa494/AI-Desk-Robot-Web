// Focus detection: same rules and limits as computer_vision/focus_detection.py.
// Head pose comes from MediaPipe's face matrix instead of OpenCV.

import { CONFIG } from "./config.js";

const VERSION = "0.10.14";
const CDN = `https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@${VERSION}`;
const MODEL = "https://storage.googleapis.com/mediapipe-models/face_landmarker/" +
  "face_landmarker/float16/1/face_landmarker.task";

const CALIBRATION_FRAMES = 30;

export async function createLandmarker() {
  const { FaceLandmarker, FilesetResolver } = await import(`${CDN}/vision_bundle.mjs`);
  const files = await FilesetResolver.forVisionTasks(`${CDN}/wasm`);
  return FaceLandmarker.createFromOptions(files, {
    baseOptions: { modelAssetPath: MODEL },
    runningMode: "VIDEO",
    numFaces: 1,
    outputFacialTransformationMatrixes: true,
  });
}

const degrees = radians => radians * 180 / Math.PI;
const mean = values => values.reduce((a, b) => a + b, 0) / values.length;
const median = values => {
  const sorted = [...values].sort((a, b) => a - b);
  const middle = Math.floor(sorted.length / 2);
  return sorted.length % 2 ? sorted[middle] : (sorted[middle - 1] + sorted[middle]) / 2;
};

// matrix: 4x4, column by column. Its third column is where the face points.
export function headPose(matrix) {
  return {
    yaw: degrees(Math.atan2(matrix[8], matrix[10])),
    pitch: degrees(Math.atan2(-matrix[9], matrix[10])),    // positive: down
  };
}

// Where the iris sits between the eye corners, 0..1, averaged over both eyes
export function gazeRatio(landmarks, width, height) {
  const x = i => landmarks[i].x * width;
  const ratio = (iris, a, b) => {
    const left = Math.min(x(a), x(b));
    const right = Math.max(x(a), x(b));
    return (x(iris) - left) / Math.max(right - left, 1);
  };
  return (ratio(468, 33, 133) + ratio(473, 362, 263)) / 2;
}

export class FocusDetector {
  constructor() {
    this.recalibrate();
  }

  recalibrate() {
    this.samples = [];
    this.neutral = null;
    this.history = [];
    this.condition = null;
    this.since = 0;
  }

  get calibration() {
    return this.neutral ? null : this.samples.length;
  }

  // face: {yaw, pitch, gaze} or null. now: seconds.
  update(face, now) {
    if (!face) {
      this.history = [];
      return this.timed("AWAY", now, CONFIG.AWAY_SECONDS);
    }

    if (!this.neutral) {
      this.samples.push(face);
      if (this.samples.length >= CALIBRATION_FRAMES) {
        this.neutral = {};
        for (const key of ["yaw", "pitch", "gaze"]) {
          this.neutral[key] = median(this.samples.map(s => s[key]));
        }
      }
      this.condition = null;
      return "CALIBRATING";
    }

    this.history.push(face);
    if (this.history.length > 10) this.history.shift();
    const off = key => mean(this.history.map(s => s[key])) - this.neutral[key];

    const away = Math.abs(off("yaw")) > CONFIG.YAW_LIMIT ||
      Math.abs(off("gaze")) > CONFIG.GAZE_LIMIT ||
      off("pitch") > CONFIG.PITCH_DOWN_LIMIT;

    return away ? this.timed("DISTRACTED", now, CONFIG.DISTRACTION_SECONDS)
                : this.timed("FOCUSED", now, 0);
  }

  timed(condition, now, wait) {
    if (condition !== this.condition) {
      this.condition = condition;
      this.since = now;
    }
    return now - this.since >= wait ? condition : "CHECKING";
  }
}
