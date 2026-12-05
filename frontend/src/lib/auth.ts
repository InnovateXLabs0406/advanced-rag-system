// The backend currently returns a bearer token without a refresh-token/cookie
// session. Keep it in memory until the backend supports an HttpOnly session.
// This prevents an XSS bug from reading a token from localStorage.
let accessToken: string | null = null;

export const getAccessToken = () => accessToken;
export const saveAccessToken = (token: string) => { accessToken = token; };
export const clearAccessToken = () => { accessToken = null; };
