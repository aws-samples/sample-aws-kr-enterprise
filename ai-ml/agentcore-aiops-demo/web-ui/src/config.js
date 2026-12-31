// Runtime configuration. CDK writes /config.json at deploy time (Cognito IDs are not known at build time).
// For local development, REACT_APP_* environment variables can be used instead.
let config = null;

export async function loadConfig() {
  if (config) return config;
  let fromFile = {};
  try {
    const res = await fetch("/config.json", { cache: "no-store" });
    const ct = res.headers.get("content-type") || "";
    // CloudFront serves index.html for missing files, so check the content type.
    if (res.ok && ct.includes("json")) fromFile = await res.json();
  } catch {
    // fall through to environment variables
  }
  config = {
    region: fromFile.region || process.env.REACT_APP_REGION || "",
    userPoolId: fromFile.userPoolId || process.env.REACT_APP_USER_POOL_ID || "",
    userPoolClientId: fromFile.userPoolClientId || process.env.REACT_APP_USER_POOL_CLIENT_ID || "",
    wsUrl: fromFile.wsUrl || process.env.REACT_APP_WS_URL || "",
  };
  if (!config.userPoolId || !config.userPoolClientId) {
    throw new Error("인증 설정(config.json)을 불러오지 못했습니다.");
  }
  return config;
}

export function getConfig() {
  if (!config) throw new Error("config not loaded");
  return config;
}
