import { useMemo, useState } from 'react';
import toast from 'react-hot-toast';
import api, { getErrorMessage } from '../../api/client';
import { useI18n } from '../../contexts/I18nContext';
import useApi from '../../hooks/useApi';
import { EmptyState, ErrorState, Field, Modal, Pagination, Spinner, StatusBadge, TableSkeleton } from '../../components/ui';
import Select from '../../components/Select';
import { formatDate, formatMoney, todayISO } from '../../lib/format';

function NewPaymentModal({ open, onClose, onCreated }) {
  const { t } = useI18n();
  const { data: ordersData } = useApi('/orders/?page_size=100&ordering=-created_at', [], { skip: !open });
  const [form, setForm] = useState({ order: '', amount: '', method: 'CASH', note: '' });
  const [busy, setBusy] = useState(false);
  const orders = (ordersData?.results || []).filter(
    (order) => !['CANCELLED', 'REJECTED'].includes(order.status) && Number(order.remaining_amount) > 0,
  );
  const selectedOrder = orders.find((order) => String(order.id) === String(form.order));

  const submit = async () => {
    if (!form.order || !Number(form.amount)) { toast.error(t('admin.amount')); return; }
    setBusy(true);
    try {
      await api.post('/payments/', { order: Number(form.order), amount: form.amount, method: form.method, note: form.note });
      toast.success(t('admin.paymentSuccess'));
      setForm({ order: '', amount: '', method: 'CASH', note: '' });
      onCreated();
      onClose();
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={t('admin.collectPayment')}
      size="sm"
      footer={
        <>
          <button type="button" className="btn-outline" onClick={onClose}>{t('common.cancel')}</button>
          <button type="button" className="btn-primary" onClick={submit} disabled={busy}>{busy && <Spinner className="h-4 w-4" />}{t('common.save')}</button>
        </>
      }
    >
      <div className="space-y-4">
        <Field label={t('customer.orderNumber')} htmlFor="pay-order" required>
          <Select
            id="pay-order"
            className="input"
            value={form.order}
            onChange={(e) => {
              const order = orders.find((entry) => String(entry.id) === e.target.value);
              setForm((p) => ({ ...p, order: e.target.value, amount: order ? order.remaining_amount : '' }));
            }}
          >
            <option value="">—</option>
            {orders.map((order) => (
              <option key={order.id} value={order.id}>#{order.id} · {order.customer_name || '—'} · {t('customer.remaining')}: {Number(order.remaining_amount).toLocaleString('ru-RU')}</option>
            ))}
          </Select>
        </Field>
        {selectedOrder && <p className="text-xs text-stone-500 dark:text-stone-400">{t('common.total')}: {formatMoney(selectedOrder.total_amount, 'UZS')} · {t('customer.paid')}: {formatMoney(selectedOrder.paid_amount, 'UZS')}</p>}
        <Field label={t('admin.amount')} htmlFor="pay-amount" required>
          <input id="pay-amount" type="number" min="0.01" step="0.01" className="input" value={form.amount} onChange={(e) => setForm((p) => ({ ...p, amount: e.target.value }))} />
        </Field>
        <Field label={t('admin.method')} htmlFor="pay-method">
          <Select id="pay-method" className="input" value={form.method} onChange={(e) => setForm((p) => ({ ...p, method: e.target.value }))}>
            <option value="CASH">{t('admin.cash')}</option>
            <option value="CARD">{t('admin.card')}</option>
          </Select>
        </Field>
        <Field label={t('common.comment')} htmlFor="pay-note">
          <input id="pay-note" className="input" value={form.note} onChange={(e) => setForm((p) => ({ ...p, note: e.target.value }))} maxLength={255} />
        </Field>
      </div>
    </Modal>
  );
}

function NewRefundModal({ open, onClose, onCreated }) {
  const { t } = useI18n();
  const { data: paymentsData } = useApi('/payments/?page_size=100', [], { skip: !open });
  const [form, setForm] = useState({ payment: '', amount: '', reason: '' });
  const [busy, setBusy] = useState(false);
  const payments = (paymentsData?.results || []).filter((payment) => Number(payment.refundable_amount) > 0);
  const selected = payments.find((payment) => String(payment.id) === String(form.payment));

  const submit = async () => {
    if (!form.payment || !Number(form.amount) || !form.reason.trim()) { toast.error(t('common.errorTitle')); return; }
    setBusy(true);
    try {
      await api.post('/refunds/', { payment: Number(form.payment), amount: form.amount, reason: form.reason.trim() });
      toast.success(t('admin.refundSuccess'));
      setForm({ payment: '', amount: '', reason: '' });
      onCreated();
      onClose();
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={t('admin.createRefund')}
      size="sm"
      footer={
        <>
          <button type="button" className="btn-outline" onClick={onClose}>{t('common.cancel')}</button>
          <button type="button" className="btn-danger" onClick={submit} disabled={busy}>{busy && <Spinner className="h-4 w-4" />}{t('common.confirm')}</button>
        </>
      }
    >
      <div className="space-y-4">
        <Field label={t('nav.payments')} htmlFor="ref-payment" required>
          <Select
            id="ref-payment"
            className="input"
            value={form.payment}
            onChange={(e) => {
              const payment = payments.find((entry) => String(entry.id) === e.target.value);
              setForm((p) => ({ ...p, payment: e.target.value, amount: payment ? payment.refundable_amount : '' }));
            }}
          >
            <option value="">—</option>
            {payments.map((payment) => (
              <option key={payment.id} value={payment.id}>#{payment.id} · {t('customer.orderNumber')} #{payment.order} · {formatMoney(payment.refundable_amount, 'UZS')}</option>
            ))}
          </Select>
        </Field>
        {selected && <p className="text-xs text-stone-500 dark:text-stone-400">{t('admin.amount')}: {formatMoney(selected.amount, 'UZS')} · {t('admin.refunds')}: {formatMoney(selected.refunded_amount, 'UZS')}</p>}
        <Field label={t('admin.amount')} htmlFor="ref-amount" required>
          <input id="ref-amount" type="number" min="0.01" step="0.01" className="input" value={form.amount} onChange={(e) => setForm((p) => ({ ...p, amount: e.target.value }))} />
        </Field>
        <Field label={t('admin.reason')} htmlFor="ref-reason" required>
          <textarea id="ref-reason" rows={2} className="input" value={form.reason} onChange={(e) => setForm((p) => ({ ...p, reason: e.target.value }))} maxLength={255} />
        </Field>
      </div>
    </Modal>
  );
}

export default function PaymentsPage() {
  const { t } = useI18n();
  const [tab, setTab] = useState('payments');
  const [method, setMethod] = useState('');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [page, setPage] = useState(1);
  const [payOpen, setPayOpen] = useState(false);
  const [refundOpen, setRefundOpen] = useState(false);
  const [refundPage, setRefundPage] = useState(1);

  const query = useMemo(() => {
    const params = new URLSearchParams({ page: String(page), page_size: '10' });
    if (method) params.set('method', method);
    if (dateFrom) params.set('date_from', dateFrom);
    if (dateTo) params.set('date_to', dateTo);
    return params.toString();
  }, [page, method, dateFrom, dateTo]);

  const { data, loading, error, reload } = useApi(`/payments/?${query}`, [query]);
  const { data: refundsData, loading: refundsLoading, reload: reloadRefunds } = useApi(`/refunds/?page=${refundPage}&page_size=10`, [refundPage]);
  const rows = data?.results || [];
  const refunds = refundsData?.results || [];

  const reloadAll = () => {
    reload(true);
    reloadRefunds(true);
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-3xl font-extrabold">{t('nav.payments')}</h1>
          <p className="mt-1 text-sm text-stone-500 dark:text-stone-400">{data?.count ?? 0} {t('nav.payments')} · {refundsData?.count ?? 0} {t('admin.refunds')}</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button type="button" className="btn-outline" onClick={() => setRefundOpen(true)}>{t('admin.createRefund')}</button>
          <button type="button" className="btn-primary" onClick={() => setPayOpen(true)}>+ {t('admin.collectPayment')}</button>
        </div>
      </div>

      <div className="flex gap-2">
        {['payments', 'refunds'].map((key) => (
          <button key={key} type="button" onClick={() => setTab(key)} className={`rounded-xl px-4 py-2 text-sm font-semibold ${tab === key ? 'bg-accent-700 text-white' : 'bg-white text-stone-600 ring-1 ring-stone-200 dark:bg-white/5 dark:text-stone-300 dark:ring-white/10'}`}>
            {key === 'payments' ? t('nav.payments') : t('admin.refunds')}
          </button>
        ))}
      </div>

      {tab === 'payments' ? (
        <>
          <div className="card flex flex-col gap-3 p-4 sm:flex-row">
            <Select className="input sm:w-44" value={method} onChange={(e) => { setMethod(e.target.value); setPage(1); }} aria-label={t('admin.method')}>
              <option value="">{t('common.all')}</option>
              <option value="CASH">{t('admin.cash')}</option>
              <option value="CARD">{t('admin.card')}</option>
            </Select>
            <input type="date" className="input sm:w-44" value={dateFrom} onChange={(e) => { setDateFrom(e.target.value); setPage(1); }} aria-label={t('common.from')} />
            <input type="date" className="input sm:w-44" value={dateTo} onChange={(e) => { setDateTo(e.target.value); setPage(1); }} aria-label={t('common.to')} />
            <button type="button" className="btn-ghost btn-sm" onClick={() => { setMethod(''); setDateFrom(''); setDateTo(''); setPage(1); }}>{t('common.reset')}</button>
          </div>
          <div className="card overflow-hidden">
            {loading && !data ? <TableSkeleton rows={6} /> : error ? <ErrorState message={error} onRetry={reload} /> : rows.length === 0 ? (
              <EmptyState icon="creditCard" title={t('admin.noPayments')} />
            ) : (
              <div className={`table-wrap ${loading ? 'opacity-60' : ''}`}>
                <table className="data-table">
                  <thead><tr><th>#</th><th>{t('customer.orderNumber')}</th><th>{t('customer.contactName')}</th><th className="text-right">{t('admin.amount')}</th><th>{t('admin.method')}</th><th className="text-right">{t('admin.refunds')}</th><th>{t('admin.staff')}</th><th>{t('common.time')}</th></tr></thead>
                  <tbody>
                    {rows.map((payment) => (
                      <tr key={payment.id}>
                        <td className="font-semibold">#{payment.id}</td>
                        <td>#{payment.order} <span className="text-xs text-stone-400">({formatMoney(payment.order_total, 'UZS')})</span></td>
                        <td>{payment.customer_name || '—'}</td>
                        <td className="text-right font-semibold text-emerald-700 dark:text-emerald-300">{formatMoney(payment.amount, 'UZS')}</td>
                        <td><span className={`badge ${payment.method === 'CASH' ? 'bg-emerald-100 text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-300' : 'bg-blue-100 text-blue-700 dark:bg-blue-500/15 dark:text-blue-300'}`}>{t(`status.${payment.method}`)}</span></td>
                        <td className="text-right">{Number(payment.refunded_amount) > 0 ? <span className="text-red-600 dark:text-red-400">−{formatMoney(payment.refunded_amount, 'UZS')}</span> : '—'}</td>
                        <td className="text-xs">{payment.created_by_name || '—'}</td>
                        <td className="whitespace-nowrap text-xs text-stone-500 dark:text-stone-400">{formatDate(payment.created_at, true)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
            <Pagination page={data?.page || 1} pages={data?.pages || 1} onChange={setPage} />
          </div>
        </>
      ) : (
        <div className="card overflow-hidden">
          {refundsLoading && !refundsData ? <TableSkeleton rows={5} /> : refunds.length === 0 ? (
            <EmptyState icon="refund" title={t('common.empty')} />
          ) : (
            <div className="table-wrap">
              <table className="data-table">
                <thead><tr><th>#</th><th>{t('nav.payments')}</th><th>{t('customer.orderNumber')}</th><th className="text-right">{t('admin.amount')}</th><th>{t('admin.reason')}</th><th>{t('admin.staff')}</th><th>{t('common.time')}</th></tr></thead>
                <tbody>
                  {refunds.map((refund) => (
                    <tr key={refund.id}>
                      <td className="font-semibold">#{refund.id}</td>
                      <td>#{refund.payment} <span className="text-xs text-stone-400">({t(`status.${refund.payment_method.toUpperCase()}`)})</span></td>
                      <td>#{refund.order}</td>
                      <td className="text-right font-semibold text-red-600 dark:text-red-400">−{formatMoney(refund.amount, 'UZS')}</td>
                      <td>{refund.reason}</td>
                      <td className="text-xs">{refund.created_by_name || '—'}</td>
                      <td className="whitespace-nowrap text-xs text-stone-500 dark:text-stone-400">{formatDate(refund.created_at, true)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          <Pagination page={refundsData?.page || 1} pages={refundsData?.pages || 1} onChange={setRefundPage} />
        </div>
      )}

      <NewPaymentModal open={payOpen} onClose={() => setPayOpen(false)} onCreated={reloadAll} />
      <NewRefundModal open={refundOpen} onClose={() => setRefundOpen(false)} onCreated={reloadAll} />
    </div>
  );
}
