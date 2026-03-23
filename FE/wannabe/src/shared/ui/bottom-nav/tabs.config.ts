import type { Href } from 'expo-router';

// 하단 네비게이션 탭 설정
// path: 탭 버튼 클릭 시 이동할 경로 (expo-router Href 타입 사용)
// icon.focused: 활성 탭 아이콘 / icon.unfocused: 비활성 탭 아이콘
// size: 아이콘마다 시각적 크기가 달라 개별 지정해 균일하게 보이도록 맞춤
export const TABS = [
  {
    name: 'analyses',
    path: '/analyses' as Href,
    // 분석 상세 페이지(/analysis/...)에서도 이 탭이 활성화되도록 프리픽스 지정
    activeFor: ['/analyses', '/analysis/'],
    icon: { focused: 'list', unfocused: 'list-outline' },
    size: 28,
  },
  {
    // TODO: 사진 업로드 페이지 경로에 맞춰 수정 필요
    name: 'upload',
    path: '/upload' as Href,
    activeFor: ['/upload', '/player-select', '/wannabe-select'],
    icon: { focused: 'add-circle', unfocused: 'add-circle-outline' },
    size: 30,
  },
  {
    name: 'my-page',
    path: '/my-page' as Href,
    activeFor: ['/my-page'],
    icon: { focused: 'person', unfocused: 'person-outline' },
    size: 27,
  },
] as const;
