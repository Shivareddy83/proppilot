import { api } from './client';

export type User = { id: number; email: string };
export type AuthResponse = { access_token: string; token_type: 'bearer'; user: User };

export function requestOtp(email: string) {
  return api<{ message: string; expires_in_seconds: number; demo_otp?: string; demo_only?: boolean }>('/auth/signup/request-otp', {
    method: 'POST', body: JSON.stringify({ email }),
  });
}

export function verifyOtp(email: string, otp: string) {
  return api<{ message: string; verification_token: string; expires_in_seconds: number }>('/auth/signup/verify-otp', {
    method: 'POST', body: JSON.stringify({ email, otp }),
  });
}

export function completeSignup(email: string, verification_token: string, password: string) {
  return api<AuthResponse>('/auth/signup', {
    method: 'POST', body: JSON.stringify({ email, verification_token, password }),
  });
}

export function login(email: string, password: string) {
  return api<AuthResponse>('/auth/login', {
    method: 'POST', body: JSON.stringify({ email, password }),
  });
}

export function me(token: string) {
  return api<{ user: User }>('/auth/me', { headers: { Authorization: `Bearer ${token}` } });
}
