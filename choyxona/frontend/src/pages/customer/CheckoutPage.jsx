import { useMemo, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import toast from 'react-hot-toast';
import api, { getErrorMessage } from '../../api/client';
import { useAuth } from '../../contexts/AuthContext';
import { useCart } from '../../contexts/CartContext';
import { useI18n } from '../../contexts/I18nContext';
import useApi from '../../hooks/useApi';
import { Field, Spinner } from '../../components/ui';
import Icon from '../../components/Icon';
import Select from '../../components/Select';
import { formatMoney, localDateTimeInput, uuid } from '../../lib/format';

export default function CheckoutPage() {
  const { t } = useI18n();
  const { user } = useAuth();
  const { items, subtotal, clearCart } = useCart();
  const navigate = useNavigate();
  const { data: restaurant } = useApi('/restaurants/current/');
  const { data: tablesData } = useApi('/tables/?is_active=true&page_size=100');
  const [orderType, setOrderType] = useState('TAKEAWAY');
  const [form, setForm] = useState({
    table: '',
    scheduled_at: localDateTimeInput(2),
    customer_name: user?.full_name || '',
    customer_phone: user?.phone || '',
    comment: '',
  });
  const [errors, setErrors] = useState({});
  const [submitting, setSubmitting] = useState(false);
  const idempotencyKey = useMemo(() => uuid(), []);
  const currency = restaurant?.currency || 'UZS';
  const tables = (tablesData?.results || []).filter((table) => ['FREE', 'RESERVED'].includes(table.status));
  const feePercent = Number(restaurant?.service_fee_percent || 0);
  const fee = Math.round((subtotal * feePercent) / 100);
  const total = subtotal + fee;

  if (items.length === 0) {
    return (
      <div className="container-x py-16">
        <div className="card mx-auto max-w-lg px-6 py-14 text-center">
          <h1 className="font-display text-3xl font-extrabold">{t('customer.emptyCart')}</h1>
          <p className="mt-2 text-stone-500 dark:text-stone-400">{t('customer.emptyCartText')}</p>
          <Link to="/menu" className="btn-primary mt-6">{t('customer.browseMenu')}</Link>
        </div>
      </div>
    );
  }

  const update = (field) => (event) => setForm((prev) => ({ ...prev, [field]: event.target.value }));

  const validate = () => {
    const next = {};
    if (!form.customer_name.trim()) next.customer_name = t('common.name');
    if (!form.customer_phone.trim() || form.customer_phone.replace(/\D/g, '').length < 7) next.customer_phone = t('common.phone');
    if (orderType === 'DINE_IN' && !form.table) next.table = t('customer.selectTable');
    if (orderType === 'PREORDER' && !form.scheduled_at) next.scheduled_at = t('customer.preorderTime');
    setErrors(next);
    return Object.keys(next).length === 0;
  };

  const onSubmit = async (event) => {
    event.preventDefault();
    if (!validate()) return;
    setSubmitting(true);
    try {
      const payload = {
        order_type: orderType,
        items: items.map((item) => ({ menu_item: item.menu_item, quantity: item.quantity, comment: item.comment || '' })),
        customer_name: form.customer_name.trim(),
        customer_phone: form.customer_phone.trim(),
        comment: form.comment.trim(),
        idempotency_key: idempotencyKey,
      };
      if (orderType === 'DINE_IN') payload.table = Number(form.table);
      if (orderType === 'PREORDER') payload.scheduled_at = new Date(form.scheduled_at).toISOString();
      const res = await api.post('/orders/', payload);
      clearCart();
      toast.success(t('customer.orderSuccess'));
      navigate(`/track/${res.data.id}`);
    } catch (error) {
      toast.error(getErrorMessage(error));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="container-x py-10">
      <h1 className="font-display text-4xl font-extrabold">{t('customer.checkout')}</h1>
      <form onSubmit={onSubmit} className="mt-8 grid gap-8 lg:grid-cols-[1.3fr_.7fr]" noValidate>
        <div className="space-y-6">
          <div className="card p-6">
            <h2 className="font-display text-xl font-bold">{t('customer.orderType')}</h2>
            <div className="mt-4 grid gap-3 sm:grid-cols-3">
              {[
                { value: 'TAKEAWAY', label: t('customer.takeaway'), icon: 'takeaway' },
                { value: 'DINE_IN', label: t('customer.dineIn'), icon: 'utensils' },
                { value: 'PREORDER', label: t('customer.preorder'), icon: 'clock' },
              ].map((option) => (
                <button
                  key={option.value}
                  type="button"
                  onClick={() => setOrderType(option.value)}
                  className={`flex flex-col items-center gap-1 rounded-2xl border-2 px-4 py-4 text-sm font-semibold transition ${
                    orderType === option.value
                      ? 'border-accent-600 bg-accent-50 text-accent-800 dark:bg-accent-500/10 dark:text-accent-200'
                      : 'border-stone-200 hover:border-accent-300 dark:border-white/10'
                  }`}
                  aria-pressed={orderType === option.value}
                >
                  <Icon name={option.icon} className="h-6 w-6" />
                  {option.label}
                </button>
              ))}
            </div>

            {orderType === 'DINE_IN' && (
              <div className="mt-5">
                <Field label={t('customer.selectTable')} htmlFor="table" required error={errors.table}>
                  <Select id="table" value={form.table} onChange={update('table')}>
                    <option value="">— {t('customer.selectTable')} —</option>
                    {tables.map((table) => (
                      <option key={table.id} value={table.id}>
                        №{table.number} · {table.capacity} {t('customer.guests')} · {table.table_type_display || table.table_type}
                      </option>
                    ))}
                  </Select>
                </Field>
                {tables.length === 0 && <p className="mt-2 text-xs text-amber-600">{t('customer.noTables')}</p>}
              </div>
            )}
            {orderType === 'PREORDER' && (
              <div className="mt-5">
                <Field label={t('customer.preorderTime')} htmlFor="scheduled_at" required error={errors.scheduled_at}>
                  <input id="scheduled_at" type="datetime-local" className="input" value={form.scheduled_at} min={localDateTimeInput(0)} onChange={update('scheduled_at')} />
                </Field>
              </div>
            )}
          </div>

          <div className="card p-6">
            <h2 className="font-display text-xl font-bold">{t('customer.contactName')}</h2>
            <div className="mt-4 grid gap-4 sm:grid-cols-2">
              <Field label={t('customer.contactName')} htmlFor="customer_name" required error={errors.customer_name}>
                <input id="customer_name" className="input" value={form.customer_name} onChange={update('customer_name')} />
              </Field>
              <Field label={t('common.phone')} htmlFor="customer_phone" required error={errors.customer_phone}>
                <input id="customer_phone" type="tel" className="input" value={form.customer_phone} onChange={update('customer_phone')} placeholder="+998 90 123 45 67" />
              </Field>
            </div>
            <div className="mt-4">
              <Field label={t('customer.orderNotes')} htmlFor="comment">
                <textarea id="comment" rows={3} className="input" value={form.comment} onChange={update('comment')} maxLength={500} />
              </Field>
            </div>
          </div>
        </div>

        <aside className="card h-fit p-6 lg:sticky lg:top-24">
          <h2 className="font-display text-xl font-bold">{t('customer.orderSummary')}</h2>
          <ul className="mt-4 space-y-3">
            {items.map((item) => (
              <li key={`${item.menu_item}-${item.comment}`} className="flex items-start justify-between gap-3 text-sm">
                <span className="min-w-0">
                  <span className="font-semibold">{item.quantity}×</span> {item.name}
                  {item.comment && <span className="block text-xs text-stone-500 dark:text-stone-400">“{item.comment}”</span>}
                </span>
                <span className="shrink-0 font-medium">{formatMoney(Number(item.price) * item.quantity, currency)}</span>
              </li>
            ))}
          </ul>
          <div className="mt-4 space-y-2 border-t border-stone-200 pt-4 text-sm dark:border-white/10">
            <div className="flex justify-between"><span className="text-stone-500 dark:text-stone-400">{t('customer.subtotalLabel')}</span><span>{formatMoney(subtotal, currency)}</span></div>
            <div className="flex justify-between"><span className="text-stone-500 dark:text-stone-400">{t('customer.serviceFee')}</span><span>{formatMoney(fee, currency)}</span></div>
            <div className="flex justify-between border-t border-stone-200 pt-3 font-bold dark:border-white/10">
              <span>{t('common.total')}</span>
              <span className="font-display text-xl text-accent-800 dark:text-accent-300">{formatMoney(total, currency)}</span>
            </div>
          </div>
          <button type="submit" className="btn-accent mt-6 w-full py-3" disabled={submitting}>
            {submitting && <Spinner className="h-4 w-4" />}
            {t('customer.placeOrder')}
          </button>
          <p className="mt-3 text-center text-xs text-stone-500 dark:text-stone-400">{t('customer.paymentInfo')}: {t('customer.cash')} / {t('customer.card')}</p>
        </aside>
      </form>
    </div>
  );
}
