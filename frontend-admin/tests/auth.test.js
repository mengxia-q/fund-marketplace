import { describe, it, expect, beforeEach } from 'vitest'
import { saveLogin, can, isSupportStaff, isAdminStaff, roleLabel, setSession } from '../src/lib/auth'

const tokenWith = (authorities) => {
  const b64 = (o) => btoa(JSON.stringify(o)).replace(/=+$/, '')
  return `${b64({ alg: 'HS256' })}.${b64({ sub: 'x', authorities })}.sig`
}

describe('staff permissions come from the token', () => {
  beforeEach(() => setSession(null))

  it('support agent: support workspace only', () => {
    saveLogin({ accessToken: tokenWith(['ROLE_SUPPORT', 'support:chat']), refreshToken: 'r', username: 'support1' })
    expect(isSupportStaff()).toBe(true)
    expect(isAdminStaff()).toBe(false)
    expect(can('rag:approve')).toBe(false)
    expect(roleLabel()).toBe('Support agent')
  })

  it('compliance reviewer: knowledge base with approval, no support inbox', () => {
    saveLogin({ accessToken: tokenWith(['ROLE_COMPLIANCE', 'rag:view', 'rag:search', 'rag:approve']), refreshToken: 'r', username: 'compliance1' })
    expect(isAdminStaff()).toBe(true)
    expect(can('rag:approve')).toBe(true)
    expect(can('rag:upload')).toBe(false)
    expect(isSupportStaff()).toBe(false)
  })

  it('no session: nothing', () => {
    expect(isAdminStaff()).toBe(false)
    expect(isSupportStaff()).toBe(false)
  })
})
