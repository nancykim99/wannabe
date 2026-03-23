import { Slot } from 'expo-router';

// (tabs) 그룹의 레이아웃
// 탭바는 루트 _layout.tsx에서 전역으로 관리하므로 여기서는 자식 화면을 그대로 렌더링한다.
export default function TabLayout() {
  return <Slot />;
}
