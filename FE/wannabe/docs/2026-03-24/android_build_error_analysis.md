# Android 빌드 에러 분석: `com.anonymous.wannabe` 패키지 참조 오류

## 에러 증상

```
> Task :app:compileDebugJavaWithJavac FAILED
error: package com.anonymous.wannabe does not exist
    if (com.anonymous.wannabe.BuildConfig.IS_NEW_ARCHITECTURE_ENABLED) {
```

`npx expo run:android` 실행 시 자동 생성되는 `ReactNativeApplicationEntryPoint.java`가 잘못된 패키지명 `com.anonymous.wannabe`를 참조하여 빌드 실패.

---

## 근본 원인 분석

### 에러 발생 체인 (소스 코드 레벨)

```
settings.gradle
  └─ reactSettings.autolinkLibrariesFromCommand()
       └─ ReactSettingsExtension.kt
            └─ 실행: npx @react-native-community/cli config
                 └─ 출력 → autolinking.json 저장
                      └─ "project.android.packageName": "com.anonymous.wannabe"  ← ★ 문제 지점
                           └─ GenerateEntryPointTask.kt
                                └─ {{packageName}} 치환 → ReactNativeApplicationEntryPoint.java 생성
                                     └─ com.anonymous.wannabe.BuildConfig 참조 → 컴파일 에러
```

### 핵심 파일별 역할

| 파일                                    | 위치                                                                   | 역할                                                                    |
| --------------------------------------- | ---------------------------------------------------------------------- | ----------------------------------------------------------------------- |
| `settings.gradle`                       | `android/settings.gradle`                                              | `autolinkLibrariesFromCommand()` 호출                                   |
| `ReactSettingsExtension.kt`             | `node_modules/@react-native/gradle-plugin/settings-plugin/`            | `npx @react-native-community/cli config` 실행 → `autolinking.json` 생성 |
| `autolinking.json`                      | `android/build/generated/autolinking/`                                 | 프로젝트 패키지명 포함한 자동 링킹 설정 JSON                            |
| `GenerateEntryPointTask.kt`             | `node_modules/@react-native/gradle-plugin/react-native-gradle-plugin/` | `autolinking.json`의 `packageName` 읽어 Java 파일 생성                  |
| `ReactNativeApplicationEntryPoint.java` | `android/app/build/generated/autolinking/`                             | 빌드 시 컴파일되는 자동 생성 엔트리포인트                               |

### 왜 `com.anonymous.wannabe`가 나오는가?

1. **`npx @react-native-community/cli config`** 명령이 프로젝트의 Android 패키지명을 결정할 때, **`AndroidManifest.xml`의 `package` 속성을 우선적으로 참조**
2. 현재 git에 커밋된 `AndroidManifest.xml`에는 **`package` 속성이 없음** (AGP 8+ 스타일)
3. `build.gradle`의 `namespace 'com.wannabe.app'`은 Gradle DSL 수준에서만 유효하며, **CLI가 이를 파싱하지 못함**
4. CLI가 패키지명을 찾지 못하면 **`app.json`의 `slug`(`wannabe`)를 기반으로** 기본값 `com.anonymous.wannabe`를 생성

### 왜 캐시 삭제가 안 먹히는가?

`ReactSettingsExtension.kt`의 캐시 로직:

```kotlin
// isCacheDirty() 함수 (라인 122-135)
if (cacheJsonConfig.exists().not() || cacheJsonConfig.length() == 0L) {
    return true  // 캐시 파일이 없으면 재생성
}
val lockFilesChanged = checkAndUpdateLockfiles(lockFiles, cacheFolder)
if (lockFilesChanged) {
    return true  // lock 파일 SHA가 바뀌면 재생성
}
return isConfigModelInvalid(...)  // 모델 검증
```

- `android/app/build` 폴더를 지워도, **`android/build/generated/autolinking/`** 폴더의 `autolinking.json`과 `.sha` 파일은 별도 위치
- `rm -rf android/app/build android/.gradle`은 **app 수준의 빌드 산출물**만 지움
- `autolinking.json`은 **루트 `android/build/` 폴더**에 있으므로 함께 지워야 재생성됨
- 그러나 재생성해도 `AndroidManifest.xml`에 `package` 속성이 없으면 동일한 `com.anonymous.wannabe`가 다시 생성됨

---

## 현재 프로젝트 설정 상태

| 설정 파일             | 항목                          | 값                      | 비고               |
| --------------------- | ----------------------------- | ----------------------- | ------------------ |
| `app.json`            | `expo.android.package`        | `com.wannabe.app`       | ✅ 정상            |
| `build.gradle`        | `namespace`                   | `com.wannabe.app`       | ✅ 정상            |
| `build.gradle`        | `applicationId`               | `com.wannabe.app`       | ✅ 정상            |
| `AndroidManifest.xml` | `package`                     | **(없음)**              | ❌ **이것이 문제** |
| `autolinking.json`    | `project.android.packageName` | `com.anonymous.wannabe` | ❌ 잘못된 캐시 값  |

---

## 해결 방법

### 방법 1: `AndroidManifest.xml`에 `package` 속성 추가 (권장)

```xml
<!-- 수정 전 -->
<manifest xmlns:android="http://schemas.android.com/apk/res/android" xmlns:tools="http://schemas.android.com/tools">

<!-- 수정 후 -->
<manifest xmlns:android="http://schemas.android.com/apk/res/android" xmlns:tools="http://schemas.android.com/tools" package="com.wannabe.app">
```

**그리고 반드시** 기존 캐시된 `autolinking.json`도 삭제해야 함:

```bash
rm -rf android/build android/app/build
npx expo run:android
```

> [!IMPORTANT]
> `android/app/build`가 아니라 **`android/build`** (루트 빌드 폴더)를 삭제해야 `autolinking.json` 캐시가 제거됩니다.

### 방법 2: `npx expo prebuild --clean` 사용

```bash
npx expo prebuild --clean
npx expo run:android
```

Expo가 `app.json`의 `android.package`를 기반으로 네이티브 프로젝트를 처음부터 새로 생성합니다.  
이 경우 `AndroidManifest.xml`에 `package` 속성이 자동으로 포함됩니다.

> [!WARNING]
> `prebuild --clean`은 `android/` 폴더 전체를 삭제 후 재생성하므로, `gradle.properties`의 키스토어 설정 등 수동으로 추가한 항목은 백업이 필요합니다.

---

## 참고: 파일 위치

- 에러 원인 JSON: `android/build/generated/autolinking/autolinking.json`
- 자동 생성 Java: `android/app/build/generated/autolinking/src/main/java/com/facebook/react/ReactNativeApplicationEntryPoint.java`
- RN Gradle 플러그인: `node_modules/@react-native/gradle-plugin/`
  - `settings-plugin/.../ReactSettingsExtension.kt` (autolinking.json 생성)
  - `react-native-gradle-plugin/.../GenerateEntryPointTask.kt` (Java 파일 생성)
