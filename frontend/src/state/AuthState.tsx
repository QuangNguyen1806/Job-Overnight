
import {
  createContext,
  useContext,
  useState,
  useEffect,
  useCallback,
  useRef,
  type ReactNode,
} from 'react'

import {
  loginUser,
  registerUser,
  type User,
  type LoginRequest,
  type RegisterRequest,
  type AuthResponse,
} from '../api/auth'

import { setAccessToken } from '../api/client'

type AuthContextValue = {
  user: User | null
  isAuthenticated: boolean
  login: (data: LoginRequest) => Promise<void>
  register: (data: RegisterRequest) => Promise<void>
  logout: () => void
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({
  children,
}: {
  children: ReactNode
}) {
  const [user, setUser] = useState<User | null>(null)

  const expirationTimer = useRef<
    ReturnType<typeof setTimeout> | undefined
  >(undefined)

  const logout = useCallback(() => {
    clearTimeout(expirationTimer.current)
    setAccessToken(null)
    setUser(null)
  }, [])

  function saveSession(response: AuthResponse) {
    // Read expiration for the UI timer only.
    // The backend verifies the JWT signature.
    const payload = response.access_token
      .split('.')[1]
      .replace(/-/g, '+')
      .replace(/_/g, '/')

    const { exp } = JSON.parse(atob(payload))
    const remaining = exp * 1000 - Date.now()

    if (!Number.isFinite(remaining) || remaining <= 0) {
      throw new Error('Invalid or expired session.')
    }

    clearTimeout(expirationTimer.current)

    setAccessToken(response.access_token)
    setUser(response.user)

    expirationTimer.current = setTimeout(
      logout,
      Math.min(remaining, 2147483647)
    )
  }

  async function login(data: LoginRequest) {
    const response = await loginUser(data)
    saveSession(response)
  }

  async function register(data: RegisterRequest) {
    const response = await registerUser(data)
    saveSession(response)
  }

  useEffect(() => {
    window.addEventListener('auth:expired', logout)

    return () => {
      window.removeEventListener('auth:expired', logout)
      clearTimeout(expirationTimer.current)
    }
  }, [logout])

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated: user !== null,
        login,
        register,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const context = useContext(AuthContext)

  if (!context) {
    throw new Error(
      'useAuth must be used inside AuthProvider'
    )
  }

  return context
}
