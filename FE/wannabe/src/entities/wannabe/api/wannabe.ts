import client from '@/shared/lib/client';
import type { WannabeDto, WannabeListResponseDto } from '@/entities/wannabe/types/wannabe';

export async function fetchWannabeList(userId: string): Promise<WannabeDto[]> {
  const response = await client.get<WannabeListResponseDto>('/api/v1/wannabes', {
    headers: { 'X-User-Id': userId },
  });

  return response.data.data;
}
