export async function readResponse(response, messages) {
  if (!response.ok) {
    if (response.status === 408) throw new Error(messages.timeoutError);
    if (response.status === 429 || response.status === 503) throw new Error(messages.busyError);
    if (response.status === 400 || response.status === 422) throw new Error(messages.invalidError);
    throw new Error(messages.networkError);
  }
  if (!response.headers.get('content-type')?.toLowerCase().includes('application/json')) throw new Error(messages.networkError);
  try { return await response.json(); } catch { throw new Error(messages.networkError); }
}

export async function requestJson(url, options, messages) {
  let response;
  try { response = await fetch(url, options); } catch { throw new Error(messages.networkError); }
  return readResponse(response, messages);
}
