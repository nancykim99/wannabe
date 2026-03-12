import React, { useMemo } from 'react';
import { StyleSheet, View } from 'react-native';
import { Canvas, Path, Circle, Group } from '@shopify/react-native-skia';
import { Skia } from '@shopify/react-native-skia';

// --- 인터페이스 정의 ---
export interface Landmark { x: number; y: number; z: number; }
interface Props { landmarks: Landmark[]; width: number; height: number; }
interface Pt { x: number; y: number; z?: number; }

// --- 관절 인덱스 (MediaPipe Pose 기준) ---
const NOSE = 0;
const LS = 11, RS = 12; // 어깨
const LE = 13, RE = 14; // 팔꿈치
const LW = 15, RW = 16; // 손목
const LH = 23, RH = 24; // 골반
const LK = 25, RK = 26; // 무릎
const LA = 27, RA = 28; // 발목

// --- 색상 및 두께 프로필 ---
const BODY_FILL = 'rgba(0, 180, 255, 0.78)';
const PROFILE_UPPER_ARM = [0.11, 0.14, 0.15, 0.14, 0.11, 0.09];
const PROFILE_FOREARM = [0.1, 0.11, 0.1, 0.08, 0.06];
const PROFILE_THIGH = [0.19, 0.21, 0.2, 0.17, 0.14, 0.11];
const PROFILE_CALF = [0.12, 0.14, 0.13, 0.1, 0.07, 0.05];

// --- 유틸리티 함수 ---
function dist(a: Pt, b: Pt): number { return Math.sqrt((a.x - b.x) ** 2 + (a.y - b.y) ** 2); }
function mid(a: Pt, b: Pt): Pt { return { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 }; }
function lerp(a: Pt, b: Pt, t: number): Pt { return { x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t }; }

// Skia Path 생성 함수 (팔/다리)
function makeLimbPath(a: Pt, b: Pt, profile: number[], baseWidth: number) {
  const path = Skia.Path.Make();
  const dx = b.x - a.x, dy = b.y - a.y;
  const len = Math.sqrt(dx * dx + dy * dy);
  if (len < 3) return path;

  const nx = -dy / len, ny = dx / len;
  const n = profile.length;
  const left: Pt[] = [], right: Pt[] = [];

  for (let i = 0; i < n; i++) {
    const t = i / (n - 1);
    const px = a.x + dx * t, py = a.y + dy * t;
    const w = profile[i] * baseWidth;
    left.push({ x: px + nx * w, y: py + ny * w });
    right.push({ x: px - nx * w, y: py - ny * w });
  }

  path.moveTo(left[0].x, left[0].y);
  for (let i = 0; i < left.length - 1; i++) {
    const cp = mid(left[i], left[i + 1]);
    path.quadTo(left[i].x, left[i].y, cp.x, cp.y);
  }
  const lastL = left[left.length - 1];
  path.lineTo(lastL.x, lastL.y);

  const lastR = right[right.length - 1];
  const wBot = profile[profile.length - 1] * baseWidth;
  const bdx = dx / len, bdy = dy / len, botRoundness = 0.8;
  path.cubicTo(
    lastL.x + bdx * wBot * botRoundness, lastL.y + bdy * wBot * botRoundness,
    lastR.x + bdx * wBot * botRoundness, lastR.y + bdy * wBot * botRoundness,
    lastR.x, lastR.y,
  );

  for (let i = right.length - 1; i > 0; i--) {
    const cp = mid(right[i], right[i - 1]);
    path.quadTo(right[i].x, right[i].y, cp.x, cp.y);
  }
  path.lineTo(right[0].x, right[0].y);

  const wTop = profile[0] * baseWidth;
  const tdx = -dx / len, tdy = -dy / len, topRoundness = 0.8;
  path.cubicTo(
    right[0].x + tdx * wTop * topRoundness, right[0].y + tdy * wTop * topRoundness,
    left[0].x + tdx * wTop * topRoundness, left[0].y + tdy * wTop * topRoundness,
    left[0].x, left[0].y,
  );
  path.close();
  return path;
}

// 몸통 Path 생성 함수
function makeCoreBodyPath(pts: Pt[], sw: number) {
  const path = Skia.Path.Make();
  const ls = pts[LS], rs = pts[RS], lh = pts[LH], rh = pts[RH], nose = pts[NOSE];
  const neckBase = mid(ls, rs), hipCenter = mid(lh, rh);

  const headCenter = lerp(neckBase, nose, 0.55);
  const headRx = sw * 0.2, headRy = sw * 0.26;
  const headAngle = Math.atan2(nose.y - neckBase.y, nose.x - neckBase.x);
  const hdx = Math.cos(headAngle), hdy = Math.sin(headAngle);
  const hnx = -hdy, hny = hdx;

  const headTop = { x: headCenter.x + hdx * headRy, y: headCenter.y + hdy * headRy };
  const headRight = { x: headCenter.x + hnx * headRx, y: headCenter.y + hny * headRx };
  const headLeft = { x: headCenter.x - hnx * headRx, y: headCenter.y - hny * headRx };
  const headBot = { x: headCenter.x - hdx * headRy * 0.7, y: headCenter.y - hdy * headRy * 0.7 };

  const neckW = sw * 0.12;
  const torsoDir = { x: hipCenter.x - neckBase.x, y: hipCenter.y - neckBase.y };
  const torsoLen = Math.sqrt(torsoDir.x ** 2 + torsoDir.y ** 2);
  const tdx = torsoLen > 0 ? torsoDir.x / torsoLen : 0;
  const tdy = torsoLen > 0 ? torsoDir.y / torsoLen : 1;
  const tnx = -tdy, tny = tdx;

  const expand = sw * 0.12;
  const shoulderLeft = { x: ls.x - tnx * expand, y: ls.y - tny * expand };
  const shoulderRight = { x: rs.x + tnx * expand, y: rs.y + tny * expand };
  const neckRight = { x: neckBase.x + tnx * neckW, y: neckBase.y + tny * neckW };
  const neckLeft = { x: neckBase.x - tnx * neckW, y: neckBase.y - tny * neckW };

  path.moveTo(headTop.x, headTop.y);
  path.quadTo(headRight.x, headRight.y, headRight.x, headRight.y); // Simplified for mobile
  path.quadTo(neckRight.x, neckRight.y, shoulderRight.x, shoulderRight.y);
  path.quadTo(rh.x, rh.y, mid(lh, rh).x, mid(lh, rh).y);
  path.quadTo(lh.x, lh.y, shoulderLeft.x, shoulderLeft.y);
  path.quadTo(neckLeft.x, neckLeft.y, headLeft.x, headLeft.y);
  path.lineTo(headTop.x, headTop.y);
  path.close();
  return path;
}

export default function NeonSkeletonSkia({ landmarks, width, height }: Props) {
  // 화면 비율 유지 (찌그러짐 방지)
  const mapToScreen = (lm: Landmark): Pt => ({
    // -4 / +0.5 는 MediaPipe 정규화 좌표를 화면에 꽉 차게 조각냄
    x: (-lm.x / 4 + 0.5) * width,
    y: (-lm.y / 4 + 0.5) * height,
    z: lm.z,
  });

  const elements = useMemo(() => {
    if (!landmarks || landmarks.length < 33) return null;
    const pts = landmarks.map(mapToScreen);

    // 어깨 기준 두께 산출
    const sw2D = dist(pts[LS], pts[RS]);
    const sw3D = Math.sqrt(((landmarks[RS].x - landmarks[LS].x) * (width / 4)) ** 2 + ((landmarks[RS].y - landmarks[LS].y) * (height / 4)) ** 2);
    const sw = Math.max(sw2D, sw3D * 0.8);

    if (sw3D < 5) return null;

    const corePath = makeCoreBodyPath(pts, sw);
    const limbs = [
      makeLimbPath(pts[LH], pts[LK], PROFILE_THIGH, sw),
      makeLimbPath(pts[RH], pts[RK], PROFILE_THIGH, sw),
      makeLimbPath(pts[LK], pts[LA], PROFILE_CALF, sw),
      makeLimbPath(pts[RK], pts[RA], PROFILE_CALF, sw),
      makeLimbPath(pts[LS], pts[LE], PROFILE_UPPER_ARM, sw),
      makeLimbPath(pts[RS], pts[RE], PROFILE_UPPER_ARM, sw),
      makeLimbPath(pts[LE], pts[LW], PROFILE_FOREARM, sw),
      makeLimbPath(pts[RE], pts[RW], PROFILE_FOREARM, sw),
    ];

    return { sw, corePath, limbs };
  }, [landmarks, width, height]);

  if (!elements) return null;

  return (
    <View pointerEvents="none" style={StyleSheet.absoluteFill}>
      <Canvas style={{ flex: 1 }}>
        {/* 모바일 최적화를 위해 BlurMask 제외, 단일 그리기 수행 */}
        <Group>
          <Path path={elements.corePath} color={BODY_FILL} />
          {elements.limbs.map((p, i) => (
            <Path key={`limb-${i}`} path={p} color={BODY_FILL} />
          ))}
        </Group>
      </Canvas>
    </View>
  );
}