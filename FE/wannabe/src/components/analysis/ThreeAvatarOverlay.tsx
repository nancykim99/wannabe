import { View } from 'react-native';
import { styles } from './ThreeAvatarOverlay.styles';

// 3D 아바타 오버레이 컴포넌트
export default function ThreeAvatarOverlay() {
  return <View pointerEvents="none" style={styles.container} />;
}
