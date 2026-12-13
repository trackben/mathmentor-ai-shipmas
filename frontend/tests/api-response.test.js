import test from 'node:test';
import assert from 'node:assert/strict';
import { readResponse, requestJson } from '../src/api-response.js';

const messages = { networkError: 'unavailable', timeoutError: 'timeout', busyError: 'busy', invalidError: 'invalid' };
test('HTTP errors and HTML responses return safe messages', async () => {
  for (const [status, expected] of [[404, 'unavailable'], [408, 'timeout'], [429, 'busy'], [502, 'unavailable'], [503, 'busy'], [422, 'invalid']]) {
    await assert.rejects(readResponse(new Response('<html>', {status}), messages), {message: expected});
  }
  await assert.rejects(readResponse(new Response('<html>', {status: 200, headers: {'content-type': 'text/html'}}), messages), {message: 'unavailable'});
  await assert.rejects(readResponse(new Response('{', {headers: {'content-type': 'application/json'}}), messages), {message: 'unavailable'});
  assert.deepEqual(await readResponse(Response.json({verdict: 'incorrect'}), messages), {verdict: 'incorrect'});
});
test('network failure is localized safely', async () => {
  const original = globalThis.fetch;
  globalThis.fetch = async () => { throw new TypeError('private transport detail'); };
  try { await assert.rejects(requestJson('/api', {}, messages), {message: 'unavailable'}); }
  finally { globalThis.fetch = original; }
});
