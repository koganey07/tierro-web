// 작업자 패널 서버 공통 도구 (Cloudflare Worker)
// 필요한 비밀 값(Cloudflare 프로젝트 설정 → Variables and Secrets):
//   ADMIN_PASSWORD  작업자 비밀번호
//   GITHUB_TOKEN    tierro-web 저장소 Contents 읽기/쓰기 토큰
//   GITHUB_REPO     (선택) 기본값 koganey07/tierro-web

export const STATE_RE = /<script id="pub-state" type="application\/json">([\s\S]*?)<\/script>/;
const STATE_OPEN = '<script id="pub-state" type="application/json">';

export function json(body, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' },
  });
}

async function digest(s) {
  return new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(String(s))));
}

// 비밀번호 확인. 설정이 없으면 null, 틀리면 false, 맞으면 true
export async function checkPassword(request, env) {
  if (!env.ADMIN_PASSWORD) return null;
  const given = request.headers.get('x-admin-password') || '';
  const a = await digest(given), b = await digest(env.ADMIN_PASSWORD);
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a[i] ^ b[i];
  if (diff !== 0) await new Promise((r) => setTimeout(r, 600));
  return diff === 0;
}

export function gh(env, method, path, body) {
  const repo = env.GITHUB_REPO || 'koganey07/tierro-web';
  return fetch(`https://api.github.com/repos/${repo}/${path}`, {
    method,
    headers: {
      authorization: `Bearer ${env.GITHUB_TOKEN}`,
      accept: 'application/vnd.github+json',
      'x-github-api-version': '2022-11-28',
      'user-agent': 'tierro-admin',
      ...(body ? { 'content-type': 'application/json' } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
  });
}

export function b64decode(s) {
  const bin = atob(String(s).replace(/\s/g, ''));
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return new TextDecoder().decode(bytes);
}

export function b64encode(text) {
  const bytes = new TextEncoder().encode(text);
  let bin = '';
  for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
  return btoa(bin);
}

// 비교용: 작품/단편 설정만 같은 순서로 직렬화
export function canon(text) {
  // 상태표 비교용: "_"로 시작하는 기록용 키는 빼고, 키 순서를 맞춰서 문자열로
  try {
    const o = typeof text === 'string' ? JSON.parse(text) : text;
    const norm = v => (v && typeof v === 'object' && !Array.isArray(v))
      ? Object.keys(v).filter(k => !k.startsWith('_')).sort().reduce((a, k) => (a[k] = norm(v[k]), a), {})
      : v;
    return JSON.stringify(norm(o));
  } catch (e) {
    return null;
  }
}

export function replaceState(html, stateText) {
  return html.replace(STATE_RE, () => STATE_OPEN + stateText + '</script>');
}

// "/" → index.html, "/uv/" → uv/index.html (영문 소문자·숫자·- 만 허용)
export function pageFile(page) {
  const seg = String(page || '/').replace(/^\/+|\/+$/g, '').replace(/\/index(\.html)?$/, '').replace(/^index(\.html)?$/, '');
  if (seg && !/^[a-z0-9-]+$/.test(seg)) return null;
  return { seg, path: 'public/' + (seg ? seg + '/' : '') + 'index.html' };
}
