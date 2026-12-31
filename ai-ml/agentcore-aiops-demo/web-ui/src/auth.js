// Cognito sign-in (SRP) and session handling. Tokens are stored by amazon-cognito-identity-js in localStorage.
import { CognitoUserPool, CognitoUser, AuthenticationDetails } from "amazon-cognito-identity-js";
import { getConfig } from "./config";

let pool = null;
const listeners = new Set();
let generation = 0; // incremented on sign-out; refreshes started earlier are discarded

function getPool() {
  if (!pool) {
    const { userPoolId, userPoolClientId } = getConfig();
    pool = new CognitoUserPool({ UserPoolId: userPoolId, ClientId: userPoolClientId });
  }
  return pool;
}

export function onAuthChange(fn) { listeners.add(fn); return () => listeners.delete(fn); }
function notify() { listeners.forEach(fn => fn()); }

// Errors that mean the session is gone (vs. network errors or throttling, which should not log the user out).
function isAuthError(err) {
  return err?.code === "NotAuthorizedException" || /authenticate|refresh token|ID Token/i.test(err?.message || "");
}

// Returns a valid session (refreshing with the refresh token if the ID token expired), or null if signed out.
// Throws on transient errors so callers can show an error without discarding the session.
function currentSession() {
  const user = getPool().getCurrentUser();
  if (!user) return Promise.resolve(null);
  const gen = generation;
  return new Promise((resolve, reject) => {
    user.getSession((err, session) => {
      if (gen !== generation) { user.signOut(); resolve(null); return; } // signed out meanwhile
      if (err) { isAuthError(err) ? resolve(null) : reject(err); return; }
      resolve(session?.isValid() ? session : null);
    });
  });
}

export async function getIdToken() {
  const s = await currentSession();
  return s ? s.getIdToken().getJwtToken() : null;
}

export async function getUserInfo() {
  const s = await currentSession().catch(() => null);
  if (!s) return null;
  const p = s.getIdToken().decodePayload();
  return { email: p.email || p["cognito:username"], groups: p["cognito:groups"] || [] };
}

// Resolves { status: "OK" } or { status: "NEW_PASSWORD_REQUIRED", complete(newPassword) }.
export function signIn(email, password) {
  const user = new CognitoUser({ Username: email, Pool: getPool() });
  const details = new AuthenticationDetails({ Username: email, Password: password });
  return new Promise((resolve, reject) => {
    const callbacks = {
      onSuccess: () => { notify(); resolve({ status: "OK" }); },
      onFailure: (err) => reject(err),
      newPasswordRequired: () => {
        resolve({
          status: "NEW_PASSWORD_REQUIRED",
          complete: (newPassword) => new Promise((res, rej) => {
            user.completeNewPasswordChallenge(newPassword, {}, {
              onSuccess: () => { notify(); res({ status: "OK" }); },
              onFailure: rej,
            });
          }),
        });
      },
    };
    user.authenticateUser(details, callbacks);
  });
}

// Clears local tokens immediately and asks Cognito to revoke the refresh token (best effort).
// ID tokens already issued stay valid until they expire (1 hour).
export function signOut() {
  generation++;
  const user = getPool().getCurrentUser();
  if (!user) { notify(); return; }
  user.getSession((err) => {
    if (!err) {
      try { user.revokeTokens(() => {}); } catch { /* best effort */ }
    }
    user.signOut(); // local clear
  });
  user.signOut();
  notify();
}
