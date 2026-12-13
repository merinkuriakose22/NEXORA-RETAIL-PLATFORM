
import AsyncStorage from "@react-native-async-storage/async-storage";

const API_URL =
  process.env.EXPO_PUBLIC_API_URL || "http://127.0.0.1:8000";

const TOKEN_KEY = "nexora_auth_token";

export type AuthUser = {
  id: number;
  username: string;
  role: "customer" | "worker" | "supervisor";
};

async function authRequest(path: string, body: object) {
  const response = await fetch(`${API_URL}/api/auth/${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

  const data = await response.json();

  if (!response.ok) {
    throw new Error(data.detail || "Authentication failed");
  }

  return data;
}

export async function registerCustomer(username: string, password: string) {
  return authRequest("register", { username, password });
}

export async function login(username: string, password: string) {
  const data = await authRequest("login", { username, password });
  await AsyncStorage.setItem(TOKEN_KEY, data.access_token);
  return data.user as AuthUser;
}

export async function restoreSession(): Promise<AuthUser | null> {
  const token = await AsyncStorage.getItem(TOKEN_KEY);
  if (!token) return null;

  try {
    const response = await fetch(`${API_URL}/api/auth/me`, {
      headers: { Authorization: `Bearer ${token}` },
    });

    if (!response.ok) {
      await AsyncStorage.removeItem(TOKEN_KEY);
      return null;
    }

    const data = await response.json();
    return data.user as AuthUser;
  } catch {
    return null;
  }
}

export async function logout() {
  const token = await AsyncStorage.getItem(TOKEN_KEY);

  try {
    if (token) {
      await fetch(`${API_URL}/api/auth/logout`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
      });
    }
  } finally {
    await AsyncStorage.removeItem(TOKEN_KEY);
  }
}
