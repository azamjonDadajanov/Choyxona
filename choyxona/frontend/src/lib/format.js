export function formatMoney(value, currency = 'UZS') {
  const number = Number(value ?? 0);
  if (Number.isNaN(number)) return `0 ${currency}`;
  const formatted = new Intl.NumberFormat('ru-RU', { maximumFractionDigits: 0 }).format(number);
  return `${formatted} ${currency}`;
}

export function formatNumber(value, digits = 0) {
  const number = Number(value ?? 0);
  if (Number.isNaN(number)) return '0';
  return new Intl.NumberFormat('ru-RU', { maximumFractionDigits: digits }).format(number);
}

export function formatDate(value, withTime = false) {
  if (!value) return '—';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return '—';
  const options = { day: '2-digit', month: 'short', year: 'numeric' };
  if (withTime) {
    options.hour = '2-digit';
    options.minute = '2-digit';
  }
  return new Intl.DateTimeFormat('en-GB', options).format(date);
}

export function formatTime(value) {
  if (!value) return '';
  return String(value).slice(0, 5);
}

export function todayISO(offsetDays = 0) {
  const d = new Date();
  d.setDate(d.getDate() + offsetDays);
  return d.toISOString().slice(0, 10);
}

export function uuid() {
  if (typeof crypto !== 'undefined' && crypto.randomUUID) return crypto.randomUUID();
  return `id-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

export function localDateTimeInput(offsetHours = 2) {
  const d = new Date(Date.now() + offsetHours * 3600 * 1000);
  d.setMinutes(d.getMinutes() - d.getTimezoneOffset());
  return d.toISOString().slice(0, 16);
}

export function initials(name = '') {
  return name
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase())
    .join('');
}

export function localized(item, field, lang) {
  if (!item) return '';
  if (lang === 'ru' && item[`${field}_ru`]) return item[`${field}_ru`];
  return item[field] || '';
}

export const STATUS_TONES = {
  NEW: 'bg-blue-100 text-blue-700 dark:bg-blue-500/15 dark:text-blue-300',
  ACCEPTED: 'bg-accent-100 text-accent-700 dark:bg-accent-500/15 dark:text-accent-300',
  PREPARING: 'bg-amber-100 text-amber-800 dark:bg-amber-500/15 dark:text-amber-300',
  READY: 'bg-emerald-100 text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-300',
  SERVED: 'bg-accent-100 text-accent-700 dark:bg-accent-500/15 dark:text-accent-300',
  COMPLETED: 'bg-emerald-100 text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-300',
  CANCELLED: 'bg-stone-200 text-stone-600 dark:bg-white/10 dark:text-stone-300',
  REJECTED: 'bg-red-100 text-red-700 dark:bg-red-500/15 dark:text-red-300',
  PENDING: 'bg-amber-100 text-amber-800 dark:bg-amber-500/15 dark:text-amber-300',
  CONFIRMED: 'bg-emerald-100 text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-300',
  NO_SHOW: 'bg-red-100 text-red-700 dark:bg-red-500/15 dark:text-red-300',
  APPROVED: 'bg-emerald-100 text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-300',
  PAID: 'bg-emerald-100 text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-300',
  PARTIAL: 'bg-amber-100 text-amber-800 dark:bg-amber-500/15 dark:text-amber-300',
  UNPAID: 'bg-red-100 text-red-700 dark:bg-red-500/15 dark:text-red-300',
  FREE: 'bg-emerald-100 text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-300',
  OCCUPIED: 'bg-red-100 text-red-700 dark:bg-red-500/15 dark:text-red-300',
  RESERVED: 'bg-amber-100 text-amber-800 dark:bg-amber-500/15 dark:text-amber-300',
  INACTIVE: 'bg-stone-200 text-stone-600 dark:bg-white/10 dark:text-stone-300',
};
