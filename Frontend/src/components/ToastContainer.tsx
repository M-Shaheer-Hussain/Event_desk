import { AlertCircle, Bell, CheckCircle2, X } from "lucide-react";
import { useToast } from "../context/ToastContext";

export function ToastContainer() {
  const { toasts, dismissToast } = useToast();

  if (toasts.length === 0) return null;

  return (
    <div className="pointer-events-none fixed right-4 bottom-4 z-50 flex w-full max-w-sm flex-col gap-2">
      {toasts.map((toast) => {
        const icon =
          toast.tone === "success" ? (
            <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" />
          ) : toast.tone === "error" ? (
            <AlertCircle className="h-4 w-4 shrink-0 text-rose-600" />
          ) : (
            <Bell className="h-4 w-4 shrink-0 text-indigo-600" />
          );

        const borderTone =
          toast.tone === "success"
            ? "border-emerald-200"
            : toast.tone === "error"
              ? "border-rose-200"
              : "border-indigo-200";

        return (
          <div
            key={toast.id}
            className={`pointer-events-auto flex items-start gap-3 rounded-xl border ${borderTone} bg-white p-3.5 shadow-lg`}
          >
            <div className="mt-0.5">{icon}</div>
            <div className="min-w-0 flex-1">
              <p className="text-sm font-semibold text-stone-900">
                {toast.title}
              </p>
              {toast.description && (
                <p className="mt-0.5 text-xs text-stone-600">
                  {toast.description}
                </p>
              )}
            </div>
            <button
              type="button"
              onClick={() => dismissToast(toast.id)}
              className="rounded-md p-1 text-stone-400 hover:bg-stone-100 hover:text-stone-600"
              aria-label="Dismiss"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          </div>
        );
      })}
    </div>
  );
}
