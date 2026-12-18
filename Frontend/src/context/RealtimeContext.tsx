import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { getEventSocketUrl, getNotificationsSocketUrl } from "../api/client";
import { notificationApi } from "../api/services";
import { useAuth } from "./AuthContext";
import { useToast } from "./ToastContext";

export type SocketStatus = "connected" | "connecting" | "disconnected";

interface RealtimeContextValue {
  notificationsStatus: SocketStatus;
  unreadCount: number;
  notificationTick: number;
  refreshUnreadCount: () => Promise<void>;
}

const RealtimeContext = createContext<RealtimeContextValue | null>(null);

export function RealtimeProvider({ children }: { children: ReactNode }) {
  const { user, accessToken } = useAuth();
  const { pushToast } = useToast();
  const [notificationsStatus, setNotificationsStatus] =
    useState<SocketStatus>("disconnected");
  const [unreadCount, setUnreadCount] = useState(0);
  const [notificationTick, setNotificationTick] = useState(0);
  const reconnectTimerRef = useRef<number | null>(null);

  const refreshUnreadCount = useCallback(async () => {
    if (!user) {
      setUnreadCount(0);
      return;
    }
    try {
      const res = await notificationApi.listMine({
        page: 1,
        page_size: 1,
        is_read: false,
      });
      setUnreadCount(res.total);
    } catch {
      // Ignore background count fetch errors
    }
  }, [user]);

  useEffect(() => {
    void refreshUnreadCount();
  }, [refreshUnreadCount]);

  useEffect(() => {
    if (!user || !accessToken) {
      setNotificationsStatus("disconnected");
      return;
    }

    let disposed = false;
    let socket: WebSocket | null = null;

    const connect = () => {
      if (disposed) return;
      setNotificationsStatus("connecting");
      socket = new WebSocket(getNotificationsSocketUrl());

      socket.onopen = () => {
        if (!disposed && socket) {
          socket.send(JSON.stringify({ type: "auth", token: accessToken }));
        }
      };

      socket.onmessage = (event) => {
        try {
          const payload = JSON.parse(event.data) as {
            type?: string;
            message?: string;
          };
          if (payload.type === "auth_ok") {
            setNotificationsStatus("connected");
            return;
          }
          if (payload.type === "notification" && payload.message) {
            pushToast({
              title: "New notification",
              description: payload.message,
              tone: "info",
            });
            setUnreadCount((c) => c + 1);
            setNotificationTick((t) => t + 1);
          }
        } catch {
          // Ignore malformed frame
        }
      };

      socket.onclose = (event) => {
        if (disposed) return;
        setNotificationsStatus("disconnected");
        if (event.code !== 1008) {
          reconnectTimerRef.current = window.setTimeout(connect, 4000);
        }
      };

      socket.onerror = () => {
        socket?.close();
      };
    };

    connect();

    return () => {
      disposed = true;
      if (reconnectTimerRef.current !== null) {
        window.clearTimeout(reconnectTimerRef.current);
        reconnectTimerRef.current = null;
      }
      if (socket && socket.readyState <= WebSocket.OPEN) {
        socket.close();
      }
    };
  }, [user, accessToken, pushToast]);

  const value = useMemo<RealtimeContextValue>(
    () => ({
      notificationsStatus,
      unreadCount,
      notificationTick,
      refreshUnreadCount,
    }),
    [notificationsStatus, unreadCount, notificationTick, refreshUnreadCount],
  );

  return (
    <RealtimeContext.Provider value={value}>
      {children}
    </RealtimeContext.Provider>
  );
}

export function useRealtime() {
  const ctx = useContext(RealtimeContext);
  if (!ctx) {
    throw new Error("useRealtime must be used within RealtimeProvider");
  }
  return ctx;
}

export function useEventTicketSocket(eventId: string | undefined, enabled: boolean) {
  const [remainingTickets, setRemainingTickets] = useState<number | null>(null);
  const [socketStatus, setSocketStatus] = useState<SocketStatus>("disconnected");

  useEffect(() => {
    if (!eventId || !enabled) {
      setSocketStatus("disconnected");
      return;
    }

    let disposed = false;
    let socket: WebSocket | null = null;
    let retryTimer: number | null = null;

    const connect = () => {
      if (disposed) return;
      setSocketStatus("connecting");
      socket = new WebSocket(getEventSocketUrl(eventId));

      socket.onopen = () => {
        if (!disposed) {
          setSocketStatus("connected");
        }
      };

      socket.onmessage = (event) => {
        try {
          const payload = JSON.parse(event.data) as {
            type?: string;
            remaining_tickets?: number;
          };
          if (
            payload.type === "ticket_availability" &&
            typeof payload.remaining_tickets === "number"
          ) {
            setRemainingTickets(payload.remaining_tickets);
          }
        } catch {
          // Ignore malformed frame
        }
      };

      socket.onclose = (ev) => {
        if (disposed) return;
        setSocketStatus("disconnected");
        if (ev.code !== 1008) {
          retryTimer = window.setTimeout(connect, 4000);
        }
      };

      socket.onerror = () => {
        socket?.close();
      };
    };

    connect();

    return () => {
      disposed = true;
      if (retryTimer !== null) {
        window.clearTimeout(retryTimer);
      }
      if (socket && socket.readyState <= WebSocket.OPEN) {
        socket.close();
      }
    };
  }, [eventId, enabled]);

  return { remainingTickets, setRemainingTickets, socketStatus };
}
