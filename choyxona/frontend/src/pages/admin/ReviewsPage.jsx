import { useMemo, useState } from 'react';
import toast from 'react-hot-toast';
import api, { getErrorMessage } from '../../api/client';
import { useI18n } from '../../contexts/I18nContext';
import useApi from '../../hooks/useApi';
import { ConfirmDialog, EmptyState, ErrorState, Field, Modal, Pagination, Spinner, StatusBadge, TableSkeleton } from '../../components/ui';
import Select from '../../components/Select';
import Icon, { Stars } from '../../components/Icon';
import { formatDate } from '../../lib/format';

export default function ReviewsPage() {
  const { t } = useI18n();
  const [page, setPage] = useState(1);
  const [status, setStatus] = useState('');
  const [type, setType] = useState('');
  const [rating, setRating] = useState('');
  const [replyTarget, setReplyTarget] = useState(null);
  const [replyText, setReplyText] = useState('');
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [busy, setBusy] = useState('');

  const query = useMemo(() => {
    const params = new URLSearchParams({ page: String(page), page_size: '10', ordering: '-created_at' });
    if (status) params.set('status', status);
    if (type) params.set('type', type);
    if (rating) params.set('rating', rating);
    return params.toString();
  }, [page, status, type, rating]);

  const { data, loading, error, reload } = useApi(`/reviews/?${query}`, [query]);
  const rows = data?.results || [];

  const moderate = async (review, newStatus) => {
    setBusy(`mod-${review.id}`);
    try {
      await api.post(`/reviews/${review.id}/moderate/`, { status: newStatus });
      toast.success(t('common.saved'));
      reload(true);
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setBusy('');
    }
  };

  const sendReply = async () => {
    if (!replyText.trim()) return;
    setBusy('reply');
    try {
      await api.post(`/reviews/${replyTarget.id}/reply/`, { reply: replyText.trim() });
      toast.success(t('common.saved'));
      setReplyTarget(null);
      setReplyText('');
      reload(true);
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setBusy('');
    }
  };

  const remove = async () => {
    setBusy('delete');
    try {
      await api.delete(`/reviews/${deleteTarget.id}/`);
      toast.success(t('common.deleted'));
      setDeleteTarget(null);
      reload(true);
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setBusy('');
    }
  };

  return (
    <div className="space-y-5">
      <div>
        <h1 className="font-display text-3xl font-extrabold">{t('nav.reviews')}</h1>
        <p className="mt-1 text-sm text-stone-500 dark:text-stone-400">{data?.count ?? 0} {t('customer.reviews')}</p>
      </div>

      <div className="card flex flex-col gap-3 p-4 sm:flex-row">
        <Select className="input sm:w-48" value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }} aria-label={t('common.status')}>
          <option value="">{t('common.all')}</option>
          {['APPROVED', 'PENDING', 'REJECTED'].map((value) => <option key={value} value={value}>{t(`status.${value}`)}</option>)}
        </Select>
        <Select className="input sm:w-48" value={type} onChange={(e) => { setType(e.target.value); setPage(1); }} aria-label={t('customer.orderType')}>
          <option value="">{t('common.all')}</option>
          <option value="item">{t('admin.selectItem')}</option>
          <option value="restaurant">{t('customer.rateRestaurant')}</option>
        </Select>
        <Select className="input sm:w-40" value={rating} onChange={(e) => { setRating(e.target.value); setPage(1); }} aria-label={t('customer.rateLabel')}>
          <option value="">{t('customer.rateLabel')}</option>
          {[5, 4, 3, 2, 1].map((value) => <option key={value} value={value}>{value} / 5</option>)}
        </Select>
      </div>

      <div className="card overflow-hidden">
        {loading && !data ? <TableSkeleton rows={6} /> : error ? <ErrorState message={error} onRetry={reload} /> : rows.length === 0 ? (
          <EmptyState icon="star" title={t('common.empty')} />
        ) : (
          <div className={`table-wrap ${loading ? 'opacity-60' : ''}`}>
            <table className="data-table">
              <thead><tr><th>{t('common.date')}</th><th>{t('customer.contactName')}</th><th>{t('admin.selectItem')}</th><th>{t('customer.rateLabel')}</th><th>{t('common.comment')}</th><th>{t('common.status')}</th><th className="text-right">{t('common.actions')}</th></tr></thead>
              <tbody>
                {rows.map((review) => (
                  <tr key={review.id}>
                    <td className="whitespace-nowrap text-xs text-stone-500 dark:text-stone-400">{formatDate(review.created_at)}</td>
                    <td>
                      <p className="font-semibold">{review.user_name}</p>
                      <p className="text-xs text-stone-400">{t('customer.orderNumber')} #{review.order_id}</p>
                    </td>
                    <td>{review.menu_item_name || t('customer.rateRestaurant')}</td>
                    <td><Stars value={review.rating} className="h-3.5 w-3.5" /></td>
                    <td className="max-w-[260px]">
                      <p className="line-clamp-2 text-sm">{review.comment || '—'}</p>
                      {review.admin_reply && <p className="mt-1 flex items-start gap-1 text-xs text-accent-700 dark:text-accent-300"><Icon name="cornerDownRight" className="mt-0.5 h-3.5 w-3.5 shrink-0" /> {review.admin_reply}</p>}
                    </td>
                    <td><StatusBadge status={review.status} /></td>
                    <td className="text-right">
                      <div className="flex flex-wrap justify-end gap-1.5">
                        <button type="button" className="btn-outline btn-sm" onClick={() => { setReplyTarget(review); setReplyText(review.admin_reply || ''); }}>{t('admin.reply')}</button>
                        {review.status !== 'APPROVED' && (
                          <button type="button" className="btn-primary btn-sm" onClick={() => moderate(review, 'APPROVED')} disabled={busy === `mod-${review.id}`}>{t('admin.approve')}</button>
                        )}
                        {review.status !== 'REJECTED' && (
                          <button type="button" className="btn-ghost btn-sm text-red-600 dark:text-red-400" onClick={() => moderate(review, 'REJECTED')} disabled={busy === `mod-${review.id}`}>{t('admin.hide')}</button>
                        )}
                        <button type="button" className="btn-ghost btn-sm text-red-600 dark:text-red-400" onClick={() => setDeleteTarget(review)} aria-label={t('common.delete')}><Icon name="trash" className="h-4 w-4" /></button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <Pagination page={data?.page || 1} pages={data?.pages || 1} onChange={setPage} />
      </div>

      <Modal
        open={Boolean(replyTarget)}
        onClose={() => setReplyTarget(null)}
        title={t('admin.reply')}
        size="sm"
        footer={
          <>
            <button type="button" className="btn-outline" onClick={() => setReplyTarget(null)}>{t('common.cancel')}</button>
            <button type="button" className="btn-primary" onClick={sendReply} disabled={busy === 'reply' || !replyText.trim()}>
              {busy === 'reply' && <Spinner className="h-4 w-4" />}{t('admin.sendReply')}
            </button>
          </>
        }
      >
        {replyTarget && (
          <div className="space-y-4">
            <div className="rounded-xl bg-stone-50 p-3 text-sm dark:bg-white/5">
              <p className="flex items-center gap-1.5 font-semibold">{replyTarget.user_name} · <Stars value={replyTarget.rating} className="h-3.5 w-3.5" /></p>
              <p className="mt-1 text-stone-600 dark:text-stone-300">{replyTarget.comment || '—'}</p>
            </div>
            <Field label={t('admin.reply')} htmlFor="reply-text">
              <textarea id="reply-text" rows={3} className="input" value={replyText} onChange={(e) => setReplyText(e.target.value)} maxLength={2000} />
            </Field>
          </div>
        )}
      </Modal>

      <ConfirmDialog open={Boolean(deleteTarget)} message={t('common.confirmDelete')} loading={busy === 'delete'} onCancel={() => setDeleteTarget(null)} onConfirm={remove} />
    </div>
  );
}
