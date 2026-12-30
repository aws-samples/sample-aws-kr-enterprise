// WebSocket $connect authorizer: verifies a Cognito ID token passed as the `token` query parameter.
// Uses only Node.js built-ins (no bundling). Do not log the event: it contains the token.
import { createPublicKey, verify } from "node:crypto";

const REGION = process.env.AWS_REGION;
const USER_POOL_ID = process.env.USER_POOL_ID;
const CLIENT_ID = process.env.USER_POOL_CLIENT_ID;
const ISSUER = `https://cognito-idp.${REGION}.amazonaws.com/${USER_POOL_ID}`;
const CLOCK_SKEW_SECONDS = 60;

let jwksCache = null; // { keys: Map<kid, KeyObject>, fetchedAt }
const JWKS_TTL_MS = 60 * 60 * 1000;
const UNKNOWN_KID_REFETCH_MS = 5 * 60 * 1000; // limits refetches triggered by forged kids

export async function getKey(kid, fetchJwks = defaultFetchJwks) {
  const now = Date.now();
  const age = jwksCache ? now - jwksCache.fetchedAt : Infinity;
  if (age > JWKS_TTL_MS || (!jwksCache.keys.has(kid) && age > UNKNOWN_KID_REFETCH_MS)) {
    const jwks = await fetchJwks();
    const keys = new Map();
    for (const jwk of jwks.keys || []) {
      if (jwk.kty === "RSA" && jwk.kid) keys.set(jwk.kid, createPublicKey({ key: jwk, format: "jwk" }));
    }
    jwksCache = { keys, fetchedAt: now };
  }
  return jwksCache.keys.get(kid);
}

async function defaultFetchJwks() {
  const res = await fetch(`${ISSUER}/.well-known/jwks.json`);
  if (!res.ok) throw new Error(`JWKS fetch failed: ${res.status}`);
  return res.json();
}

function decodePart(part) {
  return JSON.parse(Buffer.from(part, "base64url").toString("utf8"));
}

// Returns the verified claims, or throws.
export async function verifyIdToken(token, { issuer = ISSUER, clientId = CLIENT_ID, fetchJwks, nowSeconds } = {}) {
  if (typeof token !== "string" || token.length > 8192) throw new Error("bad token");
  const parts = token.split(".");
  if (parts.length !== 3) throw new Error("bad token");
  const header = decodePart(parts[0]);
  if (header.alg !== "RS256" || !header.kid) throw new Error("bad alg");
  const key = await getKey(header.kid, fetchJwks);
  if (!key) throw new Error("unknown kid");
  const ok = verify("RSA-SHA256", Buffer.from(`${parts[0]}.${parts[1]}`), key, Buffer.from(parts[2], "base64url"));
  if (!ok) throw new Error("bad signature");
  const claims = decodePart(parts[1]);
  const now = nowSeconds ?? Math.floor(Date.now() / 1000);
  if (claims.iss !== issuer) throw new Error("bad iss");
  if (claims.token_use !== "id") throw new Error("bad token_use");
  if (claims.aud !== clientId) throw new Error("bad aud");
  if (typeof claims.exp !== "number" || claims.exp + CLOCK_SKEW_SECONDS < now) throw new Error("expired");
  return claims;
}

export const handler = async (event) => {
  const token = event?.queryStringParameters?.token;
  let claims;
  try {
    claims = await verifyIdToken(token);
  } catch (e) {
    console.log(`WS connect rejected: ${e.message}`);
    throw new Error("Unauthorized"); // API Gateway returns 401
  }
  const groups = claims["cognito:groups"] || [];
  return {
    principalId: claims.sub,
    policyDocument: {
      Version: "2012-10-17",
      Statement: [{ Action: "execute-api:Invoke", Effect: "Allow", Resource: event.methodArn }],
    },
    context: { sub: claims.sub, email: claims.email || "", groups: Array.isArray(groups) ? groups.join(",") : String(groups) },
  };
};

// Test hook
export function _resetCache() { jwksCache = null; }
