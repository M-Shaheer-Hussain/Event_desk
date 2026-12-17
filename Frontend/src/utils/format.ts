export function formatDateTime(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}

export function formatPrice(price: string | number): string {
  const numeric = typeof price === "number" ? price : Number(price);
  if (Number.isNaN(numeric)) return String(price);
  if (numeric === 0) return "Free";
  return new Intl.NumberFormat(undefined, {
    style: "currency",
    currency: "USD",
  }).format(numeric);
}

export function toLocalDateTimeInput(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "";
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(
    date.getDate(),
  )}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

export function localDateTimeToUtcIso(localValue: string): string {
  if (!localValue) return "";
  const date = new Date(localValue);
  return date.toISOString();
}
