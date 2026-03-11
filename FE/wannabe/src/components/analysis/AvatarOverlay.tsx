import { View } from 'react-native';
import { styles } from '@/components/analysis/AvatarOverlay.styles';

// 3D 아바타 오버레이 컴포넌트
export default function AvatarOverlay() {
  return <View pointerEvents="none" style={styles.container} />;
}
