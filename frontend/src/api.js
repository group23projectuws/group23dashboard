import { reactive } from 'vue'

// Session lives in localStorage so a refresh keeps you signed in.
const read = () => {
  try { return JSON.parse(localStorage.getItem('g23-session')) || {} } catch { return {} }
}
export const session = reactive(read())

function save(s) {
  Object.assign(session, { token: null, role: null, email: null }, s)
  try { localStorage.setItem('g23-session', JSON.stringify({ token: session.token, role: session.role, email: session.email })) } catch {}
}
export const signOut = () => save({})
// Keep the stored role in step when an admin changes their own role.
export const updateRole = (role) => save({ token: session.token, role, email: session.email })

async function request(path, { method = 'GET', body, form, raw } = {}) {
  const headers = {}
  if (session.token) headers.Authorization = `Bearer ${session.token}`
  let payload
  if (form) payload = new URLSearchParams(form)
  else if (body instanceof FormData) payload = body
  else if (body) { headers['Content-Type'] = 'application/json'; payload = JSON.stringify(body) }
  const res = await fetch(`/api${path}`, { method, headers, body: payload })
  if (res.status === 401 && session.token) { signOut(); location.hash = '#/login' }
  if (!res.ok) {
    let detail = res.statusText
    try {
      const d = (await res.json()).detail
      detail = typeof d === 'string' ? d : (d || []).map((e) => e.msg).join('; ') || detail
    } catch {}
    const err = new Error(detail)
    err.status = res.status
    throw err
  }
  return raw ? res : res.json()
}

export const get = (path, params = {}) => {
  const q = new URLSearchParams(Object.entries(params).filter(([, v]) => v !== '' && v != null)).toString()
  return request(q ? `${path}?${q}` : path)
}
export const post = (path, body) => request(path, { method: 'POST', body })
export const put = (path, body) => request(path, { method: 'PUT', body })
export const del = (path) => request(path, { method: 'DELETE', raw: true })

export async function login(email, password) {
  const r = await request('/auth/login', { method: 'POST', form: { username: email, password } })
  save({ token: r.access_token, role: r.role, email })
}
export async function register(email, password) {
  await post('/auth/register', { email, password })
  await login(email, password)
}

export async function download(path, params, filename) {
  const q = new URLSearchParams(Object.entries(params).filter(([, v]) => v)).toString()
  const res = await request(q ? `${path}?${q}` : path, { raw: true })
  const url = URL.createObjectURL(await res.blob())
  const a = Object.assign(document.createElement('a'), { href: url, download: filename })
  a.click()
  URL.revokeObjectURL(url)
}

export const SECTORS = ['road', 'school', 'water', 'health', 'energy', 'bridge']
export const REGIONS = [
  'Greater Accra', 'Ashanti', 'Western', 'Western North', 'Central', 'Eastern', 'Volta', 'Oti',
  'Northern', 'Savannah', 'North East', 'Upper East', 'Upper West', 'Bono', 'Bono East', 'Ahafo',
]
export const STATUSES = ['planned', 'active', 'completed', 'cancelled']

export const pct = (v, d = 1) => (v == null ? 'n/a' : `${(v * 100).toFixed(d)}%`)
export const money = (v) => (v == null ? 'n/a' : `GH₵ ${Number(v).toLocaleString('en-GB', { maximumFractionDigits: 0 })}`)
export const compact = (v) => (v == null ? 'n/a' : `GH₵ ${Intl.NumberFormat('en-GB', { notation: 'compact', maximumFractionDigits: 1 }).format(v)}`)
