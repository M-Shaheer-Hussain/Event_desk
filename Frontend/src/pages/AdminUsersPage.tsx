import { useCallback, useEffect, useState } from "react";
import { RotateCcw, ShieldAlert, Trash2, UserCheck, UserX } from "lucide-react";
import { ApiError } from "../api/client";
import { userApi } from "../api/services";
import { Pagination } from "../components/Pagination";
import { RoleBadge } from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import type { UserResponse, UserRole } from "../types/api";
import { formatDateTime } from "../utils/format";

export function AdminUsersPage() {
  const { user: currentUser } = useAuth();
  const { pushToast } = useToast();

  const [users, setUsers] = useState<UserResponse[]>([]);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(0);
  const [includeDeleted, setIncludeDeleted] = useState(false);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);

  const loadUsers = useCallback(
    async (targetPage = page) => {
      setLoading(true);
      try {
        const res = await userApi.adminListUsers(includeDeleted, targetPage, 20);
        setUsers(res.items);
        setPage(res.page);
        setTotal(res.total);
        setTotalPages(res.total_pages);
      } catch (err) {
        pushToast({
          title: "Could not load users",
          description: err instanceof ApiError ? err.message : undefined,
          tone: "error",
        });
      } finally {
        setLoading(false);
      }
    },
    [includeDeleted, page, pushToast],
  );

  useEffect(() => {
    void loadUsers(1);
  }, [includeDeleted]); // eslint-disable-line react-hooks/exhaustive-deps

  const handleRoleChange = async (userId: string, role: UserRole) => {
    setBusyId(userId);
    try {
      await userApi.adminUpdateRole(userId, role);
      pushToast({ title: `Role updated to ${role}`, tone: "success" });
      await loadUsers();
    } catch (err) {
      pushToast({
        title: "Role update failed",
        description: err instanceof ApiError ? err.message : undefined,
        tone: "error",
      });
    } finally {
      setBusyId(null);
    }
  };

  const handleToggleStatus = async (target: UserResponse) => {
    setBusyId(target.id);
    try {
      await userApi.adminUpdateStatus(target.id, !target.is_active);
      pushToast({
        title: target.is_active ? "Account deactivated" : "Account activated",
        tone: "success",
      });
      await loadUsers();
    } catch (err) {
      pushToast({
        title: "Status update failed",
        description: err instanceof ApiError ? err.message : undefined,
        tone: "error",
      });
    } finally {
      setBusyId(null);
    }
  };

  const handleSoftDelete = async (userId: string) => {
    setBusyId(userId);
    try {
      await userApi.adminSoftDeleteUser(userId);
      pushToast({ title: "User soft-deleted", tone: "success" });
      await loadUsers();
    } catch (err) {
      pushToast({
        title: "Delete failed",
        description: err instanceof ApiError ? err.message : undefined,
        tone: "error",
      });
    } finally {
      setBusyId(null);
    }
  };

  const handleRestore = async (userId: string) => {
    setBusyId(userId);
    try {
      await userApi.adminRestoreUser(userId);
      pushToast({ title: "User restored", tone: "success" });
      await loadUsers();
    } catch (err) {
      pushToast({
        title: "Restore failed",
        description: err instanceof ApiError ? err.message : undefined,
        tone: "error",
      });
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-stone-900">
            Users & Roles
          </h1>
          <p className="mt-1 text-sm text-stone-500">
            Promote attendees to organizers, toggle account status, and
            soft-delete or restore accounts.
          </p>
        </div>

        <label className="inline-flex cursor-pointer items-center gap-2 rounded-xl border border-stone-200 bg-white px-3.5 py-2 text-xs font-medium text-stone-700">
          <input
            type="checkbox"
            checked={includeDeleted}
            onChange={(e) => setIncludeDeleted(e.target.checked)}
            className="rounded border-stone-300"
          />
          Include soft-deleted users
        </label>
      </div>

      {loading ? (
        <div className="rounded-2xl border border-stone-200 bg-white p-8 text-sm text-stone-500">
          Loading users…
        </div>
      ) : (
        <div className="overflow-x-auto rounded-2xl border border-stone-200 bg-white shadow-xs">
          <table className="min-w-full divide-y divide-stone-200 text-left text-sm">
            <thead className="bg-stone-50 text-xs font-semibold text-stone-500 uppercase">
              <tr>
                <th className="px-4 py-3">User</th>
                <th className="px-4 py-3">Role</th>
                <th className="px-4 py-3">State</th>
                <th className="px-4 py-3">Created</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-stone-100">
              {users.map((u) => {
                const isSelf = u.id === currentUser?.id;
                const isDeleted = Boolean(u.deleted_at);
                const isBusy = busyId === u.id;

                return (
                  <tr key={u.id} className="hover:bg-stone-50/70">
                    <td className="px-4 py-3">
                      <p className="font-semibold text-stone-900">
                        {u.full_name}{" "}
                        {isSelf && (
                          <span className="ml-1 text-xs text-stone-400">
                            (you)
                          </span>
                        )}
                      </p>
                      <p className="text-xs text-stone-500">{u.email}</p>
                    </td>
                    <td className="px-4 py-3">
                      {u.role === "admin" ? (
                        <RoleBadge role="admin" />
                      ) : (
                        <select
                          disabled={isBusy || isSelf}
                          value={u.role}
                          onChange={(e) =>
                            handleRoleChange(u.id, e.target.value as UserRole)
                          }
                          className="rounded-lg border border-stone-300 bg-white px-2.5 py-1 text-xs font-medium capitalize disabled:opacity-50"
                        >
                          <option value="attendee">attendee</option>
                          <option value="organizer">organizer</option>
                        </select>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      {isDeleted ? (
                        <span className="inline-flex items-center gap-1 rounded-full bg-rose-50 px-2.5 py-0.5 text-xs font-medium text-rose-700">
                          <ShieldAlert className="h-3 w-3" />
                          Deleted
                        </span>
                      ) : u.is_active ? (
                        <span className="inline-flex rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-medium text-emerald-700">
                          Active
                        </span>
                      ) : (
                        <span className="inline-flex rounded-full bg-amber-50 px-2.5 py-0.5 text-xs font-medium text-amber-800">
                          Inactive
                        </span>
                      )}
                    </td>
                    <td className="px-4 py-3 text-xs text-stone-500">
                      {formatDateTime(u.created_at)}
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex justify-end gap-2">
                        {!isSelf && !isDeleted && (
                          <button
                            type="button"
                            disabled={isBusy}
                            onClick={() => handleToggleStatus(u)}
                            className="inline-flex items-center gap-1 rounded-lg border border-stone-200 px-2.5 py-1 text-xs font-medium text-stone-700 hover:bg-stone-100 disabled:opacity-50"
                          >
                            {u.is_active ? (
                              <>
                                <UserX className="h-3.5 w-3.5 text-amber-600" />
                                Deactivate
                              </>
                            ) : (
                              <>
                                <UserCheck className="h-3.5 w-3.5 text-emerald-600" />
                                Activate
                              </>
                            )}
                          </button>
                        )}

                        {!isSelf &&
                          (isDeleted ? (
                            <button
                              type="button"
                              disabled={isBusy}
                              onClick={() => handleRestore(u.id)}
                              className="inline-flex items-center gap-1 rounded-lg border border-emerald-200 bg-emerald-50 px-2.5 py-1 text-xs font-semibold text-emerald-700 hover:bg-emerald-100 disabled:opacity-50"
                            >
                              <RotateCcw className="h-3.5 w-3.5" />
                              Restore
                            </button>
                          ) : (
                            <button
                              type="button"
                              disabled={isBusy}
                              onClick={() => handleSoftDelete(u.id)}
                              className="inline-flex items-center gap-1 rounded-lg border border-rose-200 bg-rose-50 px-2.5 py-1 text-xs font-semibold text-rose-700 hover:bg-rose-100 disabled:opacity-50"
                            >
                              <Trash2 className="h-3.5 w-3.5" />
                              Delete
                            </button>
                          ))}
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}

      <Pagination
        page={page}
        totalPages={totalPages}
        total={total}
        onPageChange={(next) => void loadUsers(next)}
      />
    </div>
  );
}
