import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import {
  clearStoredTokens,
  getStoredTokens,
  onSessionInvalid,
  setStoredTokens,
} from "../api/client";
import { authApi, userApi } from "../api/services";
import type {
  LoginPayload,
  RegisterPayload,
  UserResponse,
} from "../types/api";

interface AuthContextValue {
  user: UserResponse | null;
  accessToken: string | null;
  isLoading: boolean;
  login: (payload: LoginPayload) => Promise<UserResponse>;
  register: (payload: RegisterPayload) => Promise<UserResponse>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<UserResponse | null>;
  refreshSessionTokens: () => Promise<void>;
  setUser: (user: UserResponse | null) => void;
  clearSessionLocally: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<UserResponse | null>(null);
  const [accessToken, setAccessToken] = useState<string | null>(
    () => getStoredTokens().accessToken,
  );
  const [isLoading, setIsLoading] = useState<boolean>(true);

  const clearSessionLocally = useCallback(() => {
    clearStoredTokens();
    setAccessToken(null);
    setUser(null);
  }, []);

  const refreshUser = useCallback(async (): Promise<UserResponse | null> => {
    const { accessToken: token, refreshToken } = getStoredTokens();
    if (!token && !refreshToken) {
      setAccessToken(null);
      setUser(null);
      return null;
    }
    try {
      const me = await userApi.getMe();
      setAccessToken(getStoredTokens().accessToken);
      setUser(me);
      return me;
    } catch {
      clearSessionLocally();
      return null;
    }
  }, [clearSessionLocally]);

  useEffect(() => {
    let active = true;
    (async () => {
      await refreshUser();
      if (active) {
        setIsLoading(false);
      }
    })();

    const unsubscribe = onSessionInvalid(() => {
      setAccessToken(null);
      setUser(null);
    });

    const handleStorage = (event: StorageEvent) => {
      if (
        event.key === "eventdesk_access_token" ||
        event.key === "eventdesk_refresh_token"
      ) {
        const next = getStoredTokens().accessToken;
        setAccessToken(next);
        if (!next) {
          setUser(null);
        }
      }
    };
    window.addEventListener("storage", handleStorage);

    return () => {
      active = false;
      unsubscribe();
      window.removeEventListener("storage", handleStorage);
    };
  }, [refreshUser]);

  const login = useCallback(async (payload: LoginPayload) => {
    const tokens = await authApi.login(payload);
    setStoredTokens(tokens);
    setAccessToken(tokens.access_token);
    const me = await userApi.getMe();
    setUser(me);
    return me;
  }, []);

  const register = useCallback(async (payload: RegisterPayload) => {
    return authApi.register(payload);
  }, []);

  const refreshSessionTokens = useCallback(async () => {
    const { refreshToken } = getStoredTokens();
    if (!refreshToken) {
      throw new Error("No refresh token available");
    }
    const tokens = await authApi.refresh(refreshToken);
    setStoredTokens(tokens);
    setAccessToken(tokens.access_token);
    const me = await userApi.getMe();
    setUser(me);
  }, []);

  const logout = useCallback(async () => {
    const { refreshToken } = getStoredTokens();
    try {
      if (refreshToken) {
        await authApi.logout(refreshToken);
      }
    } catch {
      // Clear local session regardless of server logout failure
    } finally {
      clearSessionLocally();
    }
  }, [clearSessionLocally]);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      accessToken,
      isLoading,
      login,
      register,
      logout,
      refreshUser,
      refreshSessionTokens,
      setUser,
      clearSessionLocally,
    }),
    [
      user,
      accessToken,
      isLoading,
      login,
      register,
      logout,
      refreshUser,
      refreshSessionTokens,
      clearSessionLocally,
    ],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used within AuthProvider");
  }
  return ctx;
}
