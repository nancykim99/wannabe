import { Text, TouchableOpacity, View } from 'react-native';
import { styles } from './GoogleLoginButton.styles';

// onPress: LoginPage에서 "버튼 눌리면 이걸 실행해" 라고 전달받는 함수
interface Props {
  onPress: () => void;
}

export default function GoogleLoginButton({ onPress }: Props) {
  return (
    // 흰 배경 + 테두리 버튼 — onPress는 LoginPage에서 전달받음
    <TouchableOpacity style={styles.button} onPress={onPress} activeOpacity={0.8}>
      {/* Google G 아이콘 — 4색 텍스트로 표현 */}
      <View style={styles.iconContainer}>
        <Text style={styles.iconBlue}>G</Text>
        <Text style={styles.iconRed}>o</Text>
        <Text style={styles.iconYellow}>o</Text>
        <Text style={styles.iconBlue}>g</Text>
        <Text style={styles.iconGreen}>l</Text>
        <Text style={styles.iconRed}>e</Text>
      </View>

      {/* 버튼 라벨 */}
      <Text style={styles.label}>Continue with Google</Text>
    </TouchableOpacity>
  );
}
