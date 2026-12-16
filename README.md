# 티에로 스튜디오 웹사이트 (Vercel용)

빌드 과정이 필요 없는 정적 사이트예요. 폴더 하나가 페이지 하나예요.

```
tierro-web/
├─ index.html          ← 스튜디오 홈 (tierro.vercel.app/)
├─ img/                ← 스튜디오 홈 이미지
├─ video/              ← 단편 영상 (zipper_kid.mp4, milktea_lover.mp4 넣기)
├─ uv/                 ← (예정) 불쾌한 골짜기 → tierro.vercel.app/uv
├─ tbs/                ← (예정) 탈피의 경계  → tierro.vercel.app/tbs
├─ …                   ← IP마다 폴더 하나, 디자인은 각자 그대로
└─ vercel.json         ← 주소·캐시 설정
```

## 처음 한 번: 배포하기

1. **GitHub 저장소 만들기**
   github.com 에서 오른쪽 위 **+ → New repository** → 이름 `tierro-web` → **Create repository**.
2. **파일 올리기**
   새 저장소 화면의 **uploading an existing file** 링크 → 이 폴더 안의 파일과 폴더를 모두 끌어다 놓기 → **Commit changes**.
   (README.md, index.html, vercel.json, img 폴더 등. 폴더 자체가 아니라 *안의 내용*을 올려야 해요.)
3. **Vercel에 연결하기**
   vercel.com → **Continue with GitHub** 로 가입/로그인 → **Add New… → Project** → `tierro-web` 옆 **Import**.
   Framework Preset은 **Other** 그대로, 다른 설정은 건드리지 말고 **Deploy**.
4. 1분쯤 뒤 `tierro-web-xxxx.vercel.app` 주소가 생겨요. 이게 홈페이지예요.
   주소를 바꾸려면 Vercel 프로젝트 → **Settings → Domains**.

## 그다음부터: 수정하기

GitHub 저장소의 파일이 바뀌면 Vercel이 자동으로 다시 배포해요 (보통 1분 이내).

- 직접 고칠 때: GitHub에서 파일 열기 → 연필 아이콘 → 수정 → **Commit changes**
- Claude에게 맡길 때: claude.ai 설정에서 GitHub를 연결해 두면 Claude가 저장소에 바로 올릴 수 있어요.

> 주의: Claude 아티팩트를 고쳐도 Vercel 사이트는 바뀌지 않아요. 둘은 이제 별개의 사본이에요.
> 앞으로는 GitHub 저장소가 원본이에요.

## 작품 상태 바꾸기 (공개 중 / 공개 예정 / 준비 중)

아티팩트에 있던 "작업자 패널"은 Vercel에서는 나타나지 않아요. 대신 `index.html` 안의
`<script id="pub-state" ...>` 한 줄이 상태표예요. 예:

```
"uv":{"st":"live","open":true}
```

- `st`: `live`(공개 중) · `upcoming`(공개 예정) · `soon`(준비 중)
- `open`: `true`면 목록에 보임, `false`면 숨김
- `"mk":{"t":"new","d":"2026-12-16"}` 를 넣으면 New!! 표시(30일), `"t":"update"`면 Update!!(14일)

## 용량 제한

GitHub 웹 업로드는 파일 하나당 25MB, 저장소는 1GB 이내가 안전해요.
영상이 크면 압축해서 넣어 주세요.
