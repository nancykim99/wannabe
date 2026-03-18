import client from '../../../services/api/client';
import { getOrCreateUserId } from '@/entities/user/lib/userId';

export type UserStatus = 'ACTIVE' | 'INACTIVE' | 'SUSPENDED';

export interface RegisterUserRequestDTO {
  user_id: string;
}

export interface RegisteredUserDTO {
  user_id: string;
  status: UserStatus;
  created_at: string;
  updated_at: string;
}

export interface ApiResponseDTO<T> {
  code: number;
  status: string;
  message: string;
  data: T;
}

//클라이언트 UUID를 기준으로 백엔드 users 테이블에 사용자를 등록
export async function registerUser(): Promise<ApiResponseDTO<RegisteredUserDTO>> {
  const userId = await getOrCreateUserId();

  const requestBody: RegisterUserRequestDTO = {
    user_id: userId,
  };

  const response = await client.post<ApiResponseDTO<RegisteredUserDTO>>(
    '/api/v1/users',
    requestBody,
  );

  return response.data;
}
