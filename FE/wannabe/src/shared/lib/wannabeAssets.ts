import { ImageSource } from 'expo-image';
import aaaa0001Mini from '@assets/images/wannabe-images/aaaaaaaa-0000-0000-0000-000000000001/profile_image_mini.png';
import aaaa0001 from '@assets/images/wannabe-images/aaaaaaaa-0000-0000-0000-000000000001/profile_image.png';
import aaaa0001Court from '@/assets/images/wannabe-images/aaaaaaaa-0000-0000-0000-000000000001/profile_court_image.png';
import bbbb0001Mini from '@assets/images/wannabe-images/bbbbbbbb-0000-0000-0000-000000000001/profile_image_mini.png';
import bbbb0001 from '@assets/images/wannabe-images/bbbbbbbb-0000-0000-0000-000000000001/profile_image.png';
import bbbb0001Court from '@/assets/images/wannabe-images/bbbbbbbb-0000-0000-0000-000000000001/profile_court_image.png';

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
    profile_image: aaaa0001,
    profile_image_mini: aaaa0001Mini,
    profile_court_image: aaaa0001Court,
  },
  'bbbbbbbb-0000-0000-0000-000000000001': {
    profile_image: bbbb0001,
    profile_image_mini: bbbb0001Mini,
    profile_court_image: bbbb0001Court,
  },
};

export function getWannabeAsset(wannabeId: string | null | undefined): WannabeAsset | null {
  if (!wannabeId) return null;
  return wannabeAssets[wannabeId] ?? null;
}
