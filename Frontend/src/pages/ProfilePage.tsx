import { useState, type FormEvent } from "react";
import { KeyRound, RefreshCw, UserCheck } from "lucide-react";
import { ApiError } from "../api/client";
import { userApi } from "../api/services";
import { RoleBadge } from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { formatDateTime } from "../utils/format";

export function ProfilePage() {
  const {
    user,
    setUser,
    refreshUser,
    refreshSessionTokens,
    clearSessionLocally,
  } = useAuth();
  const { pushToast } = useToast();

  const [fullName, setFullName] = useState(user?.full_name ?? "");
  const [email, setEmail] = useState(user?.email ?? "");
  const [savingProfile, setSavingProfile] = useState(false);

  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [savingPassword, setSavingPassword] = useState(false);

  const [refreshingTokens, setRefreshingTokens] = useState(false);

  if (!user) return null;

  const handleUpdateProfile = async (e: FormEvent) => {
    e.preventDefault();
    const payload: { full_name?: string; email?: string } = {};
    if (fullName.trim() !== user.full_name) {
      payload.full_name = fullName.trim();
    }
    if (email.trim().toLowerCase() !== user.email.toLowerCase()) {
      payload.email = email.trim();
    }
    if (!payload.full_name && !payload.email) {
      pushToast({
        title: "No changes to save",
        description: "Update your name or email before submitting.",
        tone: "info",
      });
      return;
    }

    setSavingProfile(true);
    try {
      const updated = await userApi.updateMe(payload);
      setUser(updated);
      setFullName(updated.full_name);
      setEmail(updated.email);
      pushToast({ title: "Profile updated", tone: "success" });
    } catch (err) {
      pushToast({
        title: "Profile update failed",
        description: err instanceof ApiError ? err.message : undefined,
        tone: "error",
      });
    } finally {
      setSavingProfile(false);
    }
  };

  const handleChangePassword = async (e: FormEvent) => {
    e.preventDefault();
    setSavingPassword(true);
    try {
      await userApi.changePassword({
        current_password: currentPassword,
        new_password: newPassword,
      });
      pushToast({
        title: "Password changed",
        description:
          "All active refresh tokens were revoked. Please sign in with your new password.",
        tone: "success",
      });
      clearSessionLocally();
    } catch (err) {
      pushToast({
        title: "Password change failed",
        description: err instanceof ApiError ? err.message : undefined,
        tone: "error",
      });
    } finally {
      setSavingPassword(false);
    }
  };

  const handleRefreshSession = async () => {
    setRefreshingTokens(true);
    try {
      await refreshSessionTokens();
      pushToast({
        title: "Session refreshed",
        description: "Issued fresh access and rotated refresh tokens.",
        tone: "success",
      });
    } catch (err) {
      pushToast({
        title: "Could not refresh session",
        description: err instanceof ApiError ? err.message : undefined,
        tone: "error",
      });
    } finally {
      setRefreshingTokens(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-stone-900">
          Profile & Security
        </h1>
        <p className="mt-1 text-sm text-stone-500">
          View your account metadata, edit profile details, rotate session
          tokens, or update your password.
        </p>
      </div>

      <div className="rounded-2xl border border-stone-200 bg-white p-6 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="space-y-1">
            <div className="flex items-center gap-2.5">
              <UserCheck className="h-5 w-5 text-stone-700" />
              <h2 className="text-base font-bold text-stone-900">
                {user.full_name}
              </h2>
              <RoleBadge role={user.role} />
            </div>
            <p className="text-xs text-stone-500">
              ID: {user.id} · Member since {formatDateTime(user.created_at)}
            </p>
          </div>

          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => void refreshUser()}
              className="rounded-lg border border-stone-200 px-3 py-1.5 text-xs font-medium text-stone-700 hover:bg-stone-50"
            >
              Sync profile
            </button>
            <button
              type="button"
              disabled={refreshingTokens}
              onClick={handleRefreshSession}
              className="inline-flex items-center gap-1.5 rounded-lg border border-stone-200 px-3 py-1.5 text-xs font-medium text-stone-700 hover:bg-stone-50 disabled:opacity-50"
            >
              <RefreshCw
                className={`h-3.5 w-3.5 ${
                  refreshingTokens ? "animate-spin" : ""
                }`}
              />
              Rotate session token
            </button>
          </div>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <form
          onSubmit={handleUpdateProfile}
          className="space-y-4 rounded-2xl border border-stone-200 bg-white p-6 shadow-xs"
        >
          <h2 className="text-base font-bold text-stone-900">
            Update Profile
          </h2>
          <div>
            <label className="block text-xs font-semibold text-stone-700">
              Full name
            </label>
            <input
              required
              maxLength={120}
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-stone-700">
              Email (@gmail.com)
            </label>
            <input
              required
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
            />
          </div>
          <button
            type="submit"
            disabled={savingProfile}
            className="rounded-xl bg-stone-900 px-4 py-2 text-sm font-semibold text-white hover:bg-stone-800 disabled:opacity-50"
          >
            {savingProfile ? "Saving…" : "Save profile"}
          </button>
        </form>

        <form
          onSubmit={handleChangePassword}
          className="space-y-4 rounded-2xl border border-stone-200 bg-white p-6 shadow-xs"
        >
          <div className="flex items-center gap-2">
            <KeyRound className="h-4 w-4 text-stone-700" />
            <h2 className="text-base font-bold text-stone-900">
              Change Password
            </h2>
          </div>
          <div>
            <label className="block text-xs font-semibold text-stone-700">
              Current password
            </label>
            <input
              required
              type="password"
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-stone-700">
              New password
            </label>
            <input
              required
              type="password"
              minLength={8}
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
            />
            <p className="mt-1 text-[11px] text-stone-400">
              Min 8 chars with uppercase, lowercase, number, and special
              character.
            </p>
          </div>
          <button
            type="submit"
            disabled={savingPassword}
            className="rounded-xl bg-stone-900 px-4 py-2 text-sm font-semibold text-white hover:bg-stone-800 disabled:opacity-50"
          >
            {savingPassword ? "Updating…" : "Update password"}
          </button>
        </form>
      </div>
    </div>
  );
}
