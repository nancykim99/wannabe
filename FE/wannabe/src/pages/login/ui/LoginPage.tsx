import { Image, ImageBackground, Text, View } from 'react-native';
import { useRouter } from 'expo-router';

import GoogleLoginButton from '@/features/oauth-login/ui/GoogleLoginButton';
import { useGoogleLogin } from '@/features/oauth-login/hooks/useGoogleLogin';
import { styles } from './LoginPage.styles';

import backgroundImage from '@/assets/images/background_login.png';
import logoImage from '@/assets/images/wannabe-logo.png';

export default function LoginPage() {
  const router = useRouter();

  // 로그인 성공 시 실행 — 토큰 저장 완료 후 화면 이동
  const handleSuccess = () => {
    router.replace('/wannabe-select');
  };

  // 구글 OAuth 훅 — promptAsync: 구글 로그인 창을 여는 함수
  const { promptAsync } = useGoogleLogin(handleSuccess);

  return (
    // 배경 이미지를 풀스크린으로 채움
    <ImageBackground source={backgroundImage} style={styles.background} resizeMode="cover">
      {/* 로고 — 화면 위에서 1/3 지점 */}
      <View style={styles.logoContainer}>
        <Image source={logoImage} style={styles.logoShadow} resizeMode="contain" />
        <Image source={logoImage} style={styles.logo} resizeMode="contain" />
      </View>

      {/* 하단 콘텐츠 영역 — 버튼과 안내 텍스트 */}
      <View style={styles.content}>
        {/* 안내 텍스트 */}
        <Text style={styles.hintText}>
          <Text style={styles.hintNormal}>Google로 </Text>
          <Text style={styles.hintBold}>시작하기</Text>
        </Text>

        {/* 구글 로그인 버튼 — 누르면 구글 OAuth 창 열림 */}
        <GoogleLoginButton
          onPress={() => promptAsync()} // 구글 로그인 창 열기
          disabled={false} // GoogleSignin은 request 객체 불필요
        />
      </View>
    </ImageBackground>
  );
}
