# Git 경로 에러(pathspec error) 발생 원인 분석

현재 명령어들이 실패한 핵심 원인은 **현재 터미널의 작업 디렉토리(경로) 위치**와 **입력한 파일 경로**가 맞지 않기 때문입니다.

현재 터미널 프롬프트를 보면 위치가 다음과 같습니다:
`~/Desktop/0312/S14P21A405/FE/wannabe`

Git 명령어에 입력하는 경로는 **현재 내가 있는 폴더를 기준**으로 파일을 탐색(상대 경로)합니다. 각 명령어별 실패 원인을 분석해 드립니다.

---

## 1. `git restore BE/wannabe/bin/main/application-dev.yml`

- **원인**: 현재 위치가 이미 `FE/wannabe` 폴더 안인데, 그 안에서 `BE/wannabe/...` 폴더를 찾으려고 시도했기 때문입니다. (즉, 컴퓨터는 `FE/wannabe/BE/wannabe/...`를 찾으려다 실패한 것입니다.)
- **올바른 방법**: BE 폴더의 파일을 조작하려면, 터미널 위치를 프로젝트 최상위(`S14P21A405`)로 이동한 뒤 실행하거나, `../../BE/wannabe/bin/main/application-dev.yml` 처럼 상대경로로 상위 폴더로 이동해야 합니다.

## 2. `git add FE/wannabe/src/components/analysis/AvatarOverlay.tsx`

- **원인**: 에러 메시지(`could not open directory 'FE/wannabe/FE/wannabe/...'`)에 정확한 이유가 나와 있습니다. 이미 `FE/wannabe` 폴더에 들어와 있는데 파일 경로를 또 `FE/wannabe`로 시작했기 때문입니다.
- **올바른 명령어**: 현재 폴더 하위의 `src`부터 시작해야 합니다.
  👉 `git add src/components/analysis/AvatarOverlay.tsx`

## 3. `git restore application-dev.yml`

- **원인**: 파일명만 적으면 **현재 위치한 폴더(`FE/wannabe`) 바로 안**에서 해당 파일을 찾습니다. `application-dev.yml` 파일이 현재 위치에 없기 때문에 에러가 발생합니다.

## 4. `git add AvatarOverLay.tsx`

- **원인**: 이 명령어 역시 현재 폴더(`FE/wannabe`) 바로 안에 `AvatarOverLay.tsx` 파일이 있다고 가정하고 추가하려 한 것입니다. 해당 파일은 `src/components/analysis/` 폴더 깊숙한 곳에 있습니다. (추가로 대소문자 오타 `OverLay` -> `Overlay` 도 있습니다.)
- **올바른 명령어**: 파일의 정확한 전체 상대 경로를 적어주어야 합니다.
  👉 `git add src/components/analysis/AvatarOverlay.tsx`

---

### 💡 요약 핵심 팁!

터미널에서 Git 명령어를 사용할 때는 자신이 현재 **어느 디렉토리에 위치해 있는지** 확인하고, 그 **현재 위치를 출발점으로 하여 대상 파일까지의 경로(상대 경로)**를 정확히 적어주어야 합니다. 만약 경로 입력이 헷갈린다면 명령어 입력 중 `Tab` 키를 눌러 자동완성 기능을 활용해 보는 것을 추천합니다.
