import axios, { InternalAxiosRequestConfig } from 'axios';
import { getUserId } from '@/entities/user/lib/userId';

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
 * X-User-Id 헤더가 자동으로 붙음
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
    const userId = await getUserId();

    if (userId && !config.headers.has('X-User-Id')) {
      // spread 대신 set()으로 헤더 추가 (이미 값이 있다면 덮어쓰지 않음)
      config.headers.set('X-User-Id', userId);
    }

    return config;
  },
  (error) => Promise.reject(error),
);

export default client;
