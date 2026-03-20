import { Text, TouchableOpacity, View } from 'react-native';
import { styles } from './GoogleLoginButton.styles';

export default function GoogleLoginButton() {
  const handlePress = () => {
    // TODO: 구글 OAuth 연동 시 여기에 로직 추가
  };

  return (
    // 흰 배경 + 테두리 버튼
    <TouchableOpacity style={styles.button} onPress={handlePress} activeOpacity={0.8}>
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
