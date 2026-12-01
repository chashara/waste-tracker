import { useSyncExternalStore } from "react";

const KEY = "waste-tracker:token";
const listeners = new Set();

// Tokens look like "<expiry in seconds>.<signature>"
function isExpired(value) {
  const expires = Number(String(value).split(".")[0]);
  return !expires || expires * 1000 < Date.now();
}

function load() {
  try {
    const stored = localStorage.getItem(KEY) || "";
    return stored && !isExpired(stored) ? stored : "";
  } catch {
    return "";
  }
}

let token = load();

export const getToken = () => token;

export function setToken(value) {
  token = value || "";
  try {
    if (token) localStorage.setItem(KEY, token);
    else localStorage.removeItem(KEY);
  } catch {
    // Private mode: the login simply lasts until the page is closed
  }
  listeners.forEach((listener) => listener());
}

function subscribe(listener) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

// React hook: true while an admin is logged in, and re-renders when that changes
export function useLoggedIn() {
  return useSyncExternalStore(subscribe, () => Boolean(token));
}