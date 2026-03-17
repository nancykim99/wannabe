# TroubleShooting: JSON Import Type Error

## 문제 상황

ESLint의 `@typescript-eslint/no-require-imports` 규칙(`A require() style import is forbidden`)을 해결하기 위해, 기존의 `require` 구문을 `import` 구문으로 변경했습니다.

- 기존: `const MOTION_DATA = require('../../../assets/motion/02.json');`
- 변경: `import MOTION_DATA from '../../../assets/motion/02.json';`

이 과정에서 TypeScript에서 객체 타입 추론 문제로 인해 `AvatarOverlay.tsx` 파일에서 다음과 같은 에러가 발생했습니다.

- `Property 'pose_2d' does not exist on type '{}'.`
- `Property 'data' does not exist on type '{}'.`
- `Property 'default' does not exist on type '{}'.`

## 원인

`require`를 사용할 때는 리턴 타입이 `any`로 취급되어 타입 검사를 엄격하게 하지 않으므로 속성 객체에 자유롭게 접근할 수 있었습니다.
하지만 ES6 `import`를 사용하여 `json` 모듈을 불러올 경우, TypeScript가 해당 JSON 파일의 구성을 바탕으로 타입을 추론하거나 기본적으로 `{}` 등 빈 객체로 취급하게 됩니다.
기존 코드에서는 에셋마다 다를 수 있는 JSON 구조에 유연하게 대처하려고 옵셔널 체이닝(`?.`)을 이용해 여러 속성(`pose_2d`, `data`, `default` 등)에 접근하려 했습니다. TypeScript 컴파일러 입장에서는 가져온 JSON 모듈 내에 이런 속성이 명시되어 있지 않았기 때문에 타입 에러를 뿜어낸 것입니다.

## 해결 방법

다양한 JSON 에셋 구조에 대한 폴백(Fallback) 처리를 기존처럼 간편하게 유지하면서도 TypeScript 오류를 해결하기 위해, 가져온 `MOTION_DATA`를 `any` 타입으로 단언(Type Assertion)하는 방식을 적용했습니다.

**수정 전:**

```tsx
import MOTION_DATA from '../../../assets/motion/02.json';

const motionArray = Array.isArray(MOTION_DATA)
  ? MOTION_DATA
  : MOTION_DATA?.pose_2d?.frames || MOTION_DATA?.data || MOTION_DATA?.default || [];
```

**수정 후:**

```tsx
import MOTION_DATA from '../../../assets/motion/02.json';

// 모션 배열을 한 번만 파싱 (컴포넌트 외부에서 캐싱)
const rawMotionData = MOTION_DATA as any; // any로 타입 단언(Type Assertion)
const motionArray = Array.isArray(rawMotionData)
  ? rawMotionData
  : rawMotionData?.pose_2d?.frames || rawMotionData?.data || rawMotionData?.default || [];
```

이렇게 수정하면 `A require() style import is forbidden` ESLint 린트 규칙도 만족하면서 TypeScript의 컴파일 타임 에러도 안정적으로 돌아가게 됩니다.
