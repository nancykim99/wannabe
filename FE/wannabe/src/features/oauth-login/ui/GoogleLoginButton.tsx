import { Image, Text, TouchableOpacity } from 'react-native';
import { styles } from './GoogleLoginButton.styles';

import googleLogo from '@/assets/images/Logo-google-icon-PNG.png';

interface Props {
  onPress: () => void;
  disabled?: boolean; // request 준비 전 버튼 비활성화용
}

export default function GoogleLoginButton({ onPress, disabled }: Props) {
  return (
    <TouchableOpacity
      style={[styles.button, disabled && styles.buttonDisabled]} // 비활성화 시 흐리게
      onPress={onPress}
      activeOpacity={0.8}
      disabled={disabled}
    >
      {/* Google 로고 이미지 — 왼쪽 고정 배치 */}
      <Image source={googleLogo} style={styles.logo} resizeMode="contain" />

      {/* 버튼 라벨 */}
      <Text style={styles.label}>Continue with Google</Text>
    </TouchableOpacity>
  );
}
