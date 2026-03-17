import React, { useMemo } from 'react';
import { StyleSheet, View } from 'react-native';
import { Canvas, Path, Circle, Group, Oval, Skia, SkPath } from '@shopify/react-native-skia';

// --- 인터페이스 정의 ---
// 랜드마크(관절)의 3차원 좌표 데이터 타입 (MediaPipe 제공)
export interface Landmark {
  x: number;
  y: number;
  z: number;
}
// 컴포넌트 프롭스: 뼈대 데이터, 화면 가로 크기, 화면 세로 크기
interface Props {
  landmarks: Landmark[];
  width: number;
  height: number;
}
// 2차원 투영 및 거리 계산용 단순 포인트 타입 (z는 선택)
interface Pt {
  x: number;
  y: number;
  z?: number;
}

// --- 관절 인덱스 (MediaPipe Pose 기준 번호 체계) ---
const NOSE = 0; // 코
const LS = 11,
  RS = 12; // 왼쪽/오른쪽 어깨 (어깨 너비 및 상반신 기준)
const LE = 13,
  RE = 14; // 왼쪽/오른쪽 팔꿈치
const LW = 15,
  RW = 16; // 왼쪽/오른쪽 손목
const LH = 23,
  RH = 24; // 왼쪽/오른쪽 골반 (하반신 기준 및 아바타 중심점)
const LK = 25,
  RK = 26; // 왼쪽/오른쪽 무릎
const LA = 27,
  RA = 28; // 왼쪽/오른쪽 발목

// --- 색상 및 두께 프로필 ---
// 아바타의 기본 채우기 색상 및 투명도 (반투명 네온 블루)
const BODY_FILL = 'rgba(0, 180, 255, 0.78)';
// 우측 팔 강조용 색상 (노란색)
const RIGHT_ARM_FILL = 'rgba(255, 230, 0, 0.88)';

// 인체 부위별 굵기 비율 배열 (각 배열의 숫자는 뼈대 진행률에 따른 근육의 팽창도를 나타냄)
const PROFILE_UPPER_ARM = [0.11, 0.14, 0.15, 0.14, 0.11, 0.09]; // 윗팔 삼두/이두 곡선
const PROFILE_FOREARM = [0.1, 0.11, 0.1, 0.08, 0.06]; // 아랫팔 곡선
const PROFILE_THIGH = [0.19, 0.21, 0.2, 0.17, 0.14, 0.11]; // 허벅지 곡선
const PROFILE_CALF = [0.12, 0.14, 0.13, 0.1, 0.07, 0.05]; // 종아리 곡선

// --- 수학 유틸리티 함수 ---
// 두 점 사이의 2D 평면상 직선 거리를 피타고라스의 정리로 계산
function dist(a: Pt, b: Pt): number {
  return Math.sqrt((a.x - b.x) ** 2 + (a.y - b.y) ** 2);
}
// 두 점의 정확히 정중앙(50%) 좌표를 반환
function mid(a: Pt, b: Pt): Pt {
  return { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
}
// 두 점 a와 b 사이에서 t(0~1) 비율만큼 지난 보간(Interpolation) 중간점을 계산
function lerp(a: Pt, b: Pt, t: number): Pt {
  return { x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t };
}

// Skia Path 생성 함수 (팔과 다리를 그리는 함수 + 해당 부위의 평균 Z깊이 반환)
// 단순한 선이 아니라, 근육의 두께(profile)를 반영한 다각형 경로를 그림
function makeLimbPath(
  a: Pt,
  b: Pt,
  profile: number[],
  baseWidth: number,
): { path: SkPath; z: number } {
  const path = Skia.Path.Make();
  const dx = b.x - a.x,
    dy = b.y - a.y; // 뼈대의 x,y 직교 거리
  const len = Math.sqrt(dx * dx + dy * dy); // 뼈대의 실제 길이
  // z값은 두 관절뼈의 중앙 깊이값 평균으로 사용
  const z = ((a.z || 0) + (b.z || 0)) / 2;

  if (len < 3) return { path, z }; // 뼈대가 3픽셀보다 작으면 그리지 않음

  // 해당 뼈대 방향에 90도로 수직인 단위 벡터(직교 벡터)를 구함 (살을 양옆으로 퍼트리기 위함)
  const nx = -dy / len,
    ny = dx / len;
  const n = profile.length;
  // 피부의 왼쪽/오른쪽 외곽선 좌표들을 담을 배열
  const left: Pt[] = [],
    right: Pt[] = [];

  // 근육 두께 계산
  for (let i = 0; i < n; i++) {
    const t = i / (n - 1); // 시작(0)에서 끝(1)까지의 진행도
    const px = a.x + dx * t,
      py = a.y + dy * t; // 뼈대의 중앙 척추 위치
    const w = profile[i] * baseWidth; // 해당 위치에서의 반지름 굵기
    left.push({ x: px + nx * w, y: py + ny * w }); // 좌측살 팽창
    right.push({ x: px - nx * w, y: py - ny * w }); // 우측살 팽창
  }

  // 1. 왼쪽 피부 윤곽선을 따라 위에서 아래로 부드러운 곡선(quadTo)을 그림
  path.moveTo(left[0].x, left[0].y);
  for (let i = 0; i < left.length - 1; i++) {
    const cp = mid(left[i], left[i + 1]);
    path.quadTo(left[i].x, left[i].y, cp.x, cp.y);
  }
  const lastL = left[left.length - 1];
  path.lineTo(lastL.x, lastL.y);

  // 2. 밑바닥 캡 (예: 팔꿈치) 부분을 동그랗게 감싸줌 (알약 끝부분 둥글리기)
  const lastR = right[right.length - 1];
  const wBot = profile[profile.length - 1] * baseWidth;
  const bdx = dx / len,
    bdy = dy / len,
    botRoundness = 0.8;
  path.cubicTo(
    lastL.x + bdx * wBot * botRoundness,
    lastL.y + bdy * wBot * botRoundness,
    lastR.x + bdx * wBot * botRoundness,
    lastR.y + bdy * wBot * botRoundness,
    lastR.x,
    lastR.y,
  );

  // 3. 오른쪽 피부 윤곽선을 타고 다시 아래에서 위로 거슬러 올라감
  for (let i = right.length - 1; i > 0; i--) {
    const cp = mid(right[i], right[i - 1]);
    path.quadTo(right[i].x, right[i].y, cp.x, cp.y);
  }
  path.lineTo(right[0].x, right[0].y);

  // 4. 위쪽 캡 (예: 어깨 연결부) 부분을 동그랗게 마무리하여 단일 폐곡선 도형을 완성함
  const wTop = profile[0] * baseWidth;
  const tdx = -dx / len,
    tdy = -dy / len,
    topRoundness = 0.8;
  path.cubicTo(
    right[0].x + tdx * wTop * topRoundness,
    right[0].y + tdy * wTop * topRoundness,
    left[0].x + tdx * wTop * topRoundness,
    left[0].y + tdy * wTop * topRoundness,
    left[0].x,
    left[0].y,
  );
  path.close(); // 채우기가 가능하도록 닫기
  return { path, z };
}

// 몸통 Path 생성 함수 (머리, 가슴, 허리를 하나의 거대한 곡선형 다각형으로 이음)
function makeCoreBodyPath(pts: Pt[], sw: number): { path: SkPath; z: number } {
  const path = Skia.Path.Make();
  const ls = pts[LS],
    rs = pts[RS],
    lh = pts[LH],
    rh = pts[RH],
    nose = pts[NOSE];

  // 몸통 전체를 아우르는 5개 주요 관절의 평균 Z 깊이 계산 (코어 덩어리의 원근감 기준점)
  const z = ((ls.z || 0) + (rs.z || 0) + (lh.z || 0) + (rh.z || 0) + (nose.z || 0)) / 5;

  // 목아랫점(어깨중심)과 사타구니위점(골반중심) 기준 좌표 획득
  const neckBase = mid(ls, rs),
    hipCenter = mid(lh, rh);

  // ── 머리 치수 및 회전각 계산 ──
  const headCenter = lerp(neckBase, nose, 0.55); // 목과 코 사이 얼굴 중심
  const headRx = sw * 0.2; // 얼굴 가로 너비 (갸름한 계란형)
  const headRy = sw * 0.26; // 얼굴 세로 길이
  // 고개가 어느 방향으로 틀어져 있는지 계산하여 가로/세로 방향축을 구함
  const headAngle = Math.atan2(nose.y - neckBase.y, nose.x - neckBase.x);
  const hdx = Math.cos(headAngle),
    hdy = Math.sin(headAngle);
  const hnx = -hdy,
    hny = hdx;

  // 얼굴의 동서남북 끝 좌표(정수리, 오른쪽, 왼쪽, 턱끝)
  const headTop = { x: headCenter.x + hdx * headRy, y: headCenter.y + hdy * headRy };
  const headRight = { x: headCenter.x + hnx * headRx, y: headCenter.y + hny * headRx };
  const headLeft = { x: headCenter.x - hnx * headRx, y: headCenter.y - hny * headRx };
  const headBot = { x: headCenter.x - hdx * headRy * 0.7, y: headCenter.y - hdy * headRy * 0.7 };

  const neckW = sw * 0.15; // 목 두께

  // 몸통 축척에 따른 수직 벡터(넓이를 넓힐 방향) 구하기
  const torsoDir = { x: hipCenter.x - neckBase.x, y: hipCenter.y - neckBase.y };
  const torsoLen = Math.sqrt(torsoDir.x ** 2 + torsoDir.y ** 2);
  const tdx = torsoLen > 0 ? torsoDir.x / torsoLen : 0;
  const tdy = torsoLen > 0 ? torsoDir.y / torsoLen : 1;
  const tnx = -tdy,
    tny = tdx;

  // 좌우 어깨 뼈 위치보다 살짝 더 밖으로 살집(어깨뽕)을 늘림
  const shoulderExpand = sw * 0.12;
  const shoulderLeft = { x: ls.x - tnx * shoulderExpand, y: ls.y - tny * shoulderExpand };
  const shoulderRight = { x: rs.x + tnx * shoulderExpand, y: rs.y + tny * shoulderExpand };

  // 목덜미가 몸통과 만나는 접합점
  const neckRight = { x: neckBase.x + tnx * neckW, y: neckBase.y + tny * neckW };
  const neckLeft = { x: neckBase.x - tnx * neckW, y: neckBase.y - tny * neckW };

  // 가슴 위치(어깨에서 25% 아래) 및 가장 크고 든든한 등빨 너비 부여
  const chestT = 0.25;
  const chestW = sw * 0.48;
  const chestCenter = lerp(neckBase, hipCenter, chestT);
  const chestRight = { x: chestCenter.x + tnx * chestW, y: chestCenter.y + tny * chestW };
  const chestLeft = { x: chestCenter.x - tnx * chestW, y: chestCenter.y - tny * chestW };

  // 허리 위치(가장 잘록하게 들어가는 55% 아랫지점) 얇은 너비 부여(모래시계형 S라인 생성)
  const waistT = 0.55;
  const waistW = sw * 0.32;
  const waistCenter = lerp(neckBase, hipCenter, waistT);
  const waistRight = { x: waistCenter.x + tnx * waistW, y: waistCenter.y + tny * waistW };
  const waistLeft = { x: waistCenter.x - tnx * waistW, y: waistCenter.y - tny * waistW };

  // 골반 두께 늘리기 (엉덩이 라인 형성)
  const hipExpand = sw * 0.08;
  const hipRight = { x: rh.x + tnx * hipExpand, y: rh.y + tny * hipExpand };
  const hipLeft = { x: lh.x - tnx * hipExpand, y: lh.y - tny * hipExpand };

  // 양 허벅지 사이 사타구니 깊이
  const crotch = lerp(hipCenter, mid(pts[LK], pts[RK]), 0.18);

  // 허벅지와 허리가 이어지는 골반 바깥라인 점
  const thighLOuter = { x: lh.x - tnx * sw * 0.15, y: lh.y - tny * sw * 0.15 };
  const thighROuter = { x: rh.x + tnx * sw * 0.15, y: rh.y + tny * sw * 0.15 };

  // 각진 로봇같은 어깨 모서리를 부드러운 승모근/광배근 곡선으로 깎아냄
  const rightShoulderIn = lerp(neckRight, shoulderRight, 0.7);
  const rightShoulderOut = lerp(shoulderRight, chestRight, 0.2);
  const leftShoulderOut = lerp(shoulderLeft, chestLeft, 0.2);
  const leftShoulderIn = lerp(neckLeft, shoulderLeft, 0.7);

  // --- 경로 이어그리기 순서 (한 바퀴 둥그렇게 연결) ---
  path.moveTo(headTop.x, headTop.y);

  // 1. 우측 머리 (광대뼈와 갸름한 턱선)
  path.quadTo(
    headCenter.x + hdx * headRy * 0.6 + hnx * headRx * 1.1,
    headCenter.y + hdy * headRy * 0.6 + hny * headRx * 1.1,
    headRight.x,
    headRight.y,
  );
  path.quadTo(
    headCenter.x - hdx * headRy * 0.4 + hnx * headRx * 0.9,
    headCenter.y - hdy * headRy * 0.4 + hny * headRx * 0.9,
    headBot.x + hnx * neckW,
    headBot.y + hny * neckW,
  );

  // 2. 우측 어깨선 둥글리기
  path.quadTo(neckRight.x, neckRight.y, rightShoulderIn.x, rightShoulderIn.y);
  path.quadTo(shoulderRight.x, shoulderRight.y, rightShoulderOut.x, rightShoulderOut.y);

  // 3. 우측 몸통 (가슴 라인 치고 내려가서 얇은 허리로 cubicTo S선 파고들기)
  path.cubicTo(chestRight.x, chestRight.y, chestRight.x, chestRight.y, waistRight.x, waistRight.y);
  // 4. 허리에서 다시 골반으로 라인 넓혀 파고들기
  path.cubicTo(
    waistRight.x + tnx * sw * 0.02,
    waistRight.y + tny * sw * 0.02,
    hipRight.x,
    hipRight.y,
    thighROuter.x,
    thighROuter.y,
  );

  // 5. 밑면 절개 (오른쪽 허벅지 -> V자 사타구니 -> 왼쪽 허벅지)
  path.quadTo(rh.x, rh.y + tdy * sw * 0.15, crotch.x, crotch.y);
  path.quadTo(lh.x, lh.y + tdy * sw * 0.15, thighLOuter.x, thighLOuter.y);

  // 6. 좌측 몸통 (골반 둥글리고 얇은 허리로 올라감)
  path.cubicTo(
    hipLeft.x,
    hipLeft.y,
    waistLeft.x - tnx * sw * 0.02,
    waistLeft.y - tny * sw * 0.02,
    waistLeft.x,
    waistLeft.y,
  );
  // 7. 허리에서 역삼각형 가슴으로 올라가기
  path.cubicTo(
    waistLeft.x,
    waistLeft.y,
    chestLeft.x,
    chestLeft.y,
    leftShoulderOut.x,
    leftShoulderOut.y,
  );

  // 8. 좌측 어깨 및 좌측 얼굴로 마무리
  path.quadTo(shoulderLeft.x, shoulderLeft.y, leftShoulderIn.x, leftShoulderIn.y);
  path.quadTo(neckLeft.x, neckLeft.y, headBot.x - hnx * neckW, headBot.y - hny * neckW);
  path.quadTo(
    headCenter.x - hdx * headRy * 0.4 - hnx * headRx * 0.9,
    headCenter.y - hdy * headRy * 0.4 - hny * headRx * 0.9,
    headLeft.x,
    headLeft.y,
  );
  path.quadTo(
    headCenter.x + hdx * headRy * 0.6 - hnx * headRx * 1.1,
    headCenter.y + hdy * headRy * 0.6 - hny * headRx * 1.1,
    headTop.x,
    headTop.y,
  );

  path.close();
  return { path, z };
}

// --- 공통 렌더링 요소를 하나로 모을 Z-깊이 정렬용 타입 ---
// 각 인체 부품(몸통, 팔다리, 손발, 관절 붕대)이 자기만의 Z-index를 가지도록 포장
type ZElement =
  | { type: 'path'; path: SkPath; z: number; key: string; color?: string }
  | {
      type: 'oval';
      cx: number;
      cy: number;
      rx: number;
      ry: number;
      angle: number;
      z: number;
      key: string;
      color?: string;
    }
  | { type: 'circle'; cx: number; cy: number; r: number; z: number; key: string; color?: string };

export default function NeonSkeletonSkia({ landmarks, width, height }: Props) {
  // --- Aspect Ratio(화면비) 및 크기 보정 변수 설정 ---

  // 전체 크기 줌(확대) 계수
  const SCALE = 2;

  // 좌우 너비(X축) 확대 계수: 스마트폰 세로 화면의 왜곡을 방어하여 뼈대가 젓가락처럼 얇아지지 않고 가로로 건장하게 펴지게 해줌 (기본 웹은 1.0, 모바일은 1.3 이상 추천)
  const RATIO_X = 3;

  // 상하 위치(Y축) 조절 계수: 화면 상단(0.0)부터 하단(1.0) 사이에서 체형이 서 있을 높이
  // 숫자가 작아질수록 위로 올라가고, 커질수록 아래로 내려갑니다. (기본: 0.6 -> 살짝 올리기 위해 0.55 적용)
  const POSITION_Y = 0.5;

  const elements = useMemo(() => {
    // MediaPipe 좌표가 전부 도착하지 않았거나 카메라가딩 중일 때는 빈 화면 반환
    if (!landmarks || landmarks.length < 33) return null;

    // --- 아바타 고정 포지션 이동 로직 ---

    /// 1. 원본 모델의 기준점 Root (왼골반과 우골반을 이은 하복부 한가운데 중앙) 좌표 계산
    const rootRawX = (landmarks[23].x + landmarks[24].x) / 2;
    const rootRawY = (landmarks[23].y + landmarks[24].y) / 2;

    // 2. 이 원본 기준점이 모바일 화면의 가로세로 폭에 투영되었을 때의 실제 픽셀 위치
    // (여기서 X축은 좌우 비율 너비인 RATIO_X 마법까지 먹인 위치임)
    const rootScreenX = rootRawX * width * SCALE * RATIO_X;
    const rootScreenY = rootRawY * height * SCALE;

    // 3. 사용자 화면에서 아바타가 늘 붙박이 점처럼 고정되어 있길 바라는 "목표" 타겟 좌표
    // 테니스 코트 위 적절한 위치: 우측 75% 빈공간 중앙, 세로 높이는 POSITION_Y 변수를 참조
    const targetX = width * 0.75;
    const targetY = height * POSITION_Y;

    // 4. 벡터 오프셋 (현재 골반 점을 찍찍 끌어당겨서 타겟 좌표에 억지로 붙여버리는 물리적 견인력)
    const offsetX = targetX - rootScreenX;
    const offsetY = targetY - rootScreenY;

    // 5. MediaPipe의 0~1 좌표를 모바일 스크린 X/Y 실제 픽셀 좌표로 최종 변환!
    // -> RATIO_X를 섞어서 어깨 근육을 가로로 불리고, 강제 오프셋으로 우측 바닥에 쾅! 고정시킴
    const mapToScreenOffset = (lm: Landmark): Pt => {
      const rawScreenX = lm.x * width * SCALE * RATIO_X;
      const rawScreenY = lm.y * height * SCALE;

      return {
        x: rawScreenX + offsetX,
        y: rawScreenY + offsetY,
        z: lm.z,
      };
    };

    // 33개의 MediaPipe 랜드마크 배열 전체에 mapToScreenOffset 수식을 일괄 적용해 최종 화면 뼈대로 업그레이드!
    const pts = landmarks.map(mapToScreenOffset);

    // --- 전체 뼈대 두께(굵기) 생성 로직 ---
    // 평면 2D 상에서 어깨 좌우 길이 파악
    const sw2D = dist(pts[LS], pts[RS]);
    // 3D 공간의 유클리드 좌표에서 어깨 길이(거리) 파악 -> 몸을 카메라 옆이나 뒤로 돌려서 어깨길이가 0픽셀로 수렴할 때를 대비
    const dx3 = (landmarks[RS].x - landmarks[LS].x) * (width / 4) * RATIO_X;
    const dy3 = (landmarks[RS].y - landmarks[LS].y) * (height / 4);
    const dz3 = (landmarks[RS].z - landmarks[LS].z) * (width / 4) * RATIO_X;
    const sw3D = Math.sqrt(dx3 * dx3 + dy3 * dy3 + dz3 * dz3);

    // 최종 두께 공식: 기본 2D 두께를 따르되, 측면으로 몸을 비틀었을때 납작맨이 되지 않도록 3D 어깨 너비의 최소 80% 안전벨트를 걸어줌
    const sw = Math.max(sw2D, sw3D * 0.8 * SCALE);

    if (sw < 5) return null; // 사람이 찌그러져 있으면 에러 방지 무시

    // --- 인체 부품(조각) 찍어내기 및 Z-Depth 3차원 배열화 ---
    const allElements: ZElement[] = [];

    // 1. 거대한 코어 몸통 (머리~어깨~허리~가슴~사타구니) 덩어리 렌더링
    const core = makeCoreBodyPath(pts, sw);
    allElements.push({ type: 'path', path: core.path, z: core.z, key: 'core' });

    // 2. 양 팔 다리의 관절뼈에 두꺼운 젤리(다각형 프로필)를 씌워서 각각 부품 배열로 담기
    const limbData = [
      { p: makeLimbPath(pts[LH], pts[LK], PROFILE_THIGH, sw), id: 'limb-l-thigh' },
      { p: makeLimbPath(pts[RH], pts[RK], PROFILE_THIGH, sw), id: 'limb-r-thigh' },
      { p: makeLimbPath(pts[LK], pts[LA], PROFILE_CALF, sw), id: 'limb-l-calf' },
      { p: makeLimbPath(pts[RK], pts[RA], PROFILE_CALF, sw), id: 'limb-r-calf' },
      { p: makeLimbPath(pts[LS], pts[LE], PROFILE_UPPER_ARM, sw), id: 'limb-l-upper-arm' },
      {
        p: makeLimbPath(pts[RS], pts[RE], PROFILE_UPPER_ARM, sw),
        id: 'limb-r-upper-arm',
        color: RIGHT_ARM_FILL,
      },
      { p: makeLimbPath(pts[LE], pts[LW], PROFILE_FOREARM, sw), id: 'limb-l-forearm' },
      {
        p: makeLimbPath(pts[RE], pts[RW], PROFILE_FOREARM, sw),
        id: 'limb-r-forearm',
        color: RIGHT_ARM_FILL,
      },
    ];
    limbData.forEach((limb) => {
      allElements.push({
        type: 'path',
        path: limb.p.path,
        z: limb.p.z,
        key: limb.id,
        color: limb.color,
      });
    });

    // 왼쪽 손: 손목->윗팔 방향 각도를 연장해서 그 자리에 타원형(손바닥) 삽입
    const lwDx = pts[LW].x - pts[LE].x,
      lwDy = pts[LW].y - pts[LE].y;
    const lwLen = Math.sqrt(lwDx * lwDx + lwDy * lwDy);
    if (lwLen > 2) {
      const ext = sw * 0.12; // 손 내미는 이격 거리
      allElements.push({
        type: 'oval',
        cx: pts[LW].x + (lwDx / lwLen) * ext,
        cy: pts[LW].y + (lwDy / lwLen) * ext, // 타원 중심점 계산
        rx: sw * 0.1,
        ry: sw * 0.07,
        angle: Math.atan2(lwDy, lwDx), // 각진 회전 각도 계산
        z: pts[LW].z || 0,
        key: 'hand-l',
      });
    }

    // 오른쪽 손
    const rwDx = pts[RW].x - pts[RE].x,
      rwDy = pts[RW].y - pts[RE].y;
    const rwLen = Math.sqrt(rwDx * rwDx + rwDy * rwDy);
    if (rwLen > 2) {
      const ext = sw * 0.12;
      allElements.push({
        type: 'oval',
        cx: pts[RW].x + (rwDx / rwLen) * ext,
        cy: pts[RW].y + (rwDy / rwLen) * ext,
        rx: sw * 0.1,
        ry: sw * 0.07,
        angle: Math.atan2(rwDy, rwDx),
        z: pts[RW].z || 0,
        key: 'hand-r',
        color: RIGHT_ARM_FILL,
      });
    }

    // 왼쪽 발: 신발 역할을 할 크고 단단한 타원 부착
    const laDx = pts[LA].x - pts[LK].x,
      laDy = pts[LA].y - pts[LK].y;
    const laLen = Math.sqrt(laDx * laDx + laDy * laDy);
    if (laLen > 2) {
      const ext = sw * 0.15;
      allElements.push({
        type: 'oval',
        cx: pts[LA].x + (laDx / laLen) * ext * 0.5,
        cy: pts[LA].y + (laDy / laLen) * ext,
        rx: sw * 0.12,
        ry: sw * 0.06,
        angle: Math.atan2(laDy, laDx) + 0.3,
        z: pts[LA].z || 0,
        key: 'foot-l',
      });
    }

    // 오른쪽 발
    const raDx = pts[RA].x - pts[RK].x,
      raDy = pts[RA].y - pts[RK].y;
    const raLen = Math.sqrt(raDx * raDx + raDy * raDy);
    if (raLen > 2) {
      const ext = sw * 0.15;
      allElements.push({
        type: 'oval',
        cx: pts[RA].x + (raDx / raLen) * ext * 0.5,
        cy: pts[RA].y + (raDy / raLen) * ext,
        rx: sw * 0.12,
        ry: sw * 0.06,
        angle: Math.atan2(raDy, raDx) + 0.3,
        z: pts[RA].z || 0,
        key: 'foot-r',
      });
    }

    // 인체 팔다리 `makeLimbPath` 다각형 관절 부분이 만나는 곳이 둥글지 못해 틈새가 벌어지는 걸 가림
    const jointDots = [
      { p: pts[LE], r: sw * 0.09, id: 'joint-le' }, // 팔꿈치 은폐막
      { p: pts[RE], r: sw * 0.09, id: 'joint-re', color: RIGHT_ARM_FILL },
      { p: pts[LH], r: sw * 0.17, id: 'joint-lh' }, // 큰 고관절(골반 연결) 은폐막
      { p: pts[RH], r: sw * 0.17, id: 'joint-rh' },
      { p: pts[LK], r: sw * 0.1, id: 'joint-lk' }, // 무릎관절 은폐막
      { p: pts[RK], r: sw * 0.1, id: 'joint-rk' },
    ];
    jointDots.forEach((jd) => {
      allElements.push({
        type: 'circle',
        cx: jd.p.x,
        cy: jd.p.y,
        r: jd.r,
        z: jd.p.z || 0,
        key: jd.id,
        color: jd.color,
      });
    });

    // --- MediaPipe 3D Z값(깊이) 기준으로 모든 인체 부품 정렬! ---
    // MediaPipe의 Z 좌표는 카메라 쪽으로 다가올수록 음수(-) 값이 커집니다 (작은 숫자일수록 내 눈앞에 가까움).
    // Skia는 배열의 '뒤에 있는(나중에 그려지는)' 요소를 화면 최상단 덮어쓰기로 그립니다.
    // 즉, Z값이 큰(멀리 있는) 것부터 Z값이 작은(가까운) 순서대로 오름차순 정렬해야 원근감이 맞습니다.
    allElements.sort((a, b) => b.z - a.z);

    return allElements;
  }, [landmarks, width, height]);

  // 로딩 데이터가 없으면 비워둠
  if (!elements || elements.length === 0) return null;

  return (
    // pointerEvents='none': 투명 캔버스가 이벤트를 가로채어 그 밑의 동영상 플레이어가
    // 터치 불가(먹통)되는 일을 방지. 앱이 유리에 손을 뚫고 터치하게 해줌!
    <View pointerEvents="none" style={StyleSheet.absoluteFill}>
      <Canvas style={{ flex: 1 }}>
        {/* 모든 스키아(Skia) 하위 컴포넌트들을 한 덩어리로 묶음 그룹! */}
        {/* 모바일 성능 최적화(FPS 유지)를 위해 BlurMask 등 무거운 빛 번짐 연산을 제거하고 딱딱한 면 채우기만을 수행합니다. */}
        <Group>
          {/* Z-Depth(원근감) 순서대로 철저하게 정렬된 다면체 배열을 순회하며 진짜 사람처럼 겹쳐 그립니다. */}
          {elements.map((el) => {
            const elementColor = el.color || BODY_FILL;

            if (el.type === 'path') {
              return <Path key={el.key} path={el.path} color={elementColor} />;
            }
            if (el.type === 'oval') {
              return (
                <Group
                  key={el.key}
                  transform={[{ translateX: el.cx }, { translateY: el.cy }, { rotate: el.angle }]}
                >
                  <Oval
                    x={-el.rx}
                    y={-el.ry}
                    width={el.rx * 2}
                    height={el.ry * 2}
                    color={elementColor}
                  />
                </Group>
              );
            }
            if (el.type === 'circle') {
              return <Circle key={el.key} cx={el.cx} cy={el.cy} r={el.r} color={elementColor} />;
            }
            return null;
          })}
        </Group>
      </Canvas>
    </View>
  );
}
