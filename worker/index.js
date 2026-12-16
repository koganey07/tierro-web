// Cloudflare Worker: /api/* 는 작업자 패널 저장 기능, 나머지는 정적 파일(사이트)
import { onRequestPost as check } from '../server/api/check.js';
import { onRequestPost as state } from '../server/api/state.js';

export default {
  async fetch(request, env) {
    const { pathname } = new URL(request.url);
    if (pathname === '/api/check' && request.method === 'POST') return check({ request, env });
    if (pathname === '/api/state' && request.method === 'POST') return state({ request, env });
    if (pathname.startsWith('/api/')) return new Response('Not found', { status: 404 });
    return env.ASSETS.fetch(request);
  },
};
