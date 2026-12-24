import { apiRequest, setAccessToken } from "./client";
import type { RegisterPayload, TokenResponse, User } from "./types";

export async function login(email: string, password: string): Promise<void> {
  // Formulaire OAuth2 « password » : le backend pose aussi le cookie httpOnly de refresh.
  const tokens = await apiRequest<TokenResponse>("/auth/token", {
    method: "POST",
    urlencoded: { username: email, password },
    auth: false,
  });
  setAccessToken(tokens.access_token); // le refresh token reçu dans le corps n'est volontairement pas conservé
}

export const register = (payload: RegisterPayload) =>
  apiRequest<User>("/auth/register", { method: "POST", json: payload, auth: false });

export async function logout(): Promise<void> {
  try {
    await apiRequest<void>("/auth/logout", { method: "POST" });
  } finally {
    setAccessToken(null);
  }
}

export const me = () => apiRequest<User>("/users/me");
export const updateMe = (full_name: string) => apiRequest<User>("/users/me", { method: "PATCH", json: { full_name } });
export const changePassword = (current_password: string, new_password: string) =>
  apiRequest<void>("/users/me/password", { method: "POST", json: { current_password, new_password } });
export const deleteAccount = (password: string) =>
  apiRequest<void>("/users/me", { method: "DELETE", json: { password } });
