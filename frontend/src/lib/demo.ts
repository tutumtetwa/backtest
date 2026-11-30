import apiClient from '../api/client'
import { useAuthStore } from '../store/authStore'

export const DEMO = { email: 'demo@alphatest.com', password: 'demo1234' }

/** Sign in with the public demo account. Throws with a readable message on failure. */
export async function signInDemo() {
  const res = await apiClient.post('/auth/login', DEMO)
  useAuthStore.getState().login(res.data.user, res.data.access_token)
}

export function errorMessage(err: any, fallback: string) {
  const detail = err?.response?.data?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail) && detail[0]?.msg) return detail[0].msg
  if (err?.code === 'ERR_NETWORK') return 'Could not reach the server. Check your connection and try again.'
  return fallback
}
