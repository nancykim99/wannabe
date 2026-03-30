import js from '@eslint/js'; // ESLint의 기본 추천 규칙
import globals from 'globals'; // 브라우저 및 Node.js의 전역 변수 허용용 플러그인
import tseslint from 'typescript-eslint'; // TypeScript 코드 검사용 플러그인
import pluginReact from 'eslint-plugin-react'; // React 관련 컨벤션 검사용 플러그인
import reactHooks from 'eslint-plugin-react-hooks'; // React Hooks의 잠재적 버그 예방용 규칙 검사
import prettierPlugin from 'eslint-plugin-prettier'; // Prettier 규칙을 ESLint 내에서 실행
import eslintConfigPrettier from 'eslint-config-prettier'; // ESLint와 Prettier간 겹치는 규칙 비활성화 (포매팅 충돌 방지)
import { defineConfig } from 'eslint/config';

export default defineConfig([
  {
    // ESLint 검사에서 제외할 폴더나 파일들
    ignores: ['scripts/'],
  },
  {
    // 검사를 수행할 대상 파일 확장자 배열
    files: ['**/*.{js,mjs,cjs,ts,mts,cts,jsx,tsx}'],
    languageOptions: {
      globals: {
        // 브라우저에서 제공하는 객체들(window, document 등)을 에러 없이 사용하도록 허용
        ...globals.browser,
      },
      parserOptions: {
        ecmaFeatures: {
          // JSX 구문 파싱 허용 (React 컴포넌트 파일용)
          jsx: true,
        },
      },
    },
  },

  js.configs.recommended,
  ...tseslint.configs.recommended,
  pluginReact.configs.flat.recommended,

  {
    // 개별 플러그인들을 "plugins" 객체에 등록하여 사용할 수 있게 함
    plugins: {
      'react-hooks': reactHooks,
      prettier: prettierPlugin,
    },
    // 규칙 세부 설정 (error: 위반 시 오류, warn: 위반 시 경고, off: 비활성화)
    rules: {
      // React 17부터는 import React가 필수 아님. 이를 반영하여 경고 끄기
      'react/react-in-jsx-scope': 'off',
      // Hooks 사용 조건을 위반한 경우 (예: 조건문 내 호출) 즉시 에러 발생
      'react-hooks/rules-of-hooks': 'error',
      // useEffect 등에서 필요한 의존성(dependency) 누락 시 경고 발생
      'react-hooks/exhaustive-deps': 'warn',
      // 코드 스타일(띄어쓰기 등)이 Prettier 룰을 어기면 ESLint 에러로 표시
      'prettier/prettier': 'error',
    },
    settings: {
      react: {
        // 사용중인 React 버전을 자동으로 감지
        version: 'detect',
      },
    },
  },

  eslintConfigPrettier,

  {
    // Node.js 환경 설정 파일들 (metro.config.js, babel.config.js 등)
    files: ['*.config.js', 'babel.config.js'],
    languageOptions: {
      globals: {
        ...globals.node,
      },
    },
    rules: {
      '@typescript-eslint/no-require-imports': 'off',
    },
  },
]);
