import axios, { InternalAxiosRequestConfig } from 'axios';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { getUserId } from '@/entities/user/lib/userId';
import { useAuthStore } from '@/shared/store/authStore';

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
 *
 * TODO: OAuth 전환 시 request interceptor의 X-User-Id 블록을
 * Authorization: Bearer {token} 방식으로 교체
 */
const client = axios.create({
  baseURL,
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// ─────────────────────────────────────────
// Request Interceptor
// 현재: X-User-Id 헤더 자동 주입
// OAuth 전환 후: accessToken → Authorization 헤더로 교체
// ─────────────────────────────────────────
client.interceptors.request.use(
  async (config: InternalAxiosRequestConfig) => {
    const accessToken = await AsyncStorage.getItem('accessToken');

    if (accessToken) {
      config.headers.set('Authorization', `Bearer ${accessToken}`);
    }
    // authStore에 userId가 있으면 우선 사용, 없으면 AsyncStorage fallback
    const userId = useAuthStore.getState().userId ?? (await getUserId());

    if (userId && !config.headers.has('X-User-Id')) {
      config.headers.set('X-User-Id', userId);
    }

    console.log(`[API] ${config.method?.toUpperCase()} ${config.url}`, config.params ?? '');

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
  (response) => {
    console.log(
      `[API] ${response.status} ${response.config.method?.toUpperCase()} ${response.config.url}`,
      response.config.params ?? '',
    );
    return response;
  },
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
      // refresh 실패 → 대기 중이던 요청 모두 실패 + 로그아웃 처리
      processQueue(refreshError, null);
      await AsyncStorage.multiRemove(['userId', 'accessToken', 'refreshToken']);
      // authStore 상태도 초기화 → 로그인 화면으로 자동 전환
      useAuthStore.getState().logout();
      return Promise.reject(refreshError);
    } finally {
      isRefreshing = false;
    }
  },
);
// ─────────────────────────────────────────
// Response Interceptor
// 401 감지 → POST /auth/refresh → 재시도
//
// TODO: OAuth 전환 시 아래 주석 해제 + request interceptor 교체
// 현재는 X-User-Id 방식이라 401 처리가 필요 없으므로 비워둠
// ─────────────────────────────────────────

// import AsyncStorage from '@react-native-async-storage/async-storage';
//
// let isRefreshing = false;
// let refreshSubscribers: ((token: string) => void)[] = [];
//
// function subscribeTokenRefresh(cb: (token: string) => void) {
//   refreshSubscribers.push(cb);
// }
//
// function notifySubscribers(token: string) {
//   refreshSubscribers.forEach((cb) => cb(token));
//   refreshSubscribers = [];
// }
//
// client.interceptors.response.use(
//   (response) => response,
//   async (error) => {
//     const originalRequest = error.config;
//
//     if (error.response?.status !== 401 || originalRequest._retry) {
//       return Promise.reject(error);
//     }
//
//     // 여러 요청이 동시에 401 받았을 때 refresh를 한 번만 호출
//     if (isRefreshing) {
//       return new Promise((resolve) => {
//         subscribeTokenRefresh((token) => {
//           originalRequest.headers.set('Authorization', `Bearer ${token}`);
//           resolve(client(originalRequest));
//         });
//       });
//     }
//
//     originalRequest._retry = true;
//     isRefreshing = true;
//
//     try {
//       const refreshToken = await AsyncStorage.getItem('refreshToken');
//       if (!refreshToken) throw new Error('NO_REFRESH_TOKEN');
//
//       const { data } = await axios.post(`${baseURL}/auth/refresh`, {
//         refreshToken,
//       });
//
//       await AsyncStorage.setItem('accessToken', data.accessToken);
//       await AsyncStorage.setItem('refreshToken', data.refreshToken);
//
//       notifySubscribers(data.accessToken);
//       originalRequest.headers.set('Authorization', `Bearer ${data.accessToken}`);
//       return client(originalRequest);
//     } catch {
//       // refreshToken도 만료 → 완전 로그아웃
//       await AsyncStorage.multiRemove(['accessToken', 'refreshToken']);
//       // 로그인 화면 이동은 여기서 router.replace('/login') 호출
//       return Promise.reject(error);
//     } finally {
//       isRefreshing = false;
//     }
//   },
// );

export default client;
