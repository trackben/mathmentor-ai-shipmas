export function requestJson(url: string, options: RequestInit, messages: { networkError: string; timeoutError: string; busyError: string; invalidError: string }): Promise<any>;
