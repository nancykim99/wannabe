# 상세 페이지 400 Bad Request 에러 분석

현재 상세 페이지 접근 시 발생하는 `[AxiosError: Request failed with status code 400]` 에러의 원인 분석 결과입니다.

## 1. 핵심 원인: API 필수 헤더(`X-User-Id`) 누락

가장 높은 확률의 원인은 **백엔드 API가 필수로 요구하는 `X-User-Id` 헤더값이 API 요청 시 포함되지 않았기 때문**입니다.
일반적으로 백엔드(Spring Boot 등)에서 `@RequestHeader(required = true)`로 지정된 헤더가 누락된 채 API가 호출되면 400 Bad Request 에러를 반환합니다.

### 1-1. API 함수 설계 (`src/entities/analysis/api/analysis.ts`)

```typescript
export async function fetchSubAnalysisDetail(
  _totalAnalysisId: string,
  subAnalysisId: string,
  options?: FetchSubAnalysisDetailOptions
) {
  const response = await client.get<SubAnalysisDetailResponseDto>(
    `/api/v1/analyses/sub-analyses/${subAnalysisId}`,
    // 👇 options.userId가 있어야만 헤더에 X-User-Id를 추가해서 보냄
    options?.userId
      ? { headers: { 'X-User-Id': options.userId } }
      : undefined,
  );
//...
```

위와 같이, 프론트엔드의 API 호출 기본 함수는 세 번째 파라미터인 `options.userId`를 넘겨받아야만 요청 헤더에 `X-User-Id`를 세팅하도록 구성되어 있습니다.

### 1-2. 실제 사용되는 곳 (`src/features/analysis-detail/hooks/useAnalysisDetail.ts`)

```typescript
const loadAnalysisPageData = async () => {
  // ...
  // 👇 세 번째 파라미터(옵션) 없이 ID 2개만 달랑 넘김
  const subAnalysisResult = await fetchSubAnalysisDetail(totalAnalysisId, subAnalysisId);
  // ...
};
```

하지만 `useAnalysisDetail.ts` 내부를 보면 `fetchSubAnalysisDetail` 함수를 호출할 때 `totalAnalysisId`와 `subAnalysisId` 단 2개의 파라미터만 넘기고 있습니다. **즉, User ID를 넘기지 않아 API 요청 시 헤더가 통째로 빠져버렸고 이로 인해 백엔드가 400 에러를 뱉고 있는 상황**입니다.

## 2. 두 번째 가능성 (ID 값 자체의 문제)

만약 백엔드에서 해당 조회 API에 `X-User-Id` 헤더를 요구하지 않는 것이 확실하다면, 다음 이유일 수 있습니다.

- 라우터 파라미터로 넘긴 하드코딩된 Sub ID 값(`285b714f-5924-4224-9d88-071b030adcf5`)의 텍스트 포맷이 잘못되었거나 백엔드의 파라미터 검증 단계(Validation)를 통과하지 못한 경우.
- (그러나 단순히 없는 ID여서 조회되지 않는 경우라면 통상적으로 404 Not Found를 응답하므로, 헤더 누락일 가능성이 압도적으로 높습니다.)

---

## 3. 해결 방향 (방안)

코드 수정 없이 원인만 기재해 달라고 하셨으므로 방법론만 요약합니다.
이 문제를 고치려면 **`useAnalysisDetail.ts` 훅 내부에서 전역 스토어(`useAuthStore` 등)를 통해 현재 로그인한 유저의 식별자(userId)를 꺼내온 뒤, `fetchSubAnalysisDetail`의 세 번째 인자로 넣어주도록 코드를 수정**해야 합니다.

_예시:_

```typescript
// 1. 훅 상단에서 userId 획득
const userId = useAuthStore((state) => state.userId);

// 2. API 호출 시 userId를 객체에 담아 파라미터로 넘겨주기
const subAnalysisResult = await fetchSubAnalysisDetail(totalAnalysisId, subAnalysisId, { userId });
```
