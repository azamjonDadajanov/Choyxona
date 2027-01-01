import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import toast from 'react-hot-toast';
import api, { getErrorMessage } from '../../api/client';
import useApi from '../../hooks/useApi';
import { useI18n } from '../../contexts/I18nContext';
import { ErrorState, Field, Modal, Skeleton, Spinner, StatusBadge } from '../../components/ui';
import Icon, { Stars } from '../../components/Icon';
import Select from '../../components/Select';
import { formatDate, formatMoney, formatTime } from '../../lib/format';

const STEPS = ['NEW', 'ACCEPTED', 'PREPARING', 'READY', 'SERVED', 'COMPLETED'];

export default function TrackOrderPage() {
  const { id } = useParams();
  const { t } = useI18n();
  const { data: order, loading, error, reload } = useApi(`/orders/${id}/`);
  const { data: myReviews, reload: reloadReviews } = useApi(`/reviews/?order=${id}&mine=true&page_size=50`, [], { skip: !order });
  const [cancelOpen, setCancelOpen] = useState(false);
  const [reason, setReason] = useState('');
  const [busy, setBusy] = useState('');
  const [reviewOpen, setReviewOpen] = useState(false);
  const [reviewForm, setReviewForm] = useState({ target: 'restaurant', rating: 5, comment: '' });

  if (loading) {
    return (
      <div className="container-x space-y-4 py-10">
        <Skeleton className="h-10 w-1/2" />
        <Skeleton className="h-40 w-full rounded-2xl" />
        <Skeleton className="h-64 w-full rounded-2xl" />
      </div>
    );
  }
  if (error || !order) {
    const notFound = !error || /matches the given query|not found|404/i.test(error);
    return (
      <div className="container-x py-10">
        <ErrorState message={notFound ? t('customer.orderNotFound') : error} onRetry={reload} />
      </div>
    );
  }

  const currency = 'UZS';
  const isTerminated = ['CANCELLED', 'REJECTED'].includes(order.status);
  const currentStep = STEPS.indexOf(order.status);
  const canCancel = order.available_actions?.includes('cancel');
  const reviewed = myReviews?.results || [];

  const runAction = async (action, actionReason = '') => {
    setBusy(action);
    try {
      await api.post(`/orders/${order.id}/transition/`, { action, reason: actionReason });
      toast.success(t('common.saved'));
      setCancelOpen(false);
      setReason('');
      reload();
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setBusy('');
    }
  };

  const submitReview = async () => {
    setBusy('review');
    try {
      await api.post('/reviews/', {
        order: order.id,
        menu_item: reviewForm.target === 'restaurant' ? null : Number(reviewForm.target),
        rating: Number(reviewForm.rating),
        comment: reviewForm.comment,
      });
      toast.success(t('common.saved'));
      setReviewForm({ target: 'restaurant', rating: 5, comment: '' });
      reloadReviews();
      setReviewOpen(false);
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setBusy('');
    }
  };

  const uniqueItems = [];
  order.items.forEach((item) => {
    if (item.menu_item && !uniqueItems.some((entry) => entry.menu_item === item.menu_item)) uniqueItems.push(item);
  });

  return (
    <div className="container-x py-8 sm:py-12">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <Link to="/account?tab=orders" className="inline-flex items-center gap-1.5 text-sm font-semibold text-accent-700 hover:underline dark:text-accent-300">
            <Icon name="arrowLeft" className="h-4 w-4" /> {t('customer.myOrders')}
          </Link>
          <h1 className="mt-2 font-display text-4xl font-extrabold">{t('customer.orderNumber')} #{order.id}</h1>
          <p className="mt-1 text-sm text-stone-500 dark:text-stone-400">
            {formatDate(order.created_at, true)} · {t(`customer.${order.order_type === 'DINE_IN' ? 'dineIn' : order.order_type === 'PREORDER' ? 'preorder' : 'takeaway'}`)}{order.table_number ? ` · №${order.table_number}` : ''}
          </p>
        </div>
        <StatusBadge status={order.status} />
      </div>

      {isTerminated ? (
        <div className="mt-6 rounded-2xl border border-red-200 bg-red-50 p-5 text-sm text-red-800 dark:border-red-500/20 dark:bg-red-500/10 dark:text-red-200">
          <p className="font-semibold">{t(`status.${order.status}`)}</p>
          {order.status_reason && <p className="mt-1">{order.status_reason}</p>}
        </div>
      ) : (
        <div className="card mt-6 overflow-x-auto p-6">
          <ol className="flex min-w-[620px] items-center justify-between gap-2">
            {STEPS.map((step, index) => {
              const done = index <= currentStep;
              const active = index === currentStep;
              return (
                <li key={step} className="flex flex-1 flex-col items-center gap-2 text-center">
                  <div className="flex w-full items-center">
                    <span className={`h-1 flex-1 rounded ${index === 0 ? 'opacity-0' : done ? 'bg-accent-600' : 'bg-stone-200 dark:bg-white/10'}`} />
                    <span className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-full text-sm font-bold ${done ? 'bg-accent-700 text-white' : 'bg-stone-200 text-stone-500 dark:bg-white/10 dark:text-stone-400'} ${active ? 'ring-4 ring-accent-200 dark:ring-accent-500/20' : ''}`}>
                      {done && !active ? <Icon name="check" className="h-4 w-4" /> : index + 1}
                    </span>
                    <span className={`h-1 flex-1 rounded ${index === STEPS.length - 1 ? 'opacity-0' : index < currentStep ? 'bg-accent-600' : 'bg-stone-200 dark:bg-white/10'}`} />
                  </div>
                  <span className={`text-xs font-semibold ${done ? 'text-accent-800 dark:text-accent-300' : 'text-stone-400'}`}>{t(`status.${step}`)}</span>
                </li>
              );
            })}
          </ol>
        </div>
      )}

      <div className="mt-8 grid gap-6 lg:grid-cols-[1.3fr_.7fr]">
        <div className="space-y-6">
          <div className="card p-6">
            <h2 className="font-display text-xl font-bold">{t('customer.items')}</h2>
            <ul className="mt-4 divide-y divide-stone-100 dark:divide-white/5">
              {order.items.map((item) => (
                <li key={item.id} className="flex items-start justify-between gap-4 py-3">
                  <div>
                    <p className="font-semibold">{item.quantity}× {item.name}</p>
                    {item.comment && <p className="text-xs text-stone-500 dark:text-stone-400">“{item.comment}”</p>}
                    <p className="mt-0.5 text-xs text-stone-500 dark:text-stone-400">{formatMoney(item.unit_price, currency)}</p>
                  </div>
                  <span className="font-semibold">{formatMoney(item.line_total, currency)}</span>
                </li>
              ))}
            </ul>
            <dl className="mt-4 space-y-2 border-t border-stone-200 pt-4 text-sm dark:border-white/10">
              <div className="flex justify-between"><dt className="text-stone-500 dark:text-stone-400">{t('customer.subtotalLabel')}</dt><dd>{formatMoney(order.subtotal, currency)}</dd></div>
              {Number(order.service_fee) > 0 && <div className="flex justify-between"><dt className="text-stone-500 dark:text-stone-400">{t('customer.serviceFee')}</dt><dd>{formatMoney(order.service_fee, currency)}</dd></div>}
              <div className="flex justify-between border-t border-stone-200 pt-2 text-base font-bold dark:border-white/10"><dt>{t('common.total')}</dt><dd className="font-display text-xl text-accent-800 dark:text-accent-300">{formatMoney(order.total_amount, currency)}</dd></div>
            </dl>
          </div>

          {order.status_history?.length > 0 && (
            <div className="card p-6">
              <h2 className="font-display text-xl font-bold">{t('admin.orderHistory')}</h2>
              <ol className="mt-4 space-y-4">
                {order.status_history.map((entry) => (
                  <li key={entry.id} className="flex gap-3 text-sm">
                    <span className="mt-1.5 h-2.5 w-2.5 shrink-0 rounded-full bg-accent-500" aria-hidden="true" />
                    <div>
                      <p className="font-semibold">{t(`status.${entry.to_status}`)} <span className="font-normal text-stone-400">· {formatDate(entry.created_at, true)}</span></p>
                      {entry.note && <p className="text-xs text-stone-500 dark:text-stone-400">{entry.note}</p>}
                    </div>
                  </li>
                ))}
              </ol>
            </div>
          )}
        </div>

        <aside className="space-y-6">
          <div className="card p-6">
            <h2 className="font-display text-xl font-bold">{t('customer.paymentInfo')}</h2>
            <div className="mt-4 space-y-2 text-sm">
              <div className="flex justify-between"><span className="text-stone-500 dark:text-stone-400">{t('common.status')}</span><StatusBadge status={order.payment_status} /></div>
              <div className="flex justify-between"><span className="text-stone-500 dark:text-stone-400">{t('customer.paid')}</span><span className="font-semibold">{formatMoney(order.paid_amount, currency)}</span></div>
              <div className="flex justify-between"><span className="text-stone-500 dark:text-stone-400">{t('customer.remaining')}</span><span className="font-semibold">{formatMoney(order.remaining_amount, currency)}</span></div>
            </div>
            {order.comment && (
              <div className="mt-4 rounded-xl bg-stone-50 p-3 text-sm dark:bg-white/5">
                <p className="text-xs font-semibold uppercase text-stone-400">{t('customer.orderNotes')}</p>
                <p className="mt-1">{order.comment}</p>
              </div>
            )}
          </div>

          <div className="card space-y-3 p-6">
            {canCancel && (
              <button type="button" className="btn-outline w-full text-red-600 dark:text-red-400" onClick={() => setCancelOpen(true)}>
                {t('customer.cancelOrder')}
              </button>
            )}
            {order.status === 'COMPLETED' && (
              <button type="button" className="btn-accent w-full" onClick={() => setReviewOpen(true)}>
                <Icon name="star" className="h-4 w-4 fill-current" /> {t('customer.reviewOrder')}
              </button>
            )}
            <Link to="/menu" className="btn-ghost w-full">{t('customer.browseMenu')}</Link>
            {order.status === 'COMPLETED' && reviewed.length > 0 && (
              <p className="text-center text-xs text-stone-500 dark:text-stone-400">{reviewed.length} {t('customer.reviews')}</p>
            )}
          </div>
        </aside>
      </div>

      <Modal
        open={cancelOpen}
        onClose={() => setCancelOpen(false)}
        title={t('customer.cancelOrder')}
        size="sm"
        footer={
          <>
            <button type="button" className="btn-outline" onClick={() => setCancelOpen(false)}>{t('common.close')}</button>
            <button type="button" className="btn-danger" disabled={busy === 'cancel'} onClick={() => runAction('cancel', reason)}>
              {busy === 'cancel' && <Spinner className="h-4 w-4" />}
              {t('common.confirm')}
            </button>
          </>
        }
      >
        <Field label={t('customer.cancelReason')} htmlFor="cancel-reason">
          <textarea id="cancel-reason" rows={3} className="input" value={reason} onChange={(event) => setReason(event.target.value)} placeholder={t('common.optional')} />
        </Field>
      </Modal>

      <Modal
        open={reviewOpen}
        onClose={() => setReviewOpen(false)}
        title={t('customer.reviewOrder')}
        footer={
          <>
            <button type="button" className="btn-outline" onClick={() => setReviewOpen(false)}>{t('common.close')}</button>
            <button type="button" className="btn-primary" disabled={busy === 'review'} onClick={submitReview}>
              {busy === 'review' && <Spinner className="h-4 w-4" />}
              {t('customer.submitReview')}
            </button>
          </>
        }
      >
        <div className="space-y-4">
          <Field label={t('customer.items')} htmlFor="review-target">
            <Select id="review-target" value={reviewForm.target} onChange={(event) => setReviewForm((prev) => ({ ...prev, target: event.target.value }))}>
              <option value="restaurant">{t('customer.rateRestaurant')}</option>
              {uniqueItems.map((item) => (
                <option key={item.menu_item} value={item.menu_item}>{t('customer.rateDish')}: {item.name}</option>
              ))}
            </Select>
          </Field>
          <div>
            <p className="label">{t('customer.rateLabel')}</p>
            <div className="flex gap-1.5" role="radiogroup" aria-label={t('customer.rateLabel')}>
              {[1, 2, 3, 4, 5].map((star) => (
                <button
                  key={star}
                  type="button"
                  role="radio"
                  aria-checked={Number(reviewForm.rating) === star}
                  aria-label={`${star} / 5`}
                  onClick={() => setReviewForm((prev) => ({ ...prev, rating: star }))}
                  className={`leading-none transition ${star <= reviewForm.rating ? 'text-amber-400' : 'text-stone-300 dark:text-stone-600'}`}
                >
                  <Icon name="star" className={`h-8 w-8 ${star <= reviewForm.rating ? 'fill-current' : ''}`} />
                </button>
              ))}
            </div>
          </div>
          <Field label={t('common.comment')} htmlFor="review-comment">
            <textarea id="review-comment" rows={3} className="input" value={reviewForm.comment} onChange={(event) => setReviewForm((prev) => ({ ...prev, comment: event.target.value }))} placeholder={t('customer.commentPlaceholder')} maxLength={2000} />
          </Field>
          {reviewed.length > 0 && (
            <div className="rounded-xl bg-stone-50 p-3 text-xs text-stone-500 dark:bg-white/5 dark:text-stone-400">
              {reviewed.map((review) => (
                <p key={review.id} className="flex items-center gap-1.5">
                  <Icon name="check" className="h-3.5 w-3.5" /> {review.menu_item_name || t('customer.rateRestaurant')} <Stars value={review.rating} className="h-3 w-3" />
                </p>
              ))}
            </div>
          )}
        </div>
      </Modal>
    </div>
  );
}
