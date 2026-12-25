import { api } from './client';

export type User = { id: number; email: string };
export type AuthResponse = { access_token: string; token_type: 'bearer'; user: User; dev_otp?: string };

export function login(email: string, password: string, tenantSlug = 'deccan-estates') {
  return api<AuthResponse>('/v1/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email, password, tenant_slug: tenantSlug }),
  });
}

export function register(
  tenantName: string,
  tenantSlug: string,
  fullName: string,
  email: string,
  password: string,
) {
  // Enforce minimum 12-character password
  if (password.length < 12) {
    throw new Error('Password must be at least 12 characters');
  }
  return api<AuthResponse>('/v1/auth/register', {
    method: 'POST',
    body: JSON.stringify({ tenant_name: tenantName, tenant_slug: tenantSlug, full_name: fullName, email, password }),
  });
}

export function me(token: string) {
  return api<{ user: User }>('/auth/me', { headers: { Authorization: `Bearer ${token}` } });
}