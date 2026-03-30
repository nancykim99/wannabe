import { Pressable, View } from 'react-native';
import { usePathname, useRouter } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { styles } from './BottomNavBar.styles';
import { TABS } from './tabs.config';

// 모든 화면 하단에 고정되는 네비게이션 바
// React Navigation의 탭 시스템에 의존하지 않고, usePathname으로 현재 경로를 직접 비교해 활성 탭을 결정한다.
export default function BottomNavBar() {
  // 현재 화면의 경로 (활성 탭 판별에 사용)
  const pathname = usePathname();
  // 탭 버튼 클릭 시 페이지 이동에 사용
  const router = useRouter();
  // 기기의 하단 safe area 높이 (홈 인디케이터 등과 겹치지 않도록 패딩 적용)
  const insets = useSafeAreaInsets();

  return (
    <View style={[styles.container, { paddingBottom: insets.bottom }]}>
      {TABS.map((tab) => {
        // 현재 경로가 탭의 activeFor 프리픽스 중 하나와 일치하면 활성 상태
        const isFocused = tab.activeFor.some((prefix) => pathname.startsWith(prefix));
        const iconName = isFocused ? tab.icon.focused : tab.icon.unfocused;
        // 활성 탭은 진한 색, 비활성 탭은 회색
        const iconColor = isFocused ? '#1A1A1A' : '#C0C0C0';

        return (
          <Pressable
            key={tab.name}
            style={styles.tabButton}
            onPress={() => router.navigate(tab.path)}
            accessibilityRole="button"
          >
            <Ionicons name={iconName} size={tab.size} color={iconColor} />
          </Pressable>
        );
      })}
    </View>
  );
}
