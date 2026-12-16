import { checkPassword, json } from '../_lib.js';

// POST /api/check : 작업자 비밀번호 확인
export async function onRequestPost({ request, env }) {
  const ok = await checkPassword(request, env);
  if (ok === null) return json({ error: 'not_configured' }, 503);
  return ok ? json({ ok: true }) : json({ error: 'wrong_password' }, 401);
}
