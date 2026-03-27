# 다이렉트 라우팅 가이드 (베스트/워스트 선택 생략)

이 문서는 기존 코드의 복잡한 수정 없이, 분석 목록에서 베스트/워스트 선택 화면을 건너뛰고 **기존 상세 페이지(Detail Page)로 바로 라우팅**하는 방법을 설명합니다.

---

## 1. 개요

기존 상세 페이지 화면을 그대로 유지하면서 라우팅하려면, 상세 페이지에서 요구하는 두 가지 고유 ID 값을 라우터 파라미터로 명시적으로 넘겨주어야 합니다.

## 2. 참조 식별자 (ID)

목록 데이터에서 아래 두 값을 추출(또는 할당)하여 사용합니다.

- **User ID (또는 Analysis ID):** `5ffd16d5-eb0e-4f1a-9511-c68ab89de72b`
  - 라우트의 첫 번째 파라미터 `[analysisId]` 부분에 해당
- **Sub ID (예: 베스트 영상 1건의 ID):** `285b714f-5924-4224-9d88-071b030adcf5`
  - 라우트의 두 번째 파라미터 `[itemId]` 부분에 해당

## 3. 라우팅 시 파라미터 전달 방법

분석 목록 페이지(`src/app/analyses/index.tsx` 등)의 클릭 이벤트 핸들러 또는 렌더링 영역에 다음 예시 중 하나를 적용하여 라우팅합니다.

### 방법 1: `useRouter` 훅의 `push` 객체 형태 사용 (추천)

가장 안정적이고 권장되는 방식입니다.

```tsx
import { useRouter } from 'expo-router';

// 컴포넌트 내부
const router = useRouter();

// 목록 데이터를 렌더링 할 때 사용하는 클릭 이벤트 핸들러
const handleItemClick = () => {
  // 실제 코드 적용 시에는 API 응답에서 받은 변수를 대입합니다.
  const analysisId = '5ffd16d5-eb0e-4f1a-9511-c68ab89de72b';
  const subId = '285b714f-5924-4224-9d88-071b030adcf5';

  router.push({
    pathname: '/analyses/[analysisId]/[itemId]',
    params: {
      analysisId: analysisId,
      itemId: subId,
    },
  });
};
```

### 방법 2: 템플릿 리터럴(Template Literal) 형태 사용

문자열 보간을 통해 URL 경로를 직접 입력하는 방식입니다.

```tsx
import { useRouter } from 'expo-router';

// 컴포넌트 내부
const router = useRouter();

const handleItemClick = () => {
  const analysisId = '5ffd16d5-eb0e-4f1a-9511-c68ab89de72b';
  const subId = '285b714f-5924-4224-9d88-071b030adcf5';

  router.push(`/analyses/${analysisId}/${subId}`);
};
```

### 방법 3: `<Link>` 컴포넌트 활용

버튼 래핑 등 마크업 구조에서 바로 라우팅 링크를 지정하는 방식입니다.

```tsx
import { Link } from 'expo-router';
import { TouchableOpacity, Text } from 'react-native';

// 컴포넌트 렌더링 부
<Link
  href={{
    pathname: '/analyses/[analysisId]/[itemId]',
    params: {
      analysisId: '5ffd16d5-eb0e-4f1a-9511-c68ab89de72b',
      itemId: '285b714f-5924-4224-9d88-071b030adcf5',
    },
  }}
  asChild
>
  <TouchableOpacity>
    <Text>상세 페이지 직접 이동</Text>
  </TouchableOpacity>
</Link>;
```

---

## 4. 요약

- 위 라우팅 처리를 추가하면 **상세 페이지(`[itemId].tsx`) 내부 코드는 단 한 줄도 고칠 필요가 없습니다.**
- 상세 화면은 넘겨받은 `userId(analysisId)`와 `subId`를 기준으로 기존처럼 동일하게 데이터를 API에서 호출하여 화면을 정상 렌더링합니다.
