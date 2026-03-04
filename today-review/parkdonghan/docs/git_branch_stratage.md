# **🐙 Git** Flow 전략

> 
> 
> 
> Git 저장소에서는 **Git Flow 기반의 브랜치 작업 흐름**만을 관리한다.
> 

---

## 1. 브랜치 전략

### 작업 브랜치 생성

- Jira 이슈 화면에서 **브랜치 생성(Create Branch)** 기능을 사용
- 생성된 브랜치는 Jira에서의 이슈 번호가 포함된 이름을 가짐

⇒ Jira 이슈와 Git 브랜치 간 자동 연결을 유지

### 브랜치 구조

![image.png](attachment:095140f7-ec4f-4749-a5d9-4013a7d3bfb2:image.png)

```
main     ────────────────●(tag v1.2)────────
            ▲         ┌─── release/1.2 ───┐
            │         └─────────┬─────────┘
develop  ───┼─────┬─────────────┴────────────
            ├─ feature/A ───────┘
            └─ feature/B ───────┘
hotfix/*: main에서 급하게 따서 main+develop에 반영

develop: main에서 나오고
feat/*: develop에서 나온다
fix/*: develop에서 나온다
release: develop에서 나온다
```

### 브랜치 종류 및 역할

**`master`**

- 운영 서버 배포 브랜치
- 안정성이 검증된 코드만 유지
- **직접 커밋 금지**

**`release`**

- 배포 준비 브랜치
- develop 브랜치 기준으로 생성
- 테스트 서버 배포 및 QA 진행
- 검증 완료 후 main 브랜치로 병합

**`develop`**

- 개발 중인 기능을 통합하는 브랜치
- feat / hotfix 브랜치의 병합 대상
- 배포 전 최종 테스트 기준 브랜치

**`feat/FE-{ticket-number}-{기능}`**

- 프론트엔드 기능 개발 브랜치
- 지라 task 단위로 생성
- 개발 완료 후 develop 브랜치로 병합
- 예시: feat/FE-S14P11A501-127-회원가입

**`feat/BE-{ticket-number}-{기능}`**

- 백엔드 기능 개발 브랜치
- 지라 task 단위로 생성
- 개발 완료 후 develop 브랜치로 병합
- 예시: feat/BE-S14P11A501-127-회원가입

**`feat/AI-{ticket-number}-{기능}`**

- 인공지능 기능 개발 브랜치
- 지라 task 단위로 생성
- 개발 완료 후 develop 브랜치로 병합
- 예시: feat/AI-S14P11A501-127-VIT

**`fix/FE-{ticket-number}-{기능}`**

- 프론트엔드 PR 이후 수정 브랜치
- 지라 task 단위로 생성
- 개발 완료 후 develop 브랜치로 병합
- 예시: fix/FE-S14P11A501-127-회원가입

**`fix/BE-{ticket-number}-{기능}`**

- 백엔드 PR 이후 수정 브랜치
- 지라 task 단위로 생성
- 개발 완료 후 develop 브랜치로 병합
- 예시: fix/BE-S14P11A501-127-회원가입

**`fix/AI-{ticket-number}-{기능}`**

- 인공지능 PR 이후 수정 브랜치
- 지라 task 단위로 생성
- 개발 완료 후 develop 브랜치로 병합
- 예시: fix/AI-S14P11A501-127-VIT

**`hotfix/{기능 설명}`**

- 배포 후 발견된 오류 또는 긴급 수정 브랜치
- 빠른 문제 해결을 위한 브랜치
- 수정 완료 후 develop 브랜치로 병합

---

# **🐙 Git** commit 컨벤션

| 태그 | 설명 |
| --- | --- |
| `feat` | 새로운 기능 추가 (디자인 포함) |
| `fix` | 버그 수정 |
| `docs` | 문서 수정 |
| `style` | 코드 포맷팅, 세미콜론 누락 등 코드 변경이 없는 경우 |
| `refactor` | 코드 리팩토링 |
| `test` | 테스트 코드 추가 또는 수정 |
| `chore` | 빌드 업무, 패키지 매니저 설정 등 기타 작업 |
- 예시
    
    ![image.png](../images/git_example.png)
    

---

# **🐙 PR** template

```jsx
## 기능 설명
필요시 실행 결과 스크린샷 첨부 (프론트는 화면의 변경이 있을 경우 디바이스 별로 업로드)
<br>

## 체크리스트
- [ ] PR 제목 규칙 잘 지켰는가?
- [ ] 추가/수정사항을 설명하였는가?
- [ ] 이슈넘버를 적었는가?
- [ ] master로 merge 설정이 되어있지는 않은가?
```