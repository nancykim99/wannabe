import { ImageBackground, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import GoogleLoginButton from '@/features/oauth-login/ui/GoogleLoginButton';
import { styles } from './LoginPage.styles';

// 배경 이미지 — WannaBe 로고 + 테니스 공이 포함된 이미지
const backgroundImage = require('@/assets/images/background_login.png');

export default function LoginPage() {
  const insets = useSafeAreaInsets(); // 노치/홈바 영역 안전하게 피하기

  return (
    // 배경 이미지를 풀스크린으로 채움
    <ImageBackground source={backgroundImage} style={styles.background} resizeMode="cover">

      {/* 하단 콘텐츠 영역 — 버튼과 안내 텍스트 */}
      <View style={[styles.content, { paddingBottom: insets.bottom + 24 }]}>

        {/* 안내 텍스트 — 최근 로그인 방법 표시 (현재는 고정값) */}
        <Text style={styles.hintText}>
          <Text style={styles.hintNormal}>Google로 </Text>
          <Text style={styles.hintBold}>시작하기</Text>
        </Text>

        {/* 구글 로그인 버튼 */}
        <GoogleLoginButton />

      </View>
    </ImageBackground>
  );
}
