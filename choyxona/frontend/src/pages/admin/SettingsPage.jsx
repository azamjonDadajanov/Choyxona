import { useEffect, useState } from 'react';
import toast from 'react-hot-toast';
import api, { getErrorMessage } from '../../api/client';
import { useI18n } from '../../contexts/I18nContext';
import useApi from '../../hooks/useApi';
import { ErrorState, Field, Skeleton, Spinner } from '../../components/ui';
import Select from '../../components/Select';

const DAYS = ['Du', 'Se', 'Ch', 'Pa', 'Ju', 'Sh', 'Ya'];

export default function SettingsPage() {
  const { t } = useI18n();
  const { data: restaurant, loading, error, reload } = useApi('/restaurants/current/');
  const [form, setForm] = useState(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (restaurant) {
      setForm({
        name: restaurant.name || '',
        description: restaurant.description || '',
        address: restaurant.address || '',
        phone: restaurant.phone || '',
        email: restaurant.email || '',
        logo_url: restaurant.logo_url || '',
        working_hours_open: String(restaurant.working_hours_open || '09:00').slice(0, 5),
        working_hours_close: String(restaurant.working_hours_close || '23:00').slice(0, 5),
        working_days: restaurant.working_hours?.days || [0, 1, 2, 3, 4, 5, 6],
        currency: restaurant.currency || 'UZS',
        service_fee_percent: restaurant.service_fee_percent || '0',
        is_active: Boolean(restaurant.is_active),
      });
    }
  }, [restaurant]);

  if (loading && !form) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-9 w-64" />
        <Skeleton className="h-96 w-full rounded-2xl" />
      </div>
    );
  }
  if (error || !form) return <div className="card"><ErrorState message={error || 'Error'} onRetry={reload} /></div>;

  const update = (field) => (event) => setForm((prev) => ({ ...prev, [field]: event.target.value }));

  const toggleDay = (day) => {
    setForm((prev) => ({
      ...prev,
      working_days: prev.working_days.includes(day)
        ? prev.working_days.filter((value) => value !== day)
        : [...prev.working_days, day].sort(),
    }));
  };

  const save = async (event) => {
    event.preventDefault();
    setBusy(true);
    try {
      await api.patch('/restaurants/current/', {
        ...form,
        service_fee_percent: form.service_fee_percent || '0',
      });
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
      <div>
        <h1 className="font-display text-3xl font-extrabold">{t('admin.settingsTitle')}</h1>
        <p className="mt-1 text-sm text-stone-500 dark:text-stone-400">{restaurant?.name}</p>
      </div>
      <form onSubmit={save} className="grid gap-6 lg:grid-cols-[1.2fr_.8fr]">
        <div className="card space-y-4 p-6">
          <h2 className="font-display text-xl font-bold">{t('common.description')}</h2>
          <Field label={t('common.name')} htmlFor="r-name" required>
            <input id="r-name" className="input" value={form.name} onChange={update('name')} required />
          </Field>
          <Field label={t('common.description')} htmlFor="r-desc">
            <textarea id="r-desc" rows={3} className="input" value={form.description} onChange={update('description')} />
          </Field>
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label={t('customer.address')} htmlFor="r-address"><input id="r-address" className="input" value={form.address} onChange={update('address')} /></Field>
            <Field label={t('common.phone')} htmlFor="r-phone"><input id="r-phone" className="input" value={form.phone} onChange={update('phone')} /></Field>
            <Field label={t('common.email')} htmlFor="r-email"><input id="r-email" type="email" className="input" value={form.email} onChange={update('email')} /></Field>
            <Field label={t('admin.logoUrl')} htmlFor="r-logo"><input id="r-logo" type="url" className="input" value={form.logo_url} onChange={update('logo_url')} placeholder="https://..." /></Field>
          </div>
        </div>

        <div className="space-y-6">
          <div className="card space-y-4 p-6">
            <h2 className="font-display text-xl font-bold">{t('admin.workingHours')}</h2>
            <div className="grid grid-cols-2 gap-3">
              <Field label={t('customer.startTime')} htmlFor="r-open"><input id="r-open" type="time" className="input" value={form.working_hours_open} onChange={update('working_hours_open')} /></Field>
              <Field label={t('customer.endTime')} htmlFor="r-close"><input id="r-close" type="time" className="input" value={form.working_hours_close} onChange={update('working_hours_close')} /></Field>
            </div>
            <div>
              <p className="label">{t('admin.workingDays')}</p>
              <div className="flex flex-wrap gap-1.5">
                {DAYS.map((label, index) => (
                  <button
                    key={label}
                    type="button"
                    onClick={() => toggleDay(index)}
                    aria-pressed={form.working_days.includes(index)}
                    className={`h-10 w-11 rounded-xl text-xs font-bold transition ${form.working_days.includes(index) ? 'bg-accent-700 text-white' : 'bg-stone-100 text-stone-500 dark:bg-white/5 dark:text-stone-400'}`}
                  >
                    {label}
                  </button>
                ))}
              </div>
            </div>
          </div>

          <div className="card space-y-4 p-6">
            <h2 className="font-display text-xl font-bold">{t('nav.settings')}</h2>
            <div className="grid grid-cols-2 gap-3">
              <Field label={t('admin.currency')} htmlFor="r-currency">
                <Select id="r-currency" className="input" value={form.currency} onChange={update('currency')}>
                  <option value="UZS">UZS</option>
                  <option value="USD">USD</option>
                </Select>
              </Field>
              <Field label={t('admin.serviceFee')} htmlFor="r-fee">
                <input id="r-fee" type="number" min="0" max="100" step="0.01" className="input" value={form.service_fee_percent} onChange={update('service_fee_percent')} />
              </Field>
            </div>
            <label className="flex items-center gap-2 text-sm font-medium">
              <input type="checkbox" className="h-4 w-4 rounded border-stone-300 text-accent-600" checked={form.is_active} onChange={(e) => setForm((prev) => ({ ...prev, is_active: e.target.checked }))} />
              {t('common.active')}
            </label>
            <button type="submit" className="btn-primary w-full" disabled={busy}>
              {busy && <Spinner className="h-4 w-4" />}
              {t('common.save')}
            </button>
          </div>
        </div>
      </form>
    </div>
  );
}
