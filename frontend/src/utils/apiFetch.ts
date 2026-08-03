const REFRESH_URL = '/api/users/refresh';
const LOGIN_PATH = '/auth';

type ApiFetchInit = Omit<RequestInit, 'body'> & {
  body?: BodyInit | Record<string, unknown> | unknown[] | null;
};

let refreshPromise: Promise<boolean> | null = null;

function getAccessToken(): string | null {
  return localStorage.getItem('access_token');
}

function clearSessionAndRedirect(): void {
  localStorage.removeItem('access_token');
  localStorage.removeItem('user_data');
  window.location.href = LOGIN_PATH;
}

function buildInit(init: ApiFetchInit, token: string | null): RequestInit {
  const headers = new Headers(init.headers);
  let body = init.body as BodyInit | null | undefined;

  const isPlainBody = init.body != null && typeof init.body === 'object' && !(init.body instanceof FormData);
  if (isPlainBody) {
    body = JSON.stringify(init.body);
    if (!headers.has('Content-Type')) {
      headers.set('Content-Type', 'application/json');
    }
  }

  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }

  return { ...init, body, headers, credentials: 'include' };
}

async function refreshAccessToken(): Promise<boolean> {
  if (!refreshPromise) {
    refreshPromise = fetch(REFRESH_URL, { method: 'POST', credentials: 'include' })
      .then(async (res) => {
        if (!res.ok) return false;
        const data = await res.json();
        localStorage.setItem('access_token', data.access_token);
        return true;
      })
      .catch(() => false)
      .finally(() => {
        refreshPromise = null;
      });
  }
  return refreshPromise;
}

export async function apiFetch(input: string, init: ApiFetchInit = {}): Promise<Response> {
  const token = getAccessToken();
  const response = await fetch(input, buildInit(init, token));

  if (response.status !== 401 || !token) {
    return response;
  }

  const refreshed = await refreshAccessToken();
  if (!refreshed) {
    clearSessionAndRedirect();
    return response;
  }

  return fetch(input, buildInit(init, getAccessToken()));
}