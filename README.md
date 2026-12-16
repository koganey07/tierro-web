# 티에로 스튜디오 웹사이트

Cloudflare Workers에서 돌아가는 정적 사이트예요. 이 저장소가 바뀌면 사이트가 자동으로 다시 배포돼요.

```
index.html          ← 스튜디오 홈 (자동 생성: 직접 고치지 않기)
src/page.html       ← 스튜디오 홈 아티팩트 원본 그대로
img/ video/         ← 스튜디오 홈 이미지·영상
uv/ tbs/ …          ← (예정) IP별 폴더, 구조는 위와 같음
_tierro/admin.js    ← 작업자 모드 (아티팩트의 주인 확인·저장을 대신함)
server/api/ + worker/      ← 작업자 패널 저장 기능 (Cloudflare Worker)
tools/              ← 아티팩트 → 사이트 반영 도구
_headers            ← 캐시 설정
```

## 작업 흐름

1. **아티팩트에서 수정하고 확인**
2. Claude에게 **"Vercel에 반영해줘"**(= 사이트에 반영) 요청
   → `src/page.html`에 아티팩트를 그대로 넣고 `python3 tools/build_page.py ""`로 `index.html`을 만들어 올림
3. 1분 안에 사이트에 반영

예약 작업이 하루 한 번 아티팩트와 사이트를 비교해서 빠진 반영을 채워요.

## 작업자 모드 (공개 설정 · New/Update)

- 사이트 주소 뒤에 `?admin`을 붙여 들어가서 비밀번호 입력 → 아티팩트와 같은 패널이 나와요.
- 저장하면 GitHub에 기록되고, 사이트에 반영되면 페이지가 저절로 새로고침돼요.
- 사이트에서 바꾼 설정이 아티팩트보다 최근이면, 다음 반영 때 그 설정을 지키고 아티팩트에도 되돌려 넣어요.

필요한 비밀 값 (Cloudflare → 프로젝트 → Settings → Variables and Secrets, 종류는 Secret):

| 이름 | 값 |
|---|---|
| `ADMIN_PASSWORD` | 작업자 비밀번호 |
| `GITHUB_TOKEN` | `tierro-web` 저장소 Contents 읽기/쓰기 토큰 |

## 용량 제한 (Cloudflare 무료)

파일 하나 25MB, 사이트 전체 2만 개 파일까지. 큰 영상은 줄여서 넣어요.
