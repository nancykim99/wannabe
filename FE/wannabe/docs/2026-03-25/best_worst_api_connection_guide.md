# Best/Worst API 연결 가이드 및 기존 API 구조 분석

## 1. 기존 API 연결 방식 분석 (`src`, `scripts` 기반)

프로젝트 코드(`src` 폴더)를 분석한 결과, 현재 프론트엔드 API는 **Feature-Sliced Design(FSD) 아키텍처**와 **Axios**를 기반으로 다음과 같은 패턴으로 연결되어 있습니다. (`scripts` 폴더에는 API 연결과 무관한 프로젝트 초기화용 스크립트만 존재합니다.)

### 1) Axios 전역 클라이언트 (`src/shared/lib/client.ts`)

- 전역 설정과 인터셉터(Interceptor)가 적용된 `axios` 인스턴스(`client`)를 단일 생성하여 앱 전체에서 공통으로 사용합니다.
- 토큰 갱신 로직, 기본 백엔드 주소(`process.env.EXPO_PUBLIC_API_BASE_URL`), 공통 `Content-Type` 헤더가 이곳에 세팅되어 있습니다.

### 2) 순수 API 호출 함수 정의 (`src/entities/{domain}/api/`)

- 백엔드의 엔드포인트와 직접 통신하는 비동기 함수들은 `entities` 계층에 도메인별로 분리되어 있습니다.
- 예: `src/entities/wannabe/api/wannabe.ts`의 `fetchWannabeList`, `src/entities/analysis/api/analysis.ts` 등.
- 이 함수 안에서 응답 데이터(`response.data.data`)를 먼저 추출하고, 필요한 경우 프론트엔드 환경에 맞게 데이터를 정규화(Normalize)해서 반환하는 역할을 수행합니다.

### 3) 커스텀 훅(Hook)을 통한 호출 및 제어 (`src/features/.../hooks/`)

- UI 컴포넌트(화면)에서 직접 API 함수를 부르지 않고, `features` 계층의 훅(Hook)에서 API 함수를 간접적으로 호출합니다.
- 로딩, 에러 등 컴포넌트에서 필요한 상태를 관리합니다.
- 종종 Zustand 스토어(`useAuthStore` 등)에서 유저 정보를 꺼내와 API의 헤더나 페이로드 인자로 넘겨주는 역할을 합니다.

---

## 2. Best/Worst (분석 생성) API 연결 방법 가이드

가장 핵심이 되는 "Wannabe(Best/Worst) 선택 후 최종 분석을 요청하는 API"는 아래의 세 단계를 거쳐 연결해 주시면 됩니다.

### 단계 1: API 호출 함수 작성 (Entities 계층)

`src/entities/analysis/api/analysis.ts` (또는 성격에 맞는 신규 파일)에 분석 요청을 백엔드로 쏴주는 **POST** API 함수를 작성합니다.

```typescript
import client from '@/shared/lib/client';
import type { AnalysisRequestPayload } from '@/entities/analysis/types/analysisRequest';

export async function submitAnalysisRequest(payload: AnalysisRequestPayload, userId: string) {
  // 백엔드 명세에 맞추어 POST 요청 (주소는 실제 명세에 맞춰 변경)
  const response = await client.post('/api/v1/analyses', payload, {
    headers: {
      'X-User-Id': userId, // 로그인 유저 판별을 위해 헤더 추가
    },
  });
  return response.data.data;
}
```

### 단계 2: Submit Hook에 API 연동 (Features 계층)

현재 `src/features/create-analysis/hooks/useSubmitAnalysis.ts` 파일 내부에 있는 `TODO: 이곳에 API 연결` 주석 부분을 방금 만든 함수로 대체합니다.

```typescript
import { useState } from 'react';
import { Alert } from 'react-native';
import { useAnalysisRequestStore } from '@/features/create-analysis/model/useAnalysisRequestStore';
import { useAuthStore } from '@/shared/store/authStore';
import { submitAnalysisRequest } from '@/entities/analysis/api/analysis'; // 방금 만든 API 함수

export function useSubmitAnalysis() {
  const { getPayload } = useAnalysisRequestStore();
  const userId = useAuthStore((s) => s.userId);
  const [isSubmitting, setIsSubmitting] = useState(false); // 로딩 상태 추가

  const handleAnalyze = async () => {
    const payload = getPayload();

    if (!payload) {
      Alert.alert('데이터 누락', '업로드 및 플레이어 선택 데이터가 없습니다.');
      return;
    }

    if (!userId) {
      Alert.alert('실패', '로그인이 필요합니다.');
      return;
    }

    setIsSubmitting(true);
    try {
      // 1. 여기서 실제 API를 호출!
      const result = await submitAnalysisRequest(payload, userId);
      console.log('분석 API 응답 결과:', result);

      // 2. 응답이 정상이면 결과 화면(Best/Worst 화면)으로 이동하는 라우팅 추가
      // 예: router.push(`/analysis-result/${result.analysisId}`)
    } catch (error) {
      console.error('분석 요청 실패:', error);
      Alert.alert('오류', '분석을 서버에 요청하는 중 문제가 발생했습니다.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return { handleAnalyze, isSubmitting };
}
```

### 단계 3: UI 로딩 처리

방금 반환된 `isSubmitting` 변수를 UI의 버튼에 연결해서, 분석을 요청하는 1~2초 동안 버튼이 중복 클릭되지 않도록(Disabled) 막아주면 한층 완벽해집니다.

---

## 3. 베스트/워스트 화면 라우팅 방향성 수정 (목록 화면 연동)

제공해주신 서비스 화면(Analyses 목록) 이미지를 바탕으로 볼 때, **분석 요청 직후 바로 결과 화면으로 넘어가는 것이 아니라 메인 목록 화면을 거치는 방식**이 이 앱의 올바른 UX 흐름입니다.

### 올바른 라우팅 및 연동 흐름

1. **분석 요청 성공 직후 (`useSubmitAnalysis.ts`)**:
   - `router.replace('/analyses')`를 호출하여 사용자를 **Analyses 목록 화면**으로 즉시 이동시킵니다.
   - 이때 방금 요청한 영상은 목록에서 `PROCESSING (분석중)` 상태로 보여지게 됩니다.
2. **분석 완료 확인**:
   - AI 서버의 긴 분석 처리가 끝나면, 메인 화면 목록 조회 응답에서 해당 항목의 상태가 `SUCCEEDED (분석 완료)`로 바뀝니다.
   - (제공해주신 이미지의 '테스트 분석 - 분석 완료' 카드의 상태가 이에 해당합니다.)
3. **결과 화면(Best/Worst) 진입**:
   - 사용자가 메인 목록 화면에서 **'분석 완료'된 특정 카드를 클릭(onPress)** 했을 때 비로소 `router.push('/analysis-result/[total_analysis_id]')` 등으로 베스트/워스트 결과 화면으로 이동하게끔 코드를 연결해야 합니다.

**결론:**
분석 요청 버튼을 누른 직후에 베스트/워스트 화면이 바로 나오지 않는 것은 정상적인 로직입니다. 베스트/워스트 화면이 출력되게 하려면 응답 제출 훅을 건드리는 것이 아니라, **'Analyses' 목록 화면(메인 화면)의 카드 UI 컴포넌트(`TouchableOpacity`, `Pressable` 등)에 결과 화면으로 이동하는 라우팅 코드**를 추가하시면 됩니다.
