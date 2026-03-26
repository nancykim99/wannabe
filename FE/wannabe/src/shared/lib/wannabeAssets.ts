import { ImageSource } from 'expo-image';
import aaaa0001Mini from '@assets/images/wannabe-images/aaaaaaaa-0000-0000-0000-000000000001/profile_image_mini.png';

export type WannabeAsset = {
  profile_image?: ImageSource | number;
  profile_image_mini?: ImageSource | number;
  profile_court_image?: ImageSource | number;
  nationality_image?: ImageSource | number;
};

// wannabe_id → 로컬 이미지 파일 매핑
// assets/wannabes/{wannabe_id}/ 아래에 파일을 추가하고 여기에 등록하세요
const wannabeAssets: Record<string, WannabeAsset> = {
  'aaaaaaaa-0000-0000-0000-000000000001': {
    profile_image_mini: aaaa0001Mini,
  },
};

export function getWannabeAsset(wannabeId: string | null | undefined): WannabeAsset | null {
  if (!wannabeId) return null;
  return wannabeAssets[wannabeId] ?? null;
}
