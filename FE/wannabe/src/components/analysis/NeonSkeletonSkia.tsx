import React, { useMemo } from 'react';
import { StyleSheet, View } from 'react-native';
import { Canvas, Path, Circle, Group, BlurMask } from '@shopify/react-native-skia';
import { Skia } from '@shopify/react-native-skia';

// --- 인터페이스 정의 ---
interface Landmark {
  x: number;
  y: number;
  z: number;
}

interface Props {
  landmarks: Landmark[];
  width: number;
  height: number;
}

interface Pt {
  x: number;
  y: number;
  z?: number;
}

// --- 관절 인덱스 (MediaPipe Pose 기준) ---
const NOSE = 0;
const LS = 11,
  RS = 12; // 어깨 (Left/Right Shoulder)
const LE = 13,
  RE = 14; // 팔꿈치 (Left/Right Elbow)
const LW = 15,
  RW = 16; // 손목 (Left/Right Wrist)
const LH = 23,
  RH = 24; // 골반 (Left/Right Hip)
const LK = 25,
  RK = 26; // 무릎 (Left/Right Knee)
const LA = 27,
  RA = 28; // 발목 (Left/Right Ankle)

// --- 색상 정의 ---
const BODY_FILL = 'rgba(0, 180, 255, 0.78)';
const BODY_GLOW = 'rgba(0, 200, 255, 0.22)';
const INNER_GLOW = 'rgba(0, 220, 255, 0.15)';

// --- 두께 프로필 (근육 곡선을 위한 비율) ---
const PROFILE_UPPER_ARM = [0.11, 0.14, 0.15, 0.14, 0.11, 0.09];
const PROFILE_FOREARM = [0.1, 0.11, 0.1, 0.08, 0.06];
const PROFILE_THIGH = [0.19, 0.21, 0.2, 0.17, 0.14, 0.11];
const PROFILE_CALF = [0.12, 0.14, 0.13, 0.1, 0.07, 0.05];

// --- 유틸리티 함수 ---
function dist(a: Pt, b: Pt): number {
  return Math.sqrt((a.x - b.x) ** 2 + (a.y - b.y) ** 2);
}
function mid(a: Pt, b: Pt): Pt {
  return { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
}
function lerp(a: Pt, b: Pt, t: number): Pt {
  return { x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t };
}

/**
 * [추가] React Native Skia Path 생성 함수 (팔/다리 렌더링용)
 * 기존 ctx.beginPath() 대신 Skia.Path.Make()를 사용하여 선언형 컴포넌트에 주입할 객체를 만듭니다.
 */
function makeLimbPath(a: Pt, b: Pt, profile: number[], baseWidth: number) {
  const path = Skia.Path.Make();
  const dx = b.x - a.x;
  const dy = b.y - a.y;
  const len = Math.sqrt(dx * dx + dy * dy);
  if (len < 3) return path;

  // 뼈대 수직 방향 벡터 (노멀)
  const nx = -dy / len;
  const ny = dx / len;

  const n = profile.length;
  const left: Pt[] = [];
  const right: Pt[] = [];

  // 좌/우 윤곽선 점 계산
  for (let i = 0; i < n; i++) {
    const t = i / (n - 1);
    const px = a.x + dx * t;
    const py = a.y + dy * t;
    const w = profile[i] * baseWidth;
    left.push({ x: px + nx * w, y: py + ny * w });
    right.push({ x: px - nx * w, y: py - ny * w });
  }

  // 왼쪽 윤곽선 그리기
  path.moveTo(left[0].x, left[0].y);
  for (let i = 0; i < left.length - 1; i++) {
    const cp = mid(left[i], left[i + 1]);
    path.quadTo(left[i].x, left[i].y, cp.x, cp.y); // Skia에서는 quadTo 사용
  }
  const lastL = left[left.length - 1];
  path.lineTo(lastL.x, lastL.y);

  // 끝단 둥글게 (Bottom cap)
  const lastR = right[right.length - 1];
  const wBot = profile[profile.length - 1] * baseWidth;
  const bdx = dx / len,
    bdy = dy / len;
  const botRoundness = 0.8;
  path.cubicTo(
    lastL.x + bdx * wBot * botRoundness,
    lastL.y + bdy * wBot * botRoundness,
    lastR.x + bdx * wBot * botRoundness,
    lastR.y + bdy * wBot * botRoundness,
    lastR.x,
    lastR.y,
  );

  // 오른쪽 윤곽선 그리기 (역순)
  for (let i = right.length - 1; i > 0; i--) {
    const cp = mid(right[i], right[i - 1]);
    path.quadTo(right[i].x, right[i].y, cp.x, cp.y); // Skia에서는 quadTo 사용
  }
  path.lineTo(right[0].x, right[0].y);

  // 상단 둥글게 (Top cap)
  const wTop = profile[0] * baseWidth;
  const tdx = -dx / len,
    tdy = -dy / len;
  const topRoundness = 0.8;
  path.cubicTo(
    right[0].x + tdx * wTop * topRoundness,
    right[0].y + tdy * wTop * topRoundness,
    left[0].x + tdx * wTop * topRoundness,
    left[0].y + tdy * wTop * topRoundness,
    left[0].x,
    left[0].y,
  );
  path.close();

  return path;
}

/**
 * [추가] 몸통(Core Body) 전체를 그리는 Skia Path 생성기
 * 머리부터 골반까지 끊김없이 하나의 패스로 잇습니다.
 */
function makeCoreBodyPath(pts: Pt[], sw: number) {
  const path = Skia.Path.Make();
  const ls = pts[LS],
    rs = pts[RS],
    lh = pts[LH],
    rh = pts[RH];
  const nose = pts[NOSE];
  const neckBase = mid(ls, rs);
  const hipCenter = mid(lh, rh);

  const headCenter = lerp(neckBase, nose, 0.55);
  const headRx = sw * 0.2;
  const headRy = sw * 0.26;
  const headAngle = Math.atan2(nose.y - neckBase.y, nose.x - neckBase.x);

  const hdx = Math.cos(headAngle);
  const hdy = Math.sin(headAngle);
  const hnx = -hdy;
  const hny = hdx;

  const headTop = { x: headCenter.x + hdx * headRy, y: headCenter.y + hdy * headRy };
  const headRight = { x: headCenter.x + hnx * headRx, y: headCenter.y + hny * headRx };
  const headLeft = { x: headCenter.x - hnx * headRx, y: headCenter.y - hny * headRx };
  const headBot = { x: headCenter.x - hdx * headRy * 0.7, y: headCenter.y - hdy * headRy * 0.7 };

  const neckW = sw * 0.12;
  const torsoDir = { x: hipCenter.x - neckBase.x, y: hipCenter.y - neckBase.y };
  const torsoLen = Math.sqrt(torsoDir.x ** 2 + torsoDir.y ** 2);
  const tdx = torsoLen > 0 ? torsoDir.x / torsoLen : 0;
  const tdy = torsoLen > 0 ? torsoDir.y / torsoLen : 1;
  const tnx = -tdy;
  const tny = tdx;

  const shoulderExpand = sw * 0.12;
  const shoulderLeft = { x: ls.x - tnx * shoulderExpand, y: ls.y - tny * shoulderExpand };
  const shoulderRight = { x: rs.x + tnx * shoulderExpand, y: rs.y + tny * shoulderExpand };

  const neckRight = { x: neckBase.x + tnx * neckW, y: neckBase.y + tny * neckW };
  const neckLeft = { x: neckBase.x - tnx * neckW, y: neckBase.y - tny * neckW };

  const chestW = sw * 0.48;
  const chestCenter = lerp(neckBase, hipCenter, 0.25);
  const chestRight = { x: chestCenter.x + tnx * chestW, y: chestCenter.y + tny * chestW };
  const chestLeft = { x: chestCenter.x - tnx * chestW, y: chestCenter.y - tny * chestW };

  const waistW = sw * 0.32;
  const waistCenter = lerp(neckBase, hipCenter, 0.55);
  const waistRight = { x: waistCenter.x + tnx * waistW, y: waistCenter.y + tny * waistW };
  const waistLeft = { x: waistCenter.x - tnx * waistW, y: waistCenter.y - tny * waistW };

  const hipExpand = sw * 0.08;
  const hipRight = { x: rh.x + tnx * hipExpand, y: rh.y + tny * hipExpand };
  const hipLeft = { x: lh.x - tnx * hipExpand, y: lh.y - tny * hipExpand };

  const crotch = lerp(hipCenter, mid(pts[LK], pts[RK]), 0.18);
  const thighLOuter = { x: lh.x - tnx * sw * 0.15, y: lh.y - tny * sw * 0.15 };
  const thighROuter = { x: rh.x + tnx * sw * 0.15, y: rh.y + tny * sw * 0.15 };

  const rightShoulderIn = lerp(neckRight, shoulderRight, 0.7);
  const rightShoulderOut = lerp(shoulderRight, chestRight, 0.2);
  const leftShoulderOut = lerp(shoulderLeft, chestLeft, 0.2);
  const leftShoulderIn = lerp(neckLeft, shoulderLeft, 0.7);

  // 윤곽선 그리기
  path.moveTo(headTop.x, headTop.y);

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

  path.quadTo(neckRight.x, neckRight.y, rightShoulderIn.x, rightShoulderIn.y);
  path.quadTo(shoulderRight.x, shoulderRight.y, rightShoulderOut.x, rightShoulderOut.y);

  path.cubicTo(chestRight.x, chestRight.y, chestRight.x, chestRight.y, waistRight.x, waistRight.y); // Skia는 cubicTo 사용
  path.cubicTo(
    waistRight.x + tnx * sw * 0.02,
    waistRight.y + tny * sw * 0.02,
    hipRight.x,
    hipRight.y,
    thighROuter.x,
    thighROuter.y,
  );

  path.quadTo(rh.x, rh.y + tdy * sw * 0.15, crotch.x, crotch.y);
  path.quadTo(lh.x, lh.y + tdy * sw * 0.15, thighLOuter.x, thighLOuter.y);

  path.cubicTo(
    hipLeft.x,
    hipLeft.y,
    waistLeft.x - tnx * sw * 0.02,
    waistLeft.y - tny * sw * 0.02,
    waistLeft.x,
    waistLeft.y,
  );
  path.cubicTo(
    waistLeft.x,
    waistLeft.y,
    chestLeft.x,
    chestLeft.y,
    leftShoulderOut.x,
    leftShoulderOut.y,
  );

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
  return path;
}

export default function NeonSkeletonSkia({ landmarks, width, height }: Props) {
  // 1. MediaPipe 좌표를 화면 좌표계로 매핑
  const mapToScreen = (lm: Landmark): Pt => ({
    x: (-lm.x / 4 + 0.5) * width,
    y: (-lm.y / 4 + 0.5) * height,
    z: lm.z,
  });

  // 2. 렌더링에 필요한 패스 및 너비 정보 계산을 useMemo로 최적화
  const elements = useMemo(() => {
    if (!landmarks || landmarks.length < 33) return null;

    const pts = landmarks.map(mapToScreen);

    // 2D/3D 어깨 너비 계산
    const sw2D = dist(pts[LS], pts[RS]);
    const dx3 = (landmarks[RS].x - landmarks[LS].x) * (width / 4);
    const dy3 = (landmarks[RS].y - landmarks[LS].y) * (height / 4);
    const dz3 = (landmarks[RS].z - landmarks[LS].z) * (width / 4);
    const sw3D = Math.sqrt(dx3 * dx3 + dy3 * dy3 + dz3 * dz3);

    // 측면 두께감 보장
    const sw = Math.max(sw2D, sw3D * 0.8);
    if (sw3D < 5) return null;

    // 패스들을 한 번에 미리 계산합니다.
    const corePath = makeCoreBodyPath(pts, sw);
    const limbs = [
      makeLimbPath(pts[LH], pts[LK], PROFILE_THIGH, sw), // 왼허벅지
      makeLimbPath(pts[RH], pts[RK], PROFILE_THIGH, sw), // 오른허벅지
      makeLimbPath(pts[LK], pts[LA], PROFILE_CALF, sw), // 왼종아리
      makeLimbPath(pts[RK], pts[RA], PROFILE_CALF, sw), // 오른종아리
      makeLimbPath(pts[LS], pts[LE], PROFILE_UPPER_ARM, sw), // 왼위팔
      makeLimbPath(pts[RS], pts[RE], PROFILE_UPPER_ARM, sw), // 오른위팔
      makeLimbPath(pts[LE], pts[LW], PROFILE_FOREARM, sw), // 왼아래팔
      makeLimbPath(pts[RE], pts[RW], PROFILE_FOREARM, sw), // 오른아래팔
    ];

    // 관절 연결부 원(Circle) 속성 계산
    const joints = [
      { id: LE, r: 0.09 },
      { id: RE, r: 0.09 },
      { id: LH, r: 0.17 },
      { id: RH, r: 0.17 },
      { id: LK, r: 0.1 },
      { id: RK, r: 0.1 },
    ].map((j) => ({ ...j, cx: pts[j.id].x, cy: pts[j.id].y, rPx: sw * j.r }));

    return { sw, corePath, limbs, joints };
  }, [landmarks, width, height]);

  if (!elements) {
    return null;
  }

  const { corePath, limbs, joints } = elements;

  // 3. 선언형 <Canvas>를 통해 여러 겹의 레이어(Layer) 렌더링
  return (
    <View pointerEvents="none" style={StyleSheet.absoluteFill}>
      <Canvas style={{ flex: 1 }}>
        {/* Layer 1: Outer glow (가장 외곽 빛 번짐) */}
        <Group>
          <BlurMask blur={20} style="normal" />
          <Path path={corePath} color={BODY_GLOW} />
          {limbs.map((p, i) => (
            <Path key={`l1-${i}`} path={p} color={BODY_GLOW} />
          ))}
          {joints.map((j, i) => (
            <Circle key={`j1-${i}`} cx={j.cx} cy={j.cy} r={j.rPx} color={BODY_GLOW} />
          ))}
        </Group>

        {/* Layer 2: Inner glow (안쪽 빛 번짐) */}
        <Group>
          <BlurMask blur={8} style="normal" />
          <Path path={corePath} color={INNER_GLOW} />
          {limbs.map((p, i) => (
            <Path key={`l2-${i}`} path={p} color={INNER_GLOW} />
          ))}
          {joints.map((j, i) => (
            <Circle key={`j2-${i}`} cx={j.cx} cy={j.cy} r={j.rPx} color={INNER_GLOW} />
          ))}
        </Group>

        {/* Layer 3: Solid fill (실체화된 네온 몸통) */}
        <Group>
          <Path path={corePath} color={BODY_FILL} />
          {limbs.map((p, i) => (
            <Path key={`l3-${i}`} path={p} color={BODY_FILL} />
          ))}
          {joints.map((j, i) => (
            <Circle key={`j3-${i}`} cx={j.cx} cy={j.cy} r={j.rPx} color={BODY_FILL} />
          ))}
        </Group>
      </Canvas>
    </View>
  );
}
