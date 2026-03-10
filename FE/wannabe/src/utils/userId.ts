import AsyncStorage from '@react-native-async-storage/async-storage';
import * as Crypto from 'expo-crypto';

// 유저 ID 키 이름
const USER_ID_KEY = 'user_id';

/*
    저장된 UUID가 있으면 반환하고,
    없으면 새 UUID를 생성해서 저장한 뒤 반환

    NOTE:
    로그인 없이 사용자를 식별해야 하므로
    앱 로컬 저장소에 UUID를 1회 저장해 재사용
 */
export async function getOrCreateUserId(): Promise<string> {
  const storedUserId = await AsyncStorage.getItem(USER_ID_KEY);

  if (storedUserId) {
    return storedUserId;
  }

  const newUserId = Crypto.randomUUID();
  await AsyncStorage.setItem(USER_ID_KEY, newUserId);

  return newUserId;
}

/*
    저장된 UUID를 조회
    아직 생성되지 않았다면 null을 반환
 */
export async function getUserId(): Promise<string | null> {
  return AsyncStorage.getItem(USER_ID_KEY);
}
