import { useMemo, useState } from 'react';
import toast from 'react-hot-toast';
import api, { getErrorMessage } from '../../api/client';
import { useI18n } from '../../contexts/I18nContext';
import useApi from '../../hooks/useApi';
import { EmptyState, ErrorState, Pagination, TableSkeleton } from '../../components/ui';
import { formatDate } from '../../lib/format';
import Icon from '../../components/Icon';

const TYPE_ICON = {
  NEW_ORDER: 'receipt', ORDER_STATUS: 'refresh', NEW_RESERVATION: 'calendar', RESERVATION_STATUS: 'calendarCheck',
  LOW_STOCK: 'package', PAYMENT: 'creditCard', SYSTEM: 'info',
};

export default function NotificationsPage() {
  const { t } = useI18n();
  const [page, setPage] = useState(1);
  const [unreadOnly, setUnreadOnly] = useState(false);
  const [busy, setBusy] = useState(false);

  const query = useMemo(() => {
    const params = new URLSearchParams({ page: String(page), page_size: '12' });
    if (unreadOnly) params.set('is_read', 'false');
    return params.toString();
  }, [page, unreadOnly]);

  const { data, loading, error, reload } = useApi(`/notifications/?${query}`, [query]);
  const rows = data?.results || [];

  const markRead = async (notification) => {
    if (notification.is_read) return;
    try {
      await api.post(`/notifications/${notification.id}/read/`);
      reload(true);
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  const markAll = async () => {
    setBusy(true);
    try {
      await api.post('/notifications/read-all/');
      toast.success(t('common.saved'));
      reload(true);
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-3xl font-extrabold">{t('nav.notifications')}</h1>
          <p className="mt-1 text-sm text-stone-500 dark:text-stone-400">{data?.count ?? 0}</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <label className="flex items-center gap-2 text-sm font-medium">
            <input type="checkbox" className="h-4 w-4 rounded border-stone-300 text-accent-600" checked={unreadOnly} onChange={(e) => { setUnreadOnly(e.target.checked); setPage(1); }} />
            {t('admin.unread')}
          </label>
          <button type="button" className="btn-outline" onClick={markAll} disabled={busy}>{t('admin.markAllRead')}</button>
        </div>
      </div>

      <div className="card overflow-hidden">
        {loading && !data ? <TableSkeleton rows={7} /> : error ? <ErrorState message={error} onRetry={reload} /> : rows.length === 0 ? (
          <EmptyState icon="bell" title={t('common.empty')} />
        ) : (
          <ul className="divide-y divide-stone-100 dark:divide-white/5">
            {rows.map((notification) => (
              <li key={notification.id} className={`flex flex-col gap-2 p-4 sm:flex-row sm:items-start sm:gap-4 ${notification.is_read ? '' : 'bg-accent-50/50 dark:bg-accent-500/[.06]'}`}>
                <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-white text-accent-700 shadow-sm dark:bg-white/10 dark:text-accent-300" aria-hidden="true">
                  <Icon name={TYPE_ICON[notification.notification_type] || 'bell'} className="h-5 w-5" />
                </span>
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <p className="font-semibold">{notification.title}</p>
                    {!notification.is_read && <span className="badge bg-accent-100 text-accent-800 dark:bg-accent-500/20 dark:text-accent-300">{t('admin.unread')}</span>}
                  </div>
                  {notification.message && <p className="mt-0.5 text-sm text-stone-600 dark:text-stone-300">{notification.message}</p>}
                  <p className="mt-1 text-xs text-stone-400">{formatDate(notification.created_at, true)}</p>
                </div>
                {!notification.is_read && (
                  <button type="button" className="btn-outline btn-sm shrink-0" onClick={() => markRead(notification)}>{t('admin.markRead')}</button>
                )}
              </li>
            ))}
          </ul>
        )}
        <Pagination page={data?.page || 1} pages={data?.pages || 1} onChange={setPage} />
      </div>
    </div>
  );
}
