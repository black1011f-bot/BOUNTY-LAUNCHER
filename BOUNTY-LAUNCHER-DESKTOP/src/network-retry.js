export const RETRYABLE_HTTP_STATUSES = new Set([408, 425, 429, 500, 502, 503, 504]);

export function isRetryableNetworkError(error) {
  const status = Number(error?.status || error?.statusCode || 0);
  if (status) return RETRYABLE_HTTP_STATUSES.has(status);
  const message = String(error?.message || error || "");
  return /fetch failed|ECONNRESET|ECONNREFUSED|ETIMEDOUT|EAI_AGAIN|ENETUNREACH|EHOSTUNREACH|UND_ERR|socket hang up|network error|connect timeout|headers timeout|body timeout/i.test(message);
}

export function getNetworkRetryDelay(attempt) {
  const safeAttempt = Math.max(1, Math.floor(Number(attempt) || 1));
  return Math.min(8000, 1000 * (2 ** (safeAttempt - 1)));
}
