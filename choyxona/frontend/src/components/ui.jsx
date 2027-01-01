import { useEffect } from 'react';
import { STATUS_TONES } from '../lib/format';
import { useI18n } from '../contexts/I18nContext';
import Icon, { Stars } from './Icon';

export function Spinner({ className = 'h-5 w-5' }) {
  return (
    <svg className={`animate-spin ${className}`} viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v4a4 4 0 00-4 4H4z" />
    </svg>
  );
}

export function Skeleton({ className = 'h-4 w-full' }) {
  return <div className={`skeleton ${className}`} aria-hidden="true" />;
}

export function CardSkeleton({ count = 6 }) {
  return (
    <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
      {Array.from({ length: count }).map((_, index) => (
        <div key={index} className="card overflow-hidden p-4">
          <Skeleton className="mb-4 h-40 w-full" />
          <Skeleton className="mb-2 h-5 w-2/3" />
          <Skeleton className="mb-4 h-4 w-full" />
          <Skeleton className="h-9 w-28" />
        </div>
      ))}
    </div>
  );
}

export function TableSkeleton({ rows = 5 }) {
  return (
    <div className="space-y-3 p-4">
      {Array.from({ length: rows }).map((_, index) => (
        <Skeleton key={index} className="h-12 w-full" />
      ))}
    </div>
  );
}

export function EmptyState({ title, text, action, icon = 'utensils' }) {
  return (
    <div className="flex flex-col items-center justify-center px-6 py-14 text-center">
      <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-accent-50 text-accent-700 dark:bg-accent-900/40 dark:text-accent-300" aria-hidden="true">
        <Icon name={icon} className="h-7 w-7" />
      </div>
      <h3 className="font-display text-xl font-bold text-stone-900 dark:text-stone-100">{title}</h3>
      {text && <p className="mt-2 max-w-md text-sm text-stone-500 dark:text-stone-400">{text}</p>}
      {action && <div className="mt-6">{action}</div>}
    </div>
  );
}

export function ErrorState({ message, onRetry }) {
  const { t } = useI18n();
  return (
    <div role="alert" className="flex flex-col items-center justify-center px-6 py-14 text-center">
      <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-red-50 text-red-600 dark:bg-red-500/10 dark:text-red-400" aria-hidden="true">
        <Icon name="warning" className="h-7 w-7" />
      </div>
      <h3 className="font-display text-xl font-bold">{t('common.errorTitle')}</h3>
      <p className="mt-2 max-w-md text-sm text-stone-500 dark:text-stone-400">{message}</p>
      {onRetry && (
        <button type="button" className="btn-outline mt-6" onClick={() => onRetry()}>
          {t('common.retry')}
        </button>
      )}
    </div>
  );
}

export function StatusBadge({ status }) {
  const { t } = useI18n();
  if (!status) return null;
  const tone = STATUS_TONES[status] || 'bg-stone-100 text-stone-600 dark:bg-white/10 dark:text-stone-300';
  return <span className={`badge ${tone}`}>{t(`status.${status}`)}</span>;
}

export function Modal({ open, onClose, title, children, footer, size = 'md' }) {
  const { t } = useI18n();
  useEffect(() => {
    if (!open) return undefined;
    const onKey = (event) => {
      if (event.key === 'Escape') onClose?.();
    };
    document.addEventListener('keydown', onKey);
    const previous = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    return () => {
      document.removeEventListener('keydown', onKey);
      document.body.style.overflow = previous;
    };
  }, [open, onClose]);

  if (!open) return null;
  const widths = { sm: 'max-w-md', md: 'max-w-xl', lg: 'max-w-3xl', xl: 'max-w-5xl' };
  return (
    <div className="fixed inset-0 z-[70] flex items-end justify-center p-0 sm:items-center sm:p-4" role="dialog" aria-modal="true" aria-label={title}>
      <div className="absolute inset-0 bg-black/50 backdrop-blur-sm animate-fade-in" onClick={onClose} />
      <div className={`relative flex max-h-[92vh] w-full flex-col overflow-hidden rounded-t-2xl bg-white shadow-2xl animate-fade-in dark:bg-stone-900 sm:rounded-2xl ${widths[size] || widths.md}`}>
        <div className="flex items-center justify-between border-b border-stone-200 px-5 py-4 dark:border-white/10">
          <h2 className="font-display text-lg font-bold">{title}</h2>
          <button type="button" onClick={onClose} className="rounded-lg p-1.5 text-stone-400 hover:bg-stone-100 hover:text-stone-700 dark:hover:bg-white/10" aria-label={t('common.close')}>
            <Icon name="x" className="h-5 w-5" />
          </button>
        </div>
        <div className="overflow-y-auto px-5 py-5">{children}</div>
        {footer && <div className="flex flex-wrap justify-end gap-2 border-t border-stone-200 px-5 py-4 dark:border-white/10">{footer}</div>}
      </div>
    </div>
  );
}

export function ConfirmDialog({ open, title, message, confirmLabel, cancelLabel, onConfirm, onCancel, danger = true, loading = false }) {
  const { t } = useI18n();
  return (
    <Modal
      open={open}
      onClose={onCancel}
      title={title || t('common.confirm')}
      size="sm"
      footer={
        <>
          <button type="button" className="btn-outline" onClick={onCancel} disabled={loading}>
            {cancelLabel || t('common.cancel')}
          </button>
          <button type="button" className={danger ? 'btn-danger' : 'btn-primary'} onClick={onConfirm} disabled={loading}>
            {loading ? <Spinner className="h-4 w-4" /> : null}
            {confirmLabel || t('common.confirm')}
          </button>
        </>
      }
    >
      <p className="text-sm text-stone-600 dark:text-stone-300">{message}</p>
    </Modal>
  );
}

export function Field({ label, htmlFor, error, hint, required, children }) {
  return (
    <div>
      {label && (
        <label className="label" htmlFor={htmlFor}>
          {label} {required && <span className="text-red-500">*</span>}
        </label>
      )}
      {children}
      {hint && !error && <p className="mt-1 text-xs text-stone-500 dark:text-stone-400">{hint}</p>}
      {error && <p className="mt-1 text-xs font-medium text-red-600 dark:text-red-400">{error}</p>}
    </div>
  );
}

export function Pagination({ page, pages, onChange }) {
  if (!pages || pages <= 1) return null;
  const { t } = useI18n();
  return (
    <div className="flex items-center justify-center gap-2 py-4">
      <button type="button" className="btn-outline btn-sm" disabled={page <= 1} onClick={() => onChange(page - 1)}>
        <Icon name="arrowLeft" /> {t('common.previous')}
      </button>
      <span className="px-2 text-sm text-stone-500 dark:text-stone-400">
        {page} / {pages}
      </span>
      <button type="button" className="btn-outline btn-sm" disabled={page >= pages} onClick={() => onChange(page + 1)}>
        {t('common.next')} <Icon name="arrowRight" />
      </button>
    </div>
  );
}

export function StatCard({ label, value, hint, icon, tone = 'accent' }) {
  const tones = {
    accent: 'bg-accent-50 text-accent-700 dark:bg-accent-500/10 dark:text-accent-300',
    info: 'bg-blue-50 text-blue-700 dark:bg-blue-500/10 dark:text-blue-300',
    danger: 'bg-red-50 text-red-700 dark:bg-red-500/10 dark:text-red-300',
    warning: 'bg-amber-50 text-amber-800 dark:bg-amber-500/10 dark:text-amber-300',
    success: 'bg-emerald-50 text-emerald-700 dark:bg-emerald-500/10 dark:text-emerald-300',
  };
  return (
    <div className="card p-5">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="text-xs font-semibold uppercase tracking-wide text-stone-500 dark:text-stone-400">{label}</p>
          <p className="mt-2 break-words font-display text-xl font-bold leading-tight text-stone-900 dark:text-white 2xl:text-2xl">{value}</p>
          {hint && <p className="mt-1 text-xs text-stone-500 dark:text-stone-400">{hint}</p>}
        </div>
        <div className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl ${tones[tone] || tones.accent}`} aria-hidden="true">
          <Icon name={icon} className="h-5 w-5" />
        </div>
      </div>
    </div>
  );
}

export function Rating({ value = 0, count, size = 'text-sm' }) {
  const { t } = useI18n();
  const rounded = Math.round(Number(value) || 0);
  return (
    <span className={`inline-flex items-center gap-1 ${size}`}>
      <Stars value={rounded} className="h-3.5 w-3.5" />
      {count !== undefined && (
        <span className="text-stone-500 dark:text-stone-400">
          {Number(value).toFixed(1)} ({count} {t('customer.reviews')})
        </span>
      )}
    </span>
  );
}
