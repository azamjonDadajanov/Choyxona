import { useMemo, useState } from 'react';
import { useI18n } from '../../contexts/I18nContext';
import useApi from '../../hooks/useApi';
import { EmptyState, ErrorState, Pagination, TableSkeleton } from '../../components/ui';
import { formatDate } from '../../lib/format';

export default function AuditPage() {
  const { t } = useI18n();
  const [page, setPage] = useState(1);
  const [action, setAction] = useState('');
  const query = useMemo(() => {
    const params = new URLSearchParams({ page: String(page), page_size: '15' });
    if (action.trim()) params.set('search', action.trim());
    return params.toString();
  }, [page, action]);
  const { data, loading, error, reload } = useApi(`/audit-logs/?${query}`, [query]);
  const rows = data?.results || [];
  const detailsText = (details) => {
    if (!details || Object.keys(details).length === 0) return '—';
    return Object.entries(details).map(([key, value]) => `${key}: ${value}`).join(' · ');
  };

  return (
    <div className="space-y-5">
      <div>
        <h1 className="font-display text-3xl font-extrabold">{t('admin.auditTitle')}</h1>
        <p className="mt-1 text-sm text-stone-500 dark:text-stone-400">{data?.count ?? 0}</p>
      </div>
      <div className="card p-4">
        <input type="search" className="input max-w-md" placeholder={t('common.search')} value={action} onChange={(e) => { setAction(e.target.value); setPage(1); }} aria-label={t('common.search')} />
      </div>
      <div className="card overflow-hidden">
        {loading && !data ? <TableSkeleton rows={8} /> : error ? <ErrorState message={error} onRetry={reload} /> : rows.length === 0 ? (
          <EmptyState icon="shield" title={t('common.empty')} />
        ) : (
          <div className={`table-wrap ${loading ? 'opacity-60' : ''}`}>
            <table className="data-table">
              <thead><tr><th>{t('common.time')}</th><th>{t('admin.staff')}</th><th>{t('common.actions')}</th><th>{t('common.name')}</th><th>ID</th><th>{t('common.details')}</th></tr></thead>
              <tbody>
                {rows.map((log) => (
                  <tr key={log.id}>
                    <td className="whitespace-nowrap text-xs text-stone-500 dark:text-stone-400">{formatDate(log.created_at, true)}</td>
                    <td>{log.user_name || log.user_email || '—'}</td>
                    <td><span className="badge bg-accent-50 text-accent-800 dark:bg-accent-500/15 dark:text-accent-300">{log.action}</span></td>
                    <td className="text-xs">{log.model_name || '—'}</td>
                    <td className="text-xs">{log.object_id || '—'}</td>
                    <td className="max-w-[320px] break-words text-xs text-stone-500 dark:text-stone-400">{detailsText(log.details)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <Pagination page={data?.page || 1} pages={data?.pages || 1} onChange={setPage} />
      </div>
    </div>
  );
}
