# 측면(옆모습) 부피감 유실 원인 분석 및 복구 플랜

사용자님의 예리한 지적이 맞습니다. **옆모습일 때 아바타가 종잇장처럼 납작해지는 것을 방지하던 "측면 부피감(최소 두께 보장)" 코드가 훼손되어 있었습니다.**

## 🔍 원인 분석: Z축(깊이) 계산 누락

제가 직전에 `NeonSkeletonSkia.tsx` 파일에 한글 주석을 달고 가로 비율(`RATIO_X`) 코드를 일괄 적용하는 과정에서, 3D 어깨 너비(`sw3D`)를 구하는 수학 공식 중 **가장 중요한 Z축(깊이) 차이값인 `dz3`를 실수로 빠뜨린 채 피타고라스 정리를 덮어씌운 것이 원인**입니다.

### ❌ 현재 잘못된 코드 (Z축 무시)

```tsx
const dx3 = (landmarks[RS].x - landmarks[LS].x) * (width / 4) * RATIO_X;
const dy3 = (landmarks[RS].y - landmarks[LS].y) * (height / 4);
const sw3D = Math.sqrt(dx3 * dx3 + dy3 * dy3); // <- Z축(dz3)이 빠짐!
```

사람이 옆으로 90도 돌아서면 카메라 화면상 왼쪽 어깨와 오른쪽 어깨의 X축, Y축 위치가 똑같이 겹쳐집니다. 즉, `dx3`와 `dy3`가 거의 0이 됩니다. 이 상태에서 Z축 깊이를 더해주지 않으면 3D 어깨 너비(`sw3D`)마저 0으로 산출되어 아바타가 1픽셀짜리 선으로 찌그러집니다.

### ⭕ 원래 있어야 할 정상 코드 (Z축 포함 3D 유클리드 거리)

```tsx
const dx3 = (landmarks[RS].x - landmarks[LS].x) * (width / 4) * RATIO_X;
const dy3 = (landmarks[RS].y - landmarks[LS].y) * (height / 4);
const dz3 = (landmarks[RS].z - landmarks[LS].z) * (width / 4) * RATIO_X; // Z축 깊이 계산 부활
const sw3D = Math.sqrt(dx3 * dx3 + dy3 * dy3 + dz3 * dz3); // X, Y, Z 모두 합산
```

이렇게 `dz3`가 포함되어야, 사람이 옆으로 돌았을 때 X, Y 거리는 0이 되더라도 앞뒤(Z축) 어깨 거리가 최대로 늘어나면서 `sw3D`가 어깨 너비만큼의 '두께'를 온전히 보존해주게 됩니다.

---

> **💡 조치 내용**
> 파악된 내용을 바탕으로 원본의 `dz3` 공식을 `NeonSkeletonSkia.tsx` 코드 295번째 줄 부근에 즉시 복구(삽입)하겠습니다!
