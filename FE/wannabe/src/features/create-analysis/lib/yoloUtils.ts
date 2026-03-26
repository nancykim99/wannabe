import * as ImageManipulator from 'expo-image-manipulator';
import * as FileSystem from 'expo-file-system/legacy';
import { Skia, AlphaType, ColorType } from '@shopify/react-native-skia';

const INPUT_SIZE = 640;
/** YOLOv8n TFLite 출력의 앵커 수 ([1, 84, 8400] 기준) */
const NUM_BOXES = 8400;
/** COCO class 0 (person) 스코어 행 오프셋 */
const PERSON_ROW = 4;
/** 프레임 스코어 산정에 사용할 최소 bbox 면적 (normalized) */
const MIN_PERSON_AREA = 0.01;
/** 사람 bbox의 최대 가로세로 비율 (width/height). 사람은 세로가 더 길어야 한다 */
const MAX_PERSON_ASPECT_RATIO = 1.5;

export type RawDetection = {
  x1: number; // normalized [0, 1]
  y1: number;
  x2: number;
  y2: number;
  confidence: number;
};

// ─── 전처리 ──────────────────────────────────────────────────────────────────

/**
 * 이미지를 640×640으로 리사이즈한 뒤 RGB Float32Array([0, 1])로 변환한다.
 * expo-image-manipulator로 리사이즈, Skia로 RGBA 픽셀을 읽는다.
 */
export async function imageToFloat32Tensor(uri: string): Promise<Float32Array> {
  // 1. 640×640으로 리사이즈
  const { uri: resizedUri } = await ImageManipulator.manipulateAsync(
    uri,
    [{ resize: { width: INPUT_SIZE, height: INPUT_SIZE } }],
    { format: ImageManipulator.SaveFormat.JPEG, compress: 0.7 },
  );

  // 2. base64로 파일 읽기 → Uint8Array 변환 후 임시 파일 삭제
  let base64: string;
  try {
    base64 = await FileSystem.readAsStringAsync(resizedUri, {
      encoding: 'base64',
    });
  } finally {
    await FileSystem.deleteAsync(resizedUri, { idempotent: true });
  }
  let raw = Uint8Array.from(atob(base64), (c) => c.charCodeAt(0));
  // base64 string을 명시적으로 해제하여 GC 유도
  (base64 as unknown) = null;

  // 3. Skia로 JPEG 디코딩
  const skData = Skia.Data.fromBytes(raw);
  // raw 버퍼도 skData로 복사 완료 후 해제
  (raw as unknown) = null;
  const skImage = Skia.Image.MakeImageFromEncoded(skData);
  skData.dispose();
  if (!skImage) throw new Error('이미지 디코딩 실패');

  // 4. RGBA_8888 픽셀 읽기
  //    readPixels 반환 타입이 버전에 따라 Uint8Array 또는 SkData이므로 모두 처리한다.
  let pixels: Uint8Array;
  try {
    const pixelResult = skImage.readPixels(0, 0, {
      width: INPUT_SIZE,
      height: INPUT_SIZE,
      colorType: ColorType.RGBA_8888,
      alphaType: AlphaType.Unpremul,
    });
    if (!pixelResult) throw new Error('픽셀 읽기 실패');

    pixels =
      'bytes' in pixelResult
        ? (pixelResult as { bytes: () => Uint8Array }).bytes()
        : (pixelResult as unknown as Uint8Array);
  } finally {
    skImage.dispose();
  }

  // 5. RGBA → RGB Float32 [0, 1]  (Alpha 채널 제거)
  const tensor = new Float32Array(INPUT_SIZE * INPUT_SIZE * 3);
  for (let i = 0, j = 0; i < pixels.length; i += 4, j += 3) {
    tensor[j] = pixels[i] / 255;
    tensor[j + 1] = pixels[i + 1] / 255;
    tensor[j + 2] = pixels[i + 2] / 255;
  }
  return tensor;
}

// ─── 출력 파싱 ────────────────────────────────────────────────────────────────

/**
 * YOLOv8n TFLite 출력에서 person 클래스 감지 결과를 추출한다.
 *
 * 출력 형식: [1, 84, 8400]
 *   row 0-3 : cx, cy, w, h (normalized, 0~1)
 *   row 4   : person(COCO class 0) score
 */
export function parsePersonDetections(output: Float32Array, confThreshold = 0.25): RawDetection[] {
  const detections: RawDetection[] = [];

  for (let j = 0; j < NUM_BOXES; j++) {
    const score = output[PERSON_ROW * NUM_BOXES + j];
    if (score < confThreshold) continue;

    const cx = output[0 * NUM_BOXES + j];
    const cy = output[1 * NUM_BOXES + j];
    const w = output[2 * NUM_BOXES + j];
    const h = output[3 * NUM_BOXES + j];

    // 사람 bbox는 세로가 가로보다 길어야 함 (텐트·간판 등 오탐 제거)
    if (h <= 0 || w / h > MAX_PERSON_ASPECT_RATIO) continue;

    detections.push({
      x1: Math.max(0, cx - w / 2),
      y1: Math.max(0, cy - h / 2),
      x2: Math.min(1, cx + w / 2),
      y2: Math.min(1, cy + h / 2),
      confidence: score,
    });
  }

  return applyNms(detections, 0.45);
}

// ─── 모션 기반 정적 객체 필터링 ───────────────────────────────────────────────

/**
 * 여러 프레임에 걸쳐 거의 같은 위치에 반복 등장하는 detection을 정적 객체로 판단해 제거한다.
 *
 * - 특정 detection이 전체 프레임의 stabilityThreshold 이상에서 IoU > iouThreshold로 매칭되면
 *   정적 객체(관중/심판)로 간주해 제거한다.
 * - 움직이는 선수는 프레임마다 위치가 달라지므로 필터에서 살아남는다.
 *
 * @param detections   필터링할 단일 프레임의 감지 결과
 * @param allFrameDetections   전체 프레임의 감지 결과 배열
 * @param stabilityThreshold   이 비율 이상의 프레임에서 같은 위치로 등장하면 정적 (기본 0.6)
 * @param iouThreshold   같은 위치 판정에 사용하는 IoU 임계값 (기본 0.4)
 */
export function filterStaticDetections(
  detections: RawDetection[],
  allFrameDetections: RawDetection[][],
  stabilityThreshold = 0.6,
  iouThreshold = 0.4,
): RawDetection[] {
  const totalFrames = allFrameDetections.length;
  if (totalFrames <= 2) return detections;

  return detections.filter((det) => {
    let matchCount = 0;
    for (const frameDetections of allFrameDetections) {
      if (frameDetections.some((other) => iou(det, other) > iouThreshold)) {
        matchCount++;
      }
    }
    // 과반수 이상의 프레임에서 같은 위치 → 정적 → 제거
    return matchCount / totalFrames < stabilityThreshold;
  });
}

// ─── NMS ─────────────────────────────────────────────────────────────────────

function iou(a: RawDetection, b: RawDetection): number {
  const ix1 = Math.max(a.x1, b.x1);
  const iy1 = Math.max(a.y1, b.y1);
  const ix2 = Math.min(a.x2, b.x2);
  const iy2 = Math.min(a.y2, b.y2);
  const intersection = Math.max(0, ix2 - ix1) * Math.max(0, iy2 - iy1);
  const aArea = (a.x2 - a.x1) * (a.y2 - a.y1);
  const bArea = (b.x2 - b.x1) * (b.y2 - b.y1);
  const union = aArea + bArea - intersection;
  return union > 0 ? intersection / union : 0;
}

function applyNms(detections: RawDetection[], iouThreshold: number): RawDetection[] {
  const sorted = [...detections].sort((a, b) => b.confidence - a.confidence);
  const result: RawDetection[] = [];
  const suppressed = new Set<number>();

  for (let i = 0; i < sorted.length; i++) {
    if (suppressed.has(i)) continue;
    result.push(sorted[i]);
    for (let j = i + 1; j < sorted.length; j++) {
      if (!suppressed.has(j) && iou(sorted[i], sorted[j]) > iouThreshold) {
        suppressed.add(j);
      }
    }
  }
  return result;
}

// ─── 프레임 스코어링 ──────────────────────────────────────────────────────────

/** 면적이 MIN_PERSON_AREA 이상인 person 수를 프레임 스코어로 반환한다 */
export function scoreFrame(detections: RawDetection[]): number {
  return detections.filter((d) => (d.x2 - d.x1) * (d.y2 - d.y1) >= MIN_PERSON_AREA).length;
}

// ─── 크롭 ─────────────────────────────────────────────────────────────────────

/** 원본 프레임에서 감지된 사람 bbox 영역을 크롭하여 로컬 URI를 반환한다.
 *  YOLO bbox는 머리를 자주 놓치므로 상단에 추가 패딩을 적용한다. */
export async function cropPersonImage(
  frameUri: string,
  det: RawDetection,
  frameWidth: number,
  frameHeight: number,
): Promise<string> {
  const bboxW = (det.x2 - det.x1) * frameWidth;
  const bboxH = (det.y2 - det.y1) * frameHeight;

  const padX = bboxW * 0.5;
  const padTop = bboxH * 0.8; // 머리 포함을 위해 상단 80%
  const padBottom = bboxH * 0.5; // 발 포함을 위해 하단 50%

  const originX = Math.max(0, Math.round(det.x1 * frameWidth - padX));
  const originY = Math.max(0, Math.round(det.y1 * frameHeight - padTop));
  const x2 = Math.min(frameWidth, Math.round(det.x2 * frameWidth + padX));
  const y2 = Math.min(frameHeight, Math.round(det.y2 * frameHeight + padBottom));
  const width = Math.max(1, x2 - originX);
  const height = Math.max(1, y2 - originY);

  const { uri } = await ImageManipulator.manipulateAsync(
    frameUri,
    [{ crop: { originX, originY, width, height } }],
    { format: ImageManipulator.SaveFormat.JPEG, compress: 0.9 },
  );
  return uri;
}
