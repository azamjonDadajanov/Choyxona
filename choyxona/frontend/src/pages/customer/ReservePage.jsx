import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import toast from 'react-hot-toast';
import api, { getErrorMessage } from '../../api/client';
import { useAuth } from '../../contexts/AuthContext';
import { useI18n } from '../../contexts/I18nContext';
import useApi from '../../hooks/useApi';
import { Field, Spinner } from '../../components/ui';
import Icon from '../../components/Icon';
import { formatTime, todayISO } from '../../lib/format';

export default function ReservePage() {
  const { t } = useI18n();
  const { user } = useAuth();
  const { data: restaurant } = useApi('/restaurants/current/');
  const [form, setForm] = useState({
    date: todayISO(1),
    start_time: '18:00',
    end_time: '20:00',
    guests: 2,
    table: '',
    customer_name: user?.full_name || '',
    customer_phone: user?.phone || '',
    note: '',
  });
  const [errors, setErrors] = useState({});
  const [submitting, setSubmitting] = useState(false);
  const [success, setSuccess] = useState(null);

  const availabilityQuery = useMemo(() => {
    if (!form.date || !form.start_time || !form.end_time || !form.guests) return '';
    if (form.end_time <= form.start_time) return '';
    const params = new URLSearchParams({
      date: form.date,
      start_time: form.start_time,
      end_time: form.end_time,
      guests: String(form.guests),
    });
    return params.toString();
  }, [form.date, form.start_time, form.end_time, form.guests]);

  const { data: tables, loading: tablesLoading, error: tablesError, reload: reloadTables } = useApi(
    `/tables/available/?${availabilityQuery}`,
    [availabilityQuery],
    { skip: !availabilityQuery },
  );

  useEffect(() => {
    if (form.table && tables && !tables.some((table) => String(table.id) === String(form.table))) {
      setForm((prev) => ({ ...prev, table: '' }));
    }
  }, [tables, form.table]);

  const update = (field) => (event) => setForm((prev) => ({ ...prev, [field]: event.target.value }));
  const availableTables = Array.isArray(tables) ? tables : [];

  const validate = () => {
    const next = {};
    if (!form.date) next.date = t('common.date');
    if (!form.start_time || !form.end_time || form.end_time <= form.start_time) next.end_time = '—';
    if (!form.table) next.table = t('customer.chooseTable');
    if (!form.customer_name.trim()) next.customer_name = t('common.name');
    if (!form.customer_phone.trim() || form.customer_phone.replace(/\D/g, '').length < 7) next.customer_phone = t('common.phone');
    setErrors(next);
    return Object.keys(next).length === 0;
  };

  const onSubmit = async (event) => {
    event.preventDefault();
    if (!validate()) return;
    setSubmitting(true);
    try {
      const res = await api.post('/reservations/', {
        ...form,
        table: Number(form.table),
        guests: Number(form.guests),
        customer_name: form.customer_name.trim(),
        customer_phone: form.customer_phone.trim(),
      });
      setSuccess(res.data);
      toast.success(t('customer.reservationSuccess'));
    } catch (error) {
      toast.error(getErrorMessage(error));
      reloadTables(true);
    } finally {
      setSubmitting(false);
    }
  };

  if (success) {
    return (
      <div className="container-x py-16">
        <div className="card mx-auto max-w-lg px-6 py-12 text-center">
          <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-full bg-emerald-100 text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-300">
            <Icon name="check" className="h-8 w-8" />
          </div>
          <h1 className="font-display text-3xl font-extrabold">{t('customer.reservationSuccess')}</h1>
          <p className="mt-3 text-sm text-stone-600 dark:text-stone-300">
            {success.date} · {formatTime(success.start_time)}–{formatTime(success.end_time)} · №{success.table_number} · {success.guests} {t('customer.guests')}
          </p>
          <div className="mt-2 inline-flex"><span className="badge bg-amber-100 text-amber-800">{t(`status.${success.status}`)}</span></div>
          <div className="mt-7 flex flex-wrap justify-center gap-3">
            <Link to="/account?tab=reservations" className="btn-primary">{t('customer.myReservations')}</Link>
            <button type="button" className="btn-outline" onClick={() => setSuccess(null)}>{t('customer.bookTable')}</button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="container-x py-10 sm:py-14">
      <header className="mb-8 max-w-2xl">
        <p className="text-sm font-bold uppercase tracking-widest text-accent-600 dark:text-accent-400">Choyxona</p>
        <h1 className="mt-1 font-display text-4xl font-extrabold">{t('customer.reserveTitle')}</h1>
        <p className="mt-2 text-stone-500 dark:text-stone-400">
          {t('customer.reserveSubtitle')}
          {restaurant?.working_hours && ` · ${restaurant.working_hours.open} – ${restaurant.working_hours.close}`}
        </p>
      </header>

      <form onSubmit={onSubmit} className="grid gap-8 lg:grid-cols-[1fr_.9fr]" noValidate>
        <div className="card space-y-5 p-6">
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label={t('common.date')} htmlFor="date" required error={errors.date}>
              <input id="date" type="date" className="input" min={todayISO(0)} value={form.date} onChange={update('date')} />
            </Field>
            <Field label={t('customer.guests')} htmlFor="guests" required>
              <input id="guests" type="number" min="1" max="100" className="input" value={form.guests} onChange={update('guests')} />
            </Field>
            <Field label={t('customer.startTime')} htmlFor="start_time" required>
              <input id="start_time" type="time" className="input" value={form.start_time} onChange={update('start_time')} />
            </Field>
            <Field label={t('customer.endTime')} htmlFor="end_time" required error={errors.end_time}>
              <input id="end_time" type="time" className="input" value={form.end_time} onChange={update('end_time')} />
            </Field>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label={t('customer.contactName')} htmlFor="customer_name" required error={errors.customer_name}>
              <input id="customer_name" className="input" value={form.customer_name} onChange={update('customer_name')} />
            </Field>
            <Field label={t('common.phone')} htmlFor="customer_phone" required error={errors.customer_phone}>
              <input id="customer_phone" type="tel" className="input" value={form.customer_phone} onChange={update('customer_phone')} />
            </Field>
          </div>
          <Field label={t('common.comment')} htmlFor="note">
            <textarea id="note" rows={2} className="input" maxLength={255} value={form.note} onChange={update('note')} placeholder={t('common.optional')} />
          </Field>
        </div>

        <div className="card p-6">
          <h2 className="font-display text-xl font-bold">{t('customer.availableTables')}</h2>
          {errors.table && <p className="mt-2 text-sm font-medium text-red-600">{t('customer.chooseTable')}</p>}
          {!availabilityQuery ? (
            <p className="mt-3 text-sm text-stone-500 dark:text-stone-400">{t('common.time')}: {form.start_time} – {form.end_time}</p>
          ) : tablesLoading ? (
            <div className="mt-5 flex items-center gap-2 text-sm text-stone-500"><Spinner className="h-4 w-4" /> {t('common.loading')}</div>
          ) : tablesError ? (
            <p className="mt-4 text-sm text-red-600">{tablesError}</p>
          ) : availableTables.length === 0 ? (
            <p className="mt-4 rounded-xl bg-amber-50 p-4 text-sm text-amber-800 dark:bg-amber-500/10 dark:text-amber-300">{t('customer.noTables')}</p>
          ) : (
            <div className="mt-4 grid gap-3 sm:grid-cols-2">
              {availableTables.map((table) => (
                <button
                  key={table.id}
                  type="button"
                  onClick={() => setForm((prev) => ({ ...prev, table: String(table.id) }))}
                  className={`rounded-2xl border-2 p-4 text-left transition ${
                    String(form.table) === String(table.id)
                      ? 'border-accent-600 bg-accent-50 dark:bg-accent-500/10'
                      : 'border-stone-200 hover:border-accent-300 dark:border-white/10'
                  }`}
                  aria-pressed={String(form.table) === String(table.id)}
                >
                  <p className="font-display text-lg font-bold">№{table.number}</p>
                  <p className="mt-1 text-xs text-stone-500 dark:text-stone-400">
                    <span className="inline-flex items-center gap-1"><Icon name="users" className="h-3.5 w-3.5" /> {table.capacity}</span> · {t(`admin.${table.table_type === 'PRIVATE_ROOM' ? 'privateRoom' : table.table_type === 'OUTDOOR' ? 'outdoor' : table.table_type.toLowerCase()}`)}
                  </p>
                  {table.description && <p className="mt-1 text-xs text-stone-500 dark:text-stone-400">{table.description}</p>}
                </button>
              ))}
            </div>
          )}
          <button type="submit" className="btn-accent mt-6 w-full py-3" disabled={submitting}>
            {submitting && <Spinner className="h-4 w-4" />}
            {t('customer.reserveButton')}
          </button>
        </div>
      </form>
    </div>
  );
}
