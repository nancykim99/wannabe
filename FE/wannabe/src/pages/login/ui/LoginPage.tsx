import { Image, ImageBackground, Text, View } from 'react-native';
import { useRouter } from 'expo-router';

import GoogleLoginButton from '@/features/oauth-login/ui/GoogleLoginButton';
import { useGoogleLogin } from '@/features/oauth-login/hooks/useGoogleLogin';
import { styles } from './LoginPage.styles';

import backgroundImage from '@/assets/images/background_login.png';
import logoImage from '@/assets/images/wannabe-logo.png';

export default function LoginPage() {
  const { promptAsync } = useGoogleLogin();

  return (
    <ImageBackground source={backgroundImage} style={styles.background} resizeMode="cover">
      {/* 로고 — 화면 위에서 1/3 지점 */}
      <View style={styles.logoContainer}>
        <Image source={logoImage} style={styles.logoShadow} resizeMode="contain" />
        <Image source={logoImage} style={styles.logo} resizeMode="contain" />
      </View>

      {/* 하단 콘텐츠 영역 — 버튼과 안내 텍스트 */}
      <View style={styles.content}>
        <Text style={styles.hintText}>
          <Text style={styles.hintNormal}>Google로 </Text>
          <Text style={styles.hintBold}>시작하기</Text>
        </Text>

        <GoogleLoginButton onPress={() => promptAsync()} disabled={false} />
      </View>
    </ImageBackground>
  );
}
