import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Pencil, Plus, Tag, Trash2 } from "lucide-react";
import { ApiError } from "../api/client";
import { categoryApi } from "../api/services";
import { useToast } from "../context/ToastContext";
import type { CategoryResponse } from "../types/api";

export function AdminCategoriesPage() {
  const { pushToast } = useToast();

  const [categories, setCategories] = useState<CategoryResponse[]>([]);
  const [loading, setLoading] = useState(true);

  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [creating, setCreating] = useState(false);

  const [editingId, setEditingId] = useState<string | null>(null);
  const [editName, setEditName] = useState("");
  const [editDescription, setEditDescription] = useState("");

  const loadCategories = useCallback(async () => {
    setLoading(true);
    try {
      setCategories(await categoryApi.list());
    } catch (err) {
      pushToast({
        title: "Could not load categories",
        description: err instanceof ApiError ? err.message : undefined,
        tone: "error",
      });
    } finally {
      setLoading(false);
    }
  }, [pushToast]);

  useEffect(() => {
    void loadCategories();
  }, [loadCategories]);

  const handleCreate = async (e: FormEvent) => {
    e.preventDefault();
    setCreating(true);
    try {
      await categoryApi.adminCreate({
        name: name.trim(),
        description: description.trim() || null,
      });
      setName("");
      setDescription("");
      pushToast({ title: "Category created", tone: "success" });
      await loadCategories();
    } catch (err) {
      pushToast({
        title: "Create failed",
        description: err instanceof ApiError ? err.message : undefined,
        tone: "error",
      });
    } finally {
      setCreating(false);
    }
  };

  const handleSaveEdit = async (categoryId: string) => {
    try {
      await categoryApi.adminUpdate(categoryId, {
        name: editName.trim(),
        description: editDescription.trim() || null,
      });
      setEditingId(null);
      pushToast({ title: "Category updated", tone: "success" });
      await loadCategories();
    } catch (err) {
      pushToast({
        title: "Update failed",
        description: err instanceof ApiError ? err.message : undefined,
        tone: "error",
      });
    }
  };

  const handleDelete = async (categoryId: string) => {
    try {
      await categoryApi.adminDelete(categoryId);
      pushToast({ title: "Category deleted", tone: "success" });
      await loadCategories();
    } catch (err) {
      pushToast({
        title: "Delete failed",
        description: err instanceof ApiError ? err.message : undefined,
        tone: "error",
      });
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-stone-900">
          Categories
        </h1>
        <p className="mt-1 text-sm text-stone-500">
          Create, rename, or soft-delete event categories. Categories in use by
          active events cannot be deleted.
        </p>
      </div>

      <form
        onSubmit={handleCreate}
        className="grid gap-3 rounded-2xl border border-stone-200 bg-white p-5 shadow-xs sm:grid-cols-[1fr_1.5fr_auto] sm:items-end"
      >
        <div>
          <label className="block text-xs font-semibold text-stone-700">
            Category name
          </label>
          <input
            required
            maxLength={80}
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Workshops"
            className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
          />
        </div>
        <div>
          <label className="block text-xs font-semibold text-stone-700">
            Description (optional)
          </label>
          <input
            maxLength={255}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Hands-on technical training"
            className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
          />
        </div>
        <button
          type="submit"
          disabled={creating}
          className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-stone-900 px-4 py-2 text-sm font-semibold text-white hover:bg-stone-800 disabled:opacity-50"
        >
          <Plus className="h-4 w-4" />
          Add
        </button>
      </form>

      {loading ? (
        <div className="rounded-2xl border border-stone-200 bg-white p-8 text-sm text-stone-500">
          Loading categories…
        </div>
      ) : categories.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-stone-300 bg-white p-12 text-center text-sm text-stone-500">
          No active categories yet.
        </div>
      ) : (
        <div className="space-y-2.5">
          {categories.map((cat) => (
            <div
              key={cat.id}
              className="rounded-2xl border border-stone-200 bg-white p-4 shadow-xs"
            >
              {editingId === cat.id ? (
                <div className="grid gap-3 sm:grid-cols-[1fr_1.5fr_auto] sm:items-center">
                  <input
                    maxLength={80}
                    value={editName}
                    onChange={(e) => setEditName(e.target.value)}
                    className="rounded-lg border border-stone-300 px-3 py-1.5 text-sm"
                  />
                  <input
                    maxLength={255}
                    value={editDescription}
                    onChange={(e) => setEditDescription(e.target.value)}
                    placeholder="Description (leave blank to clear)"
                    className="rounded-lg border border-stone-300 px-3 py-1.5 text-sm"
                  />
                  <div className="flex gap-2">
                    <button
                      type="button"
                      onClick={() => setEditingId(null)}
                      className="rounded-lg border border-stone-200 px-3 py-1.5 text-xs font-medium text-stone-700"
                    >
                      Cancel
                    </button>
                    <button
                      type="button"
                      onClick={() => handleSaveEdit(cat.id)}
                      className="rounded-lg bg-stone-900 px-3 py-1.5 text-xs font-semibold text-white"
                    >
                      Save
                    </button>
                  </div>
                </div>
              ) : (
                <div className="flex flex-wrap items-center justify-between gap-4">
                  <div className="flex items-start gap-3">
                    <Tag className="mt-0.5 h-4 w-4 text-stone-400" />
                    <div>
                      <p className="text-sm font-bold text-stone-900">
                        {cat.name}
                      </p>
                      <p className="text-xs text-stone-500">
                        {cat.description || "No description"}
                      </p>
                    </div>
                  </div>

                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => {
                        setEditingId(cat.id);
                        setEditName(cat.name);
                        setEditDescription(cat.description ?? "");
                      }}
                      className="inline-flex items-center gap-1 rounded-lg border border-stone-200 px-2.5 py-1.5 text-xs font-medium text-stone-700 hover:bg-stone-50"
                    >
                      <Pencil className="h-3.5 w-3.5" />
                      Edit
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDelete(cat.id)}
                      className="inline-flex items-center gap-1 rounded-lg border border-rose-200 bg-rose-50 px-2.5 py-1.5 text-xs font-semibold text-rose-700 hover:bg-rose-100"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                      Delete
                    </button>
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
