import client from '@/shared/lib/client';

interface TokenResponse {
  accessToken: string;
  refreshToken: string;
}

// 구글에서 받은 code를 백엔드에 전달해서 accessToken, refreshToken 받아오기
export const loginWithGoogle = async (code: string): Promise<TokenResponse> => {
  const response = await client.post<TokenResponse>(
    '/auth/oauth2/google/callback', // 백엔드 엔드포인트
    { code }, // 구글에서 받은 인증 코드
  );

  return response.data;
};
