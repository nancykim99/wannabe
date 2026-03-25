import client from '@/shared/lib/client';

interface TokenResponse {
  userId: string;
  accessToken: string;
  refreshToken: string;
}

// 구글 idToken을 백엔드에 전달해서 accessToken, refreshToken 받아오기
export const loginWithGoogle = async (idToken: string): Promise<TokenResponse> => {
  const response = await client.post<TokenResponse>(
    '/api/v1/auth/oauth2/google/callback',
    { idToken }, // code 대신 idToken 전달
  );

  return response.data;
};
