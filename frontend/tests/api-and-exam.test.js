import assert from 'node:assert/strict';
import test from 'node:test';
import { requestJson } from '../src/api-response.js';

const msg = {
  networkError: 'Network unavailable',
  timeoutError: 'Timed out',
  busyError: 'Busy',
  invalidError: 'Invalid input',
};

test('HTTP 408 timeout and 429 rate-limit preserve answers via clear error', async () => {
  const origFetch = globalThis.fetch;
  try {
    globalThis.fetch = async () => new Response('timeout', { status: 408 });
    await assert.rejects(() => requestJson('/api/exam/submit', {}, msg), /Timed out/);

    globalThis.fetch = async () => new Response('busy', { status: 429 });
    await assert.rejects(() => requestJson('/api/exam/submit', {}, msg), /Busy/);
  } finally {
    globalThis.fetch = origFetch;
  }
});
