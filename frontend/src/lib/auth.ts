import { ACCESS_TOKEN_KEY } from "./constants";

export const getAccessToken = () => localStorage.getItem(ACCESS_TOKEN_KEY);
export const saveAccessToken = (token: string) => localStorage.setItem(ACCESS_TOKEN_KEY, token);
export const clearAccessToken = () => localStorage.removeItem(ACCESS_TOKEN_KEY);
