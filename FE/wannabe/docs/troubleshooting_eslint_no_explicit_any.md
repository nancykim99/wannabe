# TroubleShooting: ESLint `@typescript-eslint/no-explicit-any` 에러 및 `no-unused-vars` 에러 해결 방법

## 문제 상황

이전 가이드를 참고하여 `interface`와 `type`을 추가해주셨으나, 파일 내에 **기존 코드와 혼용**되면서 두 가지 에러가 동시에 발생했습니다.

1. `'MotionImportType' is defined but never used`: 기껏 정의해둔 타입을 실제 변환에 사용하지 않아서 발생한 에러입니다.
2. `Unexpected any. Specify a different type`: 기존의 `as any` 코드가 지워지지 않고 그대로 남아있어서 발생한 에러입니다.

현재 `AvatarOverlay.tsx`의 작성된 코드를 살펴보면 다음과 같이 되어 있습니다.

```typescript
// 가져온 JSON은 배열일 수도 있고, 위 객체 포맷일 수도 있음
type MotionImportType = MotionFrame[] | MotionDataFormat;

// 문제 발생 원인!
// 이전 코드인 'as any'가 그대로 남아있습니다.
const rawMotionData = MOTION_DATA as any;
const motionArray = Array.isArray(rawMotionData)
  ? rawMotionData
  : rawMotionData?.pose_2d?.frames || rawMotionData?.data || rawMotionData?.default || [];
```

## 해결 방법

정의하신 타입이 올바르게 작동하려면 기존 `as any`가 포함된 4줄의 코드를 **완전히 삭제하고** 새로운 코드로 **교체(Replace)**해야 합니다.

`AvatarOverlay.tsx` 파일에서 아래의 삭제할 코드 부분을 찾아 새로운 코드로 완전히 바꿔주세요.

### ❌ 삭제해야 할 기존 코드

```typescript
// 모션 배열을 한 번만 파싱 (컴포넌트 외부에서 캐싱)
const rawMotionData = MOTION_DATA as any;
const motionArray = Array.isArray(rawMotionData)
  ? rawMotionData
  : rawMotionData?.pose_2d?.frames || rawMotionData?.data || rawMotionData?.default || [];
```

### ✅ 추가해야 할 올바른 코드

위 삭제한 자리에 아래 코드를 그대로 복사해서 붙여넣어 주세요. 정의하신 `MotionImportType`을 비로소 사용하게 되며 `any` 에러도 사라집니다.

```typescript
// 모션 배열을 한 번만 파싱 (컴포넌트 외부에서 캐싱)
const rawMotionData = MOTION_DATA as unknown as MotionImportType;

const motionArray: MotionFrame[] = Array.isArray(rawMotionData)
  ? rawMotionData
  : (rawMotionData as MotionDataFormat)?.pose_2d?.frames ||
    (rawMotionData as MotionDataFormat)?.data ||
    (rawMotionData as MotionDataFormat)?.default ||
    [];
```

이와 같이 기존 `as any` 코드를 지우고 타입이 캐스팅된 코드로 교체해주시면 사용하지 않았다는 에러(no-unused-vars)와 any 에러(no-explicit-any)가 동시에 해결됩니다!
(요청하신 대로 소스 코드는 직접 수정하지 않았습니다. 복사-붙여넣기만 해주시면 됩니다.)
