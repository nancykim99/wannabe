# 📱 React Native 속성 요약(환승 개발)
**대상:** Vue, React 웹 개발을 경험해 본 분
**목적:** 기존 웹 프론트엔드 지식을 React Native(RN)로 치환하여 모바일 앱 개발의 핵심 차이를 단시간에 깨닫기

---

## 🚀 1분 핵심 요약 치트시트 (Web vs App 맵핑)
바쁜 웹 개발자를 위한 모바일 앱 개발 핵심 문법과 주의사항 총정리 표입니다.

| 구분 | 🌐 웹 프론트엔드 (React) | 📱 모바일 앱 (React Native) | 💡 치명적 차이 및 주의점 |
|:---:|:---|:---|:---|
| **기본 뼈대** | `<div>`, `<span>` | **`<View>`, `<Text>`** | 컴포넌트 미사용 시 앱 문법 에러로 빌드/렌더링 불가 |
| **물리적 제약** | `Viewport` (반응형 100vh) | **`<SafeAreaView>`<br>`<KeyboardAvoidingView>`** | 노치 펀치홀, **가상 키보드가 화면 덮어버림을 수동 방어** |
| **스크롤/리스트** | `<ul>`, `.map()` (자동 스크롤) | **`<ScrollView>`, `<FlatList>`** | `.map()`으로 대량의 DOM 렌더링 시 **메모리(RAM) 터짐** |
| **라우팅 (화면 이동)** | 페이지 파괴 & 교체 (Unmount) | **화면 겹겹이 쌓기 (Stack)** | 이전 화면은 **안 보여도 백그라운드 메모리에 살아있음** |
| **생명주기/상태** | 화면 벗어나면 종료 | **백그라운드 구동 (Background)** | 타이머/API 미종료 시 배터리 광탈 & 발열 기기 **(좀비 프로세스 방지)** |
| **기기 권한 제어** | 브라우저 내장 API에 한정됨 | **네이티브 모듈 (Expo SDK)** | 카메라, 사진첩, 블루투스 등 기기 센서 자유롭게 호출/제어 |

---

## 📑 목차
1. [🧐 들어가며: 왜 똑같은 React인데 낯설까?](#-들어가며-왜-똑같은-react인데-낯설까)
2. [📱 핵심 배경지식: 모바일 앱 개발이 웹과 다른 이유 3가지](#-핵심-배경지식-모바일-앱-개발이-웹과-다른-이유-3가지)
3. [1. 뼈대 잡기: `<div>` vs `<View>`](#1-뼈대-잡기-div-vs-view)
4. [2. 물리적 제약의 방어: 하드웨어의 UI 침범](#2-물리적-제약의-방어-하드웨어의-ui-침범)
5. [3. 스크롤과 리스트 최적화: 왜 굳이 `<FlatList>`를 배워야 할까?](#3-스크롤과-리스트-최적화-왜-굳이-flatlist를-배워야-할까)
6. [4. 렌더링과 상태 관리: 앱에서의 무한 루프는 곧 '발열과 방전'](#4-렌더링과-상태-관리-앱에서의-무한-루프는-곧-발열과-방전)
7. [5. 라이프사이클: 안 보인다고 죽은 게 아니다! (Unmount 주의)](#5-라이프사이클-안-보인다고-죽은-게-아니다-unmount-주의)
8. [6. 화면 라우팅: 페이지 교체(Web) vs 📚 카드 쌓기(Stack)](#6-화면-라우팅-페이지-교체web-vs--카드-쌓기stack)
9. [7. 네이티브 기능 뚫기 (사진첩, 카메라 권한)](#7-네이티브-기능-뚫기-사진첩-카메라-권한)
10. [🚀 부록: 실행 환경 비교 (화면 확인 방법)](#-부록-실행-환경-비교-화면-확인-방법)

---

## 🧐 들어가며: 왜 똑같은 React인데 낯설까?
React Native는 화면을 그리는 **도구(렌더링 엔진)**가 웹 브라우저가 아닙니다. 
우리가 작성한 JavaScript(React) 코드는 단지 지시서일 뿐, 실제 화면은 iOS와 Android의 **네이티브 OS**가 직접 그립니다.
따라서, 웹에서 숨쉬듯 쓰던 HTML/CSS 지식을 모바일의 문법으로 번역하는 과정이 필수적입니다.

---

## 📱 핵심 배경지식: 모바일 앱 개발이 웹과 다른 이유 3가지
웹 개발자가 앱에서 겪는 99%의 충돌은 **데스크톱과 너무도 다른 스마트폰의 "기기 환경적 한계"** 때문입니다.

1. 🚧 **물리적 제약 (노치, 키보드):** 깨끗한 사각형 브라우저와 달리, 폰은 **카메라 구멍과 솟아오르는 가상 키보드**에 의해 내 UI가 무자비하게 침범당합니다.
2. 🔋 **협소한 쇳덩어리 (발열과 배터리):** 쿨링팬이 빵빵한 PC와 달리, 스마트폰은 열 배출구가 없고 메모리가 작아 코드를 잘못 짜면 순식간에 불타는 핫팩(발열/방전)이 되거나 앱이 즉사(OOM)합니다.
3. 🧟 **백그라운드 생태계 (좀비 화면):** 방을 떠나면 전부 파괴(Unmount)되는 웹과 달리, 모바일 앱의 화면은 뒤로 가거나 카톡을 보러 숨겨져도 **뒷배경에서 죽지 않고 숨 쉬며 배터리를 갉아먹습니다.**

👉 *우리가 앞으로 배울 6가지 React Native 문법은, 모두 위 3가지 **모바일 단점을 방어하는 '생존 가이드'**입니다.*

---

## 1. 뼈대 잡기: `<div>` vs `<View>`
웹 개발에서 모든 구역을 나누던 `<div>`는 네이티브 환경에 존재하지 않습니다. 모바일 빌드 시 치명적 에러가 발생합니다.

### ❌ 웹 (React/Vue)
```jsx
// 웹에서는 div와 span으로 레이아웃과 텍스트를 구성
export default function WebComponent() {
  return (
    <div className="container">
      <span className="title">안녕하세요</span>
    </div>
  );
}
```

### 🟢 앱 (React Native)
```tsx
// RN에서는 OS가 이해할 수 있는 핵심 컴포넌트를 import 해야 합니다.
import { View, Text, StyleSheet } from 'react-native';

export default function MobileComponent() {
  return (
    <View style={styles.container}>
      <Text style={styles.title}>안녕하세요</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, justifyContent: 'center' }, // flex: 1은 꽉 찬 화면을 의미
  title: { fontSize: 20 }
});
```
💡 **핵심 요약:** `<div>`는 `<View>`로, 모든 텍스트(`span`, `p`)는 `<Text>`로 치환해야 OS가 화면에 그릴 수 있습니다.

---

## 2. 물리적 제약의 방어: 하드웨어의 UI 침범
웹 브라우저는 깨끗한 사각형 창이지만, 스마트폰은 **하드웨어(카메라 홀, 가상 키보드)가 내 UI를 가리고 침범**하는 기기입니다. 

* 🚨 **위험 1. 상단 노치/펀치홀 (카메라 구멍)**
  * **현상:** 콘텐츠가 카메라 영역에 겹쳐서 잘림
  * **해결:** 최상단을 `<SafeAreaView>`로 감싸 안전 구역 확보
* 🚨 **위험 2. 하단 가상 키보드**
  * **현상:** 텍스트 입력 시 키보드가 솟아오르며 기존 UI와 입력창을 **그대로 덮어버림** (타이핑이 안 보임)
  * **해결:** 폼을 `<KeyboardAvoidingView>`로 감싸 키보드 높이만큼 화면을 자동 밀어 올림

### 🟢 모바일 전용 방어막 기본 셋팅
```tsx
import { SafeAreaView, KeyboardAvoidingView, TextInput, Platform, View } from 'react-native';

export default function SafeScreen() {
  return (
    // 1. [상단 방어] 기기 카메라 홀 침범 방지
    <SafeAreaView style={{ flex: 1 }}>
      
      {/* 2. [하단 방어] 키보드 팝업 시 화면 위로 밀어올리기 */}
      <KeyboardAvoidingView 
        style={{ flex: 1 }} 
        behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
      >
        <View style={{ flex: 1, justifyContent: 'flex-end' }}>
          <TextInput placeholder="입력칸" />
        </View>
      </KeyboardAvoidingView>

    </SafeAreaView>
  );
}
```
💡 **핵심 통찰:** 모바일 코딩의 첫 단추는 화면을 예쁘게 그리는 것이 아니라, 디바이스의 **물리적 방어막**을 먼저 치는 것입니다.

---

## 3. 스크롤과 리스트 최적화: 왜 굳이 `<FlatList>`를 배워야 할까?
웹에서는 1,000개가 넘는 게시글 리스트를 `.map()`으로 몽땅 그려도 데스크톱의 빵빵한 RAM이 알아서 버텨줍니다. 본문이 길어지면 우측에 휠 스크롤바도 공짜로 생깁니다.
하지만 **모바일 기기는 메모리(RAM)가 매우 협소**합니다. 1,000개의 UI를 한 번에 메모리에 올리려 하면 앱이 그 즉시 강제 종료(OOM - Out of Memory)됩니다. 이것이 우리가 웹 방식(`.map()`)을 버리고 모바일 최적화의 꽃인 `<FlatList>`를 반드시 익혀야 하는 이유입니다.

### ❌ 웹의 무지성 렌더링 (React)
```jsx
// 1,000개의 데이터를 DOM에 한꺼번에 쑤셔넣음
function WebList() {
  return <ul>{dummyData.map(item => <li key={item.id}>{item.title}</li>)}</ul>;
}
```

### 🟢 앱의 스마트한 메모리 관리 (React Native `<FlatList>`)
```tsx
import { FlatList, View, Text } from 'react-native';

// 화면 밖으로 올라간 요소는 메모리에서 파괴하고, 밑에서 올라오는 요소만 새로 그립니다. (Recycling)
function MobileList() {
  return (
    <FlatList
      data={dummyData}
      keyExtractor={(item) => String(item.id)}
      renderItem={({ item }) => (
        <View style={{ padding: 20 }}>
          <Text>{item.title}</Text>
        </View>
      )}
    />
  );
}
```
💡 **핵심 통찰:** 모바일에서의 리스트는 "어떻게 보여줄까?"가 아니라 **"어떻게 메모리가 안 터지게 재활용할까?"**의 관점으로 접근해야 합니다. `<FlatList>`는 이를 해결하는 필수 도구입니다.

---

## 4. 렌더링과 상태 관리: 앱에서의 무한 루프는 곧 '발열과 방전'

* 🌐 **웹:** 무한 루프 발생 시 탭만 살짝 멈추는 정도 ("어? 렉 걸리네?")
* 📱 **앱:** 배터리가 한정되고 쿨링팬이 없는 기기이므로, 무한 루프 시 **CPU 100% 점유 ➡️ 초고속 방전 ➡️ 기기 발열 ➡️ 앱 강제 종료**의 치명적 결과 초래.

### ❌ 모바일 앱을 불태우는 치명적 실수
```tsx
import { useState, useEffect } from 'react';
import { Text } from 'react-native';

export default function BadScreen() {
  const [count, setCount] = useState(0);

  // 💣 실수: 의존성 배열 [] 누락!
  // 무한 렌더링 발생 -> 모바일 기기 급격한 발열 -> 앱 튕김
  useEffect(() => {
    setCount(count + 1); 
  }); 

  return <Text>{count}</Text>;
}
```

### 🟢 모바일 생명 연장: 철저한 의존성 관리
```tsx
  // ✅ 빈 배열을 넣어 렌더링 시 딱 한 번만 실행되게 차단하거나,
  // 정확한 변수만 감지하도록 지정하여 쓸데없는 리렌더링 낭비를 원천 봉쇄해야 합니다.
  useEffect(() => {
    setCount(count + 1); 
  }, []); 
```
💡 **핵심 통찰:** "최신 폰이니까 알아서 버텨주겠지"가 통하지 않습니다. 화면 렌더링과 상태 관리(`useState`, `useEffect`)를 짤 때, 내 코드가 **한정된 배터리와 기기를 갉아먹고 있다는 책임감**을 가지고 극한으로 최적화해야 합니다.

---

## 5. 라이프사이클: 안 보인다고 죽은 게 아니다! (Unmount 주의)

* 🌐 **웹:** 화면 이동 시 이전 화면의 컴포넌트가 완전히 파괴됨(Unmount).
* 📱 **앱:** 다른 화면으로 넘기거나 홈 버튼을 눌러도, **기존 화면은 파괴되지 않고 뒷배경(Stack)에서 투명망토를 쓴 채 영원히 실행됨.**

🚨 **주의: 백그라운드 리소스 누수 방지**
* **문제:** A에서 B 화면으로 이동해도, A 화면의 타이머(`setInterval`)나 데이터 통신(API)이 백그라운드에서 **계속 실행되어 기기 자원을 소모함.**
* **해결:** 웹 화면 전환 시 발생하는 `useEffect`의 cleanup(return) 함수를 맹신하면 안 됨. 화면 포커스 감지(`useFocusEffect`)나 기기 활성 상태(`AppState`)를 활용해 수동으로 중지 처리해야 함.

---

## 6. 화면 라우팅: 페이지 교체(Web) vs 📚 카드 쌓기(Stack)

* 🌐 **웹 라우팅:** 기존 도화지를 찢고 새 도화지에 그리는 방식
* 📱 **앱 라우팅 (Stack):** 기존 화면을 지우지 않고 **새 화면을 위로 겹겹이 쌓아 올리는(Stack) 방식**

💡 **핵심 통찰:** 화면을 파괴하지 않고 밑바탕에 깔아두었기 때문에, 위에 덮인 화면을 옆으로 치우는(스와이프) 순간 **이전 화면이 즉시 등장**하는 모바일 특유의 쾌적한 UX가 가능합니다.

---

## 7. 네이티브 기능 뚫기 (사진첩, 카메라 권한)
웹페이지는 보안 문제(Sandbox)로 사용자의 스마트폰 갤러리에 자유롭게 접근하기 어렵습니다. 
하지만 React Native로 만든 앱은 스마트폰에 집을 지은 원주민(Native)이기 때문에, OS의 핵심 자원을 자유롭게 끌어다 쓸 수 있습니다.

### ❌ 웹의 파일 업로드
```html
<!-- 웹 폼 요소에 갇혀있음, 브라우저가 제공하는 UI 틀을 벗어나기 힘듦 -->
<input type="file" accept="image/*" onChange={handleUpload} />
```

### 🟢 앱 (Expo Native API)
```tsx
// 버튼 UI를 내 마음대로 그릴 수 있고, 사진첩/카메라 호출 코드는 달랑 한 줄입니다.
import * as ImagePicker from 'expo-image-picker';
import { Button } from 'react-native';

export default function NativeGallery() {
  const pickImage = async () => {
    // 이 메서드 하나면 안드로이드/아이폰 네이티브 갤러리가 열리고 편집기까지 뜹니다.
    const result = await ImagePicker.launchImageLibraryAsync();
    console.log(result.assets[0].uri); // 선택한 로컬 이미지의 주소 반환
  };

  return <Button title="내 기기 사진첩 열기" onPress={pickImage} />;
}
```
💡 **핵심 요약:** 위치정보(GPS), 푸시 알림, 블루투스, 카메라 등 웹에서 구현하기 까다롭거나 불가능한 기기 고유 기능들을 React Native는 npm 모듈 설치와 JS 함수 하나로 통제할 수 있습니다. 위 코드가 바로 앱을 만드는 존재 이유입니다.

---

## 🚀 부록: 실행 환경 비교 (화면 확인 방법)

웹의 브라우저 역할을 하는 앱 테스트 환경은 크게 2가지입니다.

| 구분 | 📱 Expo Go | 💻 에뮬레이터 (Android Studio / Xcode 등) |
|---|---|---|
| **역할** | 내 실제 스마트폰에 깔아 쓰는 **'테스트 껍데기 앱'** | PC 메모리 위에 띄워두는 무거운 **'가상 스마트폰'** |
| **연결 방식** | `npx expo start --tunnel` 후 QR/URL 접속 | 로컬 PC 프로세스 직접 연결 (`--android`, `--ios`) |
| **강점** | 초기 폰 세팅 0초. 케이블 없이 즉시 렌더링 확인 가능 | 결제, 커스텀 블루투스 등 무거운 네이티브 패키지 빌드 대응 |
| **단점 및 주의** | **🔥 SDK 버전 매칭 필수:** 폰에 설치된 앱의 SDK 버전을 내 코드(`package.json`의 expo 버전)와 무조건 일치시켜야 함. 어긋나면 실행 불가 | 설치 악랄(환경변수 등 헬게이트). 데스크톱 RAM 과다 점유 |
