// Cloudflare Worker: /api/* 는 작업자 패널 저장 기능, 나머지는 정적 파일(사이트)
import { onRequestPost as check } from '../server/api/check.js';
import { onRequestPost as state } from '../server/api/state.js';

export default {
  async fetch(request, env) {
    const { pathname } = new URL(request.url);
    if (pathname === '/api/check' && request.method === 'POST') return check({ request, env });
    if (pathname === '/api/state' && request.method === 'POST') return state({ request, env });
    if (pathname === '/api/status') {
      // 비밀 값이 들어 있는지만 알려 줌 (값은 절대 보여 주지 않음)
      return Response.json({ ADMIN_PASSWORD: !!env.ADMIN_PASSWORD, GITHUB_TOKEN: !!env.GITHUB_TOKEN }, { headers: { 'cache-control': 'no-store' } });
    }
    if (pathname.startsWith('/api/')) return new Response('Not found', { status: 404 });
    return env.ASSETS.fetch(request);
  },
};
