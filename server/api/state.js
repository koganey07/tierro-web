import { STATE_RE, b64decode, b64encode, canon, checkPassword, gh, json, pageFile, replaceState } from '../_lib.js';

// POST /api/state : 작업자 패널의 공개 설정을 GitHub 저장소에 저장
// body: { page: "/", base: "<처음 불러온 상태표>", state: { … 페이지마다 다른 공개 설정 … } }
export async function onRequestPost({ request, env }) {
  const ok = await checkPassword(request, env);
  if (ok === null || !env.GITHUB_TOKEN) return json({ error: 'not_configured' }, 503);
  if (!ok) return json({ error: 'wrong_password' }, 401);

  let body;
  try { body = await request.json(); } catch (e) { return json({ error: 'bad_request' }, 400); }
  const target = pageFile(body.page);
  const st = body.state;
  if (!target || !st || typeof st !== 'object' || Array.isArray(st)) return json({ error: 'bad_request' }, 400);

  const res = await gh(env, 'GET', `contents/${target.path}?ref=main`);
  if (res.status === 404) return json({ error: 'no_page' }, 404);
  if (!res.ok) return json({ error: 'github_read', status: res.status }, 502);
  const file = await res.json();
  const html = b64decode(file.content);
  const m = html.match(STATE_RE);
  if (!m) return json({ error: 'template' }, 500);

  // 페이지를 연 뒤 다른 곳(아티팩트 반영, 다른 창)에서 먼저 바뀌었으면 덮어쓰지 않음
  if (body.base != null && canon(m[1]) !== canon(body.base)) return json({ error: 'conflict' }, 409);

  const out = {};
  for (const k of Object.keys(st)) if (!k.startsWith('_')) out[k] = st[k];
  out._t = new Date().toISOString();
  out._by = 'web';
  const text = JSON.stringify(out).replace(/</g, '\\u003c');
  const put = await gh(env, 'PUT', `contents/${target.path}`, {
    message: `작업자 패널: ${target.seg || '스튜디오 홈'} 공개 설정 변경`,
    content: b64encode(replaceState(html, text)),
    sha: file.sha,
    branch: 'main',
  });
  if (put.status === 409 || put.status === 422) return json({ error: 'conflict' }, 409);
  if (!put.ok) return json({ error: 'github_write', status: put.status }, 502);
  return json({ ok: true, state: canon(out) });
}
