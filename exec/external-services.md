# 외부 서비스 정보 정리

> 프로젝트에서 사용하는 외부 서비스의 가입 및 활용에 필요한 정보를 정리한 문서입니다.  
>  **실제 키/시크릿 값은 이 문서에 작성하지 않습니다. 팀원 간 별도 채널로 공유하세요.**

---

## 1. 소셜 로그인 - Google

### 가입 및 발급 경로

1. [Google Cloud Console](https://console.cloud.google.com) 접속 및 로그인
2. 상단 프로젝트 선택 → 프로젝트 없으면 새로 생성
3. 좌측 메뉴 → **API 및 서비스** → **사용자 인증 정보**
4. **사용자 인증 정보 만들기** → **OAuth 클라이언트 ID** 선택
5. 애플리케이션 유형 → **웹 애플리케이션** 선택
6. 아래 항목 설정 후 저장
   - 승인된 JavaScript 원본: `http://localhost:8080`
   - 승인된 리디렉션 URI: `http://localhost:8080/login/oauth2/code/google`
7. 생성 완료 후 **Client ID**, **Client Secret** 발급 확인

### 발급된 값 적용 위치 (프로젝트 내)

```
src/main/resources/application.yml
```
```yaml
spring:
  security:
    oauth2:
      client:
        registration:
          google:
            client-id: # 발급받은 Client ID 입력
            client-secret: # 발급받은 Client Secret 입력
            scope: profile, email
```

### 주의사항
- **Client ID / Client Secret은 이 문서에 작성하지 않음** → 팀원 간 직접 공유
- `application.yml`은 `.gitignore`에 등록하거나 별도 `application-local.yml`로 분리 관리
- 운영 환경 배포 시 리디렉션 URI를 실제 도메인으로 변경 필요

---

## 2. 파일 스토리지 - MinIO

### 설치 및 실행 방법 (Docker)

```bash
docker run -p 9000:9000 -p 9001:9001 \
  -e MINIO_ROOT_USER={Access Key} \
  -e MINIO_ROOT_PASSWORD={Secret Key} \
  quay.io/minio/minio server /data --console-address ":9001"
```

- **API 포트**: 9000
- **콘솔(웹 UI) 포트**: 9001 → 브라우저에서 `http://localhost:9001` 접속

### 버킷 생성 방법

1. `http://localhost:9001` 접속
2. 좌측 메뉴 → **Buckets** → **Create Bucket**
3. 버킷 이름 입력 후 생성

### 발급된 값 적용 위치 (프로젝트 내)

```
src/main/resources/application.yml
```
```yaml
minio:
  endpoint: http://localhost:9000
  access-key: # 설정한 Access Key 입력
  secret-key: # 설정한 Secret Key 입력
  bucket-name: # 생성한 버킷 이름 입력
```
