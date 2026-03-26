import { ImageBackground, Text, View } from 'react-native';
import GoogleLoginButton from '@/features/oauth-login/ui/GoogleLoginButton';
import { useGoogleLogin } from '@/features/oauth-login/hooks/useGoogleLogin';
import { styles } from './LoginPage.styles';

import backgroundImage from '@/assets/images/background_login.png';

export default function LoginPage() {
  const { promptAsync } = useGoogleLogin();

  return (
    <ImageBackground source={backgroundImage} style={styles.background} resizeMode="cover">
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
