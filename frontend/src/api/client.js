const API_BASE = import.meta.env.VITE_API_BASE_URL || "";

async function request(path, { method = "GET", token = "", body = null } = {}) {
  const headers = {
    "Content-Type": "application/json",
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE}${path}`, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
  });

  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok) {
    const message = data?.detail || `Request failed with HTTP ${response.status}`;
    throw new Error(message);
  }
  return data;
}

export function checkHealth() {
  return request("/health");
}

export function verifyAuthToken(token) {
  return request("/auth/verify", { token });
}

export function runTranslate(token, payload) {
  return request("/translate", { method: "POST", token, body: payload });
}

export function runCoach(token, payload) {
  return request("/coach", { method: "POST", token, body: payload });
}

export function runAssistant(token, payload) {
  return request("/assistant", { method: "POST", token, body: payload });
}

export function runExplain(token, payload) {
  return request("/explain", { method: "POST", token, body: payload });
}

export function runDiagnose(token, payload) {
  return request("/diagnose", { method: "POST", token, body: payload });
}

export function runOptimize(token, payload) {
  return request("/optimize", { method: "POST", token, body: payload });
}

export function runLevelUp(token, payload) {
  return request("/levelup", { method: "POST", token, body: payload });
}
