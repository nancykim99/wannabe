import client from '@/shared/lib/client';
import type { WannabeDto, WannabeListResponseDto } from '@/entities/wannabe/types/wannabe';

export async function fetchWannabeList(userId: string): Promise<WannabeDto[]> {
  // [설명]: 백엔드 API에서 조회 권한 등 확인을 위해 X-User-Id 헤더를 필수로 요구합니다.
  // axios 요청의 config 객체(두 번째 인자)에 headers를 추가하여 파라미터로 받은 userId를 넣습니다.
  const response = await client.get<WannabeListResponseDto>('/api/v1/wannabes', {
    headers: {
      'X-User-Id': userId,
    },
  });

  return response.data.data;
}
