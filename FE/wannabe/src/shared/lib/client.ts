import axios, { InternalAxiosRequestConfig } from 'axios';
import AsyncStorage from '@react-native-async-storage/async-storage';

// NOTE:
// 실제 백엔드 주소를 .env에 EXPO_PUBLIC_API_BASE_URL로 넣어두고 사용
const baseURL = process.env.EXPO_PUBLIC_API_BASE_URL;

if (!baseURL) {
  throw new Error('EXPO_PUBLIC_API_BASE_URL이 설정되지 않았습니다.');
}

/**
 * 앱 전체에서 공통으로 사용하는 axios 인스턴스
 *
 * NOTE:
 * 이후 모든 API 요청은 axios 대신 이 client를 사용해야
 * Authorization: Bearer 헤더가 자동으로 붙음
 */
const client = axios.create({
  baseURL,
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
});

client.interceptors.request.use(
  async (config: InternalAxiosRequestConfig) => {
    const accessToken = await AsyncStorage.getItem('accessToken');

    if (accessToken) {
      config.headers.set('Authorization', `Bearer ${accessToken}`);
    }

    return config;
  },
  (error) => Promise.reject(error),
);

// ── 토큰 갱신 중복 방지 ──
let isRefreshing = false;
let failedQueue: Array<{
  resolve: (token: string) => void;
  reject: (err: unknown) => void;
}> = [];

const processQueue = (error: unknown, token: string | null) => {
  failedQueue.forEach(({ resolve, reject }) => {
    if (token) resolve(token);
    else reject(error);
  });
  failedQueue = [];
};

// ── 응답 인터셉터: 401 → refreshToken으로 갱신 → 원래 요청 재시도 ──
client.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;

    // 401이 아니거나, 이미 재시도했거나, refresh 요청 자체가 실패한 경우 → 그냥 에러 반환
    if (
      error.response?.status !== 401 ||
      originalRequest._retry ||
      originalRequest.url?.includes('/auth/refresh')
    ) {
      return Promise.reject(error);
    }

    // 이미 다른 요청이 갱신 중이면 → 큐에 넣고 대기
    if (isRefreshing) {
      return new Promise((resolve, reject) => {
        failedQueue.push({
          resolve: (token: string) => {
            originalRequest.headers.Authorization = `Bearer ${token}`;
            resolve(client(originalRequest));
          },
          reject,
        });
      });
    }

    originalRequest._retry = true;
    isRefreshing = true;

    try {
      const refreshToken = await AsyncStorage.getItem('refreshToken');
      if (!refreshToken) throw new Error('No refresh token');

      // BE의 POST /api/v1/auth/refresh 호출
      const { data } = await client.post('/api/v1/auth/refresh', { refreshToken });

      // 새 토큰 저장
      await Promise.all([
        AsyncStorage.setItem('accessToken', data.accessToken),
        AsyncStorage.setItem('refreshToken', data.refreshToken),
      ]);

      // 대기 중이던 요청들에게 새 토큰 전달
      processQueue(null, data.accessToken);

      // 원래 요청 재시도
      originalRequest.headers.Authorization = `Bearer ${data.accessToken}`;
      return client(originalRequest);
    } catch (refreshError) {
      // refresh 실패 → 대기 중이던 요청 모두 실패 + 토큰 삭제 (로그아웃 상태)
      processQueue(refreshError, null);
      await AsyncStorage.multiRemove(['userId', 'accessToken', 'refreshToken']);
      return Promise.reject(refreshError);
    } finally {
      isRefreshing = false;
    }
  },
);

export default client;
