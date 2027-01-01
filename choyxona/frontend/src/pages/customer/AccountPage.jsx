import { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import toast from 'react-hot-toast';
import api, { getErrorMessage } from '../../api/client';
import { useAuth } from '../../contexts/AuthContext';
import { useI18n } from '../../contexts/I18nContext';
import useApi from '../../hooks/useApi';
import { ConfirmDialog, ErrorState, Field, Pagination, Skeleton, Spinner, StatusBadge, TableSkeleton } from '../../components/ui';
import Select from '../../components/Select';
import Icon, { Stars } from '../../components/Icon';
import { formatDate, formatMoney, formatTime } from '../../lib/format';

function ProfileTab() {
  const { t } = useI18n();
  const { user, refreshUser } = useAuth();
  const [profile, setProfile] = useState({
    first_name: user?.first_name || '',
    last_name: user?.last_name || '',
    phone: user?.phone || '',
    language: user?.language || 'uz',
  });
  const [passwords, setPasswords] = useState({ current_password: '', new_password: '' });
  const [linkCode, setLinkCode] = useState(null);
  const [busy, setBusy] = useState('');

  const saveProfile = async (event) => {
    event.preventDefault();
    setBusy('profile');
    try {
      await api.patch('/users/profile/', profile);
      await refreshUser();
      toast.success(t('customer.profileSaved'));
    } catch (error) {
      toast.error(getErrorMessage(error));
    } finally {
      setBusy('');
    }
  };

  const changePassword = async (event) => {
    event.preventDefault();
    setBusy('password');
    try {
      await api.post('/users/change-password/', passwords);
      setPasswords({ current_password: '', new_password: '' });
      toast.success(t('customer.passwordChanged'));
    } catch (error) {
      toast.error(getErrorMessage(error));
    } finally {
      setBusy('');
    }
  };

  const getCode = async () => {
    setBusy('telegram');
    try {
      const res = await api.post('/users/telegram/link-code/');
      setLinkCode(res.data);
    } catch (error) {
      toast.error(getErrorMessage(error));
    } finally {
      setBusy('');
    }
  };

  const unlink = async () => {
    setBusy('telegram');
    try {
      await api.post('/users/telegram/unlink/');
      await refreshUser();
      setLinkCode(null);
      toast.success(t('common.saved'));
    } catch (error) {
      toast.error(getErrorMessage(error));
    } finally {
      setBusy('');
    }
  };

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <form className="card space-y-4 p-6" onSubmit={saveProfile}>
        <h2 className="font-display text-xl font-bold">{t('customer.profile')}</h2>
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label={t('customer.firstName')} htmlFor="p-first"><input id="p-first" className="input" value={profile.first_name} onChange={(e) => setProfile((p) => ({ ...p, first_name: e.target.value }))} /></Field>
          <Field label={t('customer.lastName')} htmlFor="p-last"><input id="p-last" className="input" value={profile.last_name} onChange={(e) => setProfile((p) => ({ ...p, last_name: e.target.value }))} /></Field>
        </div>
        <Field label={t('common.phone')} htmlFor="p-phone"><input id="p-phone" className="input" value={profile.phone} onChange={(e) => setProfile((p) => ({ ...p, phone: e.target.value }))} /></Field>
        <Field label="Language / Til" htmlFor="p-lang">
          <Select id="p-lang" className="input" value={profile.language} onChange={(e) => setProfile((p) => ({ ...p, language: e.target.value }))}>
            <option value="uz">O‘zbekcha</option>
            <option value="ru">Русский</option>
          </Select>
        </Field>
        <div className="rounded-xl bg-stone-50 px-4 py-3 text-sm dark:bg-white/5">
          <span className="text-stone-500 dark:text-stone-400">{t('common.email')}: </span>
          <span className="font-semibold">{user?.email}</span>
        </div>
        <button type="submit" className="btn-primary" disabled={busy === 'profile'}>
          {busy === 'profile' && <Spinner className="h-4 w-4" />}
          {t('common.save')}
        </button>
      </form>

      <div className="space-y-6">
        <form className="card space-y-4 p-6" onSubmit={changePassword}>
          <h2 className="font-display text-xl font-bold">{t('customer.changePassword')}</h2>
          <Field label={t('customer.currentPassword')} htmlFor="cur-pass"><input id="cur-pass" type="password" className="input" value={passwords.current_password} onChange={(e) => setPasswords((p) => ({ ...p, current_password: e.target.value }))} autoComplete="current-password" /></Field>
          <Field label={t('customer.newPassword')} htmlFor="new-pass"><input id="new-pass" type="password" className="input" value={passwords.new_password} onChange={(e) => setPasswords((p) => ({ ...p, new_password: e.target.value }))} autoComplete="new-password" /></Field>
          <button type="submit" className="btn-outline" disabled={busy === 'password' || !passwords.current_password || !passwords.new_password}>
            {busy === 'password' && <Spinner className="h-4 w-4" />}
            {t('customer.changePassword')}
          </button>
        </form>

        <div className="card space-y-3 p-6">
          <h2 className="font-display text-xl font-bold">{t('customer.telegramLink')}</h2>
          {user?.telegram_id ? (
            <>
              <p className="flex items-center gap-1.5 text-sm text-emerald-700 dark:text-emerald-300">
                <Icon name="check" className="h-4 w-4" /> Telegram ID: {user.telegram_id}
              </p>
              <button type="button" className="btn-outline" onClick={unlink} disabled={busy === 'telegram'}>{t('customer.unlink')}</button>
            </>
          ) : (
            <>
              <p className="text-sm text-stone-500 dark:text-stone-400">{t('customer.telegramHint')}</p>
              {linkCode ? (
                <div className="rounded-xl bg-accent-50 p-4 text-center dark:bg-accent-500/10">
                  <p className="text-xs uppercase tracking-wide text-stone-500 dark:text-stone-400">{t('customer.telegramCode')}</p>
                  <p className="mt-1 font-display text-3xl font-extrabold tracking-widest text-accent-800 dark:text-accent-300">{linkCode.code}</p>
                  <p className="mt-1 text-xs text-stone-500 dark:text-stone-400">/link {linkCode.code}</p>
                </div>
              ) : (
                <button type="button" className="btn-primary" onClick={getCode} disabled={busy === 'telegram'}>
                  {busy === 'telegram' && <Spinner className="h-4 w-4" />}
                  {t('customer.telegramCode')}
                </button>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}

function OrdersTab() {
  const { t } = useI18n();
  const [page, setPage] = useState(1);
  const { data, loading, error, reload } = useApi(`/orders/?page=${page}&page_size=6`, [page]);

  if (loading && !data) return <div className="card"><TableSkeleton /></div>;
  if (error) return <div className="card"><ErrorState message={error} onRetry={reload} /></div>;
  const orders = data?.results || [];
  if (orders.length === 0) return <div className="card p-10 text-center text-stone-500 dark:text-stone-400">{t('customer.noOrders')}</div>;

  return (
    <div className="space-y-4">
      {orders.map((order) => (
        <div key={order.id} className="card flex flex-col gap-4 p-5 sm:flex-row sm:items-center sm:justify-between">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <p className="font-display text-lg font-bold">#{order.id}</p>
              <StatusBadge status={order.status} />
              <StatusBadge status={order.payment_status} />
            </div>
            <p className="mt-1 text-sm text-stone-500 dark:text-stone-400">
              {formatDate(order.created_at, true)} · {order.order_type_display}{order.table_number ? ` · №${order.table_number}` : ''}
            </p>
            <p className="mt-1 truncate text-sm text-stone-600 dark:text-stone-300">
              {order.items.map((item) => `${item.quantity}× ${item.name}`).join(', ')}
            </p>
          </div>
          <div className="flex shrink-0 items-center gap-4">
            <span className="font-display text-lg font-bold text-accent-800 dark:text-accent-300">{formatMoney(order.total_amount, 'UZS')}</span>
            <Link to={`/track/${order.id}`} className="btn-outline btn-sm">{t('customer.trackOrder')}</Link>
          </div>
        </div>
      ))}
      <Pagination page={data.page} pages={data.pages} onChange={setPage} />
    </div>
  );
}

function ReservationsTab() {
  const { t } = useI18n();
  const [page, setPage] = useState(1);
  const { data, loading, error, reload } = useApi(`/reservations/?page=${page}&page_size=6`, [page]);
  const [cancelTarget, setCancelTarget] = useState(null);
  const [busy, setBusy] = useState(false);

  const cancel = async () => {
    if (!cancelTarget) return;
    setBusy(true);
    try {
      await api.post(`/reservations/${cancelTarget.id}/transition/`, { action: 'cancel', reason: 'Cancelled by customer' });
      toast.success(t('common.saved'));
      setCancelTarget(null);
      reload();
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  if (loading && !data) return <div className="card"><TableSkeleton /></div>;
  if (error) return <div className="card"><ErrorState message={error} onRetry={reload} /></div>;
  const rows = data?.results || [];
  if (rows.length === 0) return <div className="card p-10 text-center text-stone-500 dark:text-stone-400">{t('customer.noReservations')}</div>;

  return (
    <div className="card">
      <div className="table-wrap">
        <table className="data-table">
          <thead>
            <tr><th>{t('common.date')}</th><th>{t('common.time')}</th><th>{t('nav.tables')}</th><th>{t('customer.guests')}</th><th>{t('common.status')}</th><th className="text-right">{t('common.actions')}</th></tr>
          </thead>
          <tbody>
            {rows.map((reservation) => (
              <tr key={reservation.id}>
                <td>{formatDate(reservation.date)}</td>
                <td>{formatTime(reservation.start_time)} – {formatTime(reservation.end_time)}</td>
                <td>№{reservation.table_number}</td>
                <td>{reservation.guests}</td>
                <td>
                  <StatusBadge status={reservation.status} />
                  {reservation.status_reason && <p className="mt-1 text-xs text-stone-500">{reservation.status_reason}</p>}
                </td>
                <td className="text-right">
                  {['PENDING', 'CONFIRMED'].includes(reservation.status) && (
                    <button type="button" className="btn-outline btn-sm text-red-600 dark:text-red-400" onClick={() => setCancelTarget(reservation)}>
                      {t('customer.cancelReservation')}
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <Pagination page={data.page} pages={data.pages} onChange={setPage} />
      <ConfirmDialog
        open={Boolean(cancelTarget)}
        title={t('customer.cancelReservation')}
        message={`${formatDate(cancelTarget?.date)} · ${formatTime(cancelTarget?.start_time)}`}
        loading={busy}
        onCancel={() => setCancelTarget(null)}
        onConfirm={cancel}
      />
    </div>
  );
}

function ReviewsTab() {
  const { t } = useI18n();
  const [page, setPage] = useState(1);
  const { data, loading, error, reload } = useApi(`/reviews/?mine=true&page=${page}&page_size=6`, [page]);

  if (loading && !data) return <div className="card"><TableSkeleton /></div>;
  if (error) return <div className="card"><ErrorState message={error} onRetry={reload} /></div>;
  const reviews = data?.results || [];
  if (reviews.length === 0) return <div className="card p-10 text-center text-stone-500 dark:text-stone-400">{t('customer.noReviewsYet')}</div>;

  return (
    <div className="space-y-4">
      {reviews.map((review) => (
        <div key={review.id} className="card p-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="font-semibold">{review.menu_item_name || t('customer.rateRestaurant')}</p>
            <div className="flex items-center gap-2">
              <Stars value={review.rating} className="h-4 w-4" />
              <StatusBadge status={review.status} />
            </div>
          </div>
          {review.comment && <p className="mt-2 text-sm text-stone-600 dark:text-stone-300">{review.comment}</p>}
          {review.admin_reply && (
            <div className="mt-3 rounded-xl bg-accent-50 p-3 text-sm dark:bg-white/5">
              <p className="font-semibold text-accent-800 dark:text-accent-300">Choyxona</p>
              <p className="mt-1 text-stone-600 dark:text-stone-300">{review.admin_reply}</p>
            </div>
          )}
          <p className="mt-2 text-xs text-stone-400">{formatDate(review.created_at)}</p>
        </div>
      ))}
      <Pagination page={data.page} pages={data.pages} onChange={setPage} />
    </div>
  );
}

export default function AccountPage() {
  const { t } = useI18n();
  const { user } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();
  const tab = searchParams.get('tab') || 'profile';
  const tabs = [
    { key: 'profile', label: t('customer.profile') },
    { key: 'orders', label: t('customer.myOrders') },
    { key: 'reservations', label: t('customer.myReservations') },
    { key: 'reviews', label: t('customer.myReviews') },
  ];

  return (
    <div className="container-x py-8 sm:py-12">
      <div className="flex flex-wrap items-center gap-4">
        <span className="flex h-16 w-16 items-center justify-center rounded-2xl bg-accent-700 font-display text-2xl font-bold text-white">
          {(user?.first_name || user?.full_name || 'U')[0]}
        </span>
        <div>
          <h1 className="font-display text-3xl font-extrabold">{user?.full_name}</h1>
          <p className="text-sm text-stone-500 dark:text-stone-400">{user?.email}</p>
        </div>
      </div>

      <div className="mt-8 flex gap-2 overflow-x-auto border-b border-stone-200 pb-px dark:border-white/10">
        {tabs.map((item) => (
          <button
            key={item.key}
            type="button"
            onClick={() => setSearchParams({ tab: item.key })}
            className={`whitespace-nowrap border-b-2 px-4 py-2.5 text-sm font-semibold transition ${
              tab === item.key ? 'border-accent-600 text-accent-800 dark:text-accent-300' : 'border-transparent text-stone-500 hover:text-stone-900 dark:text-stone-400 dark:hover:text-white'
            }`}
          >
            {item.label}
          </button>
        ))}
      </div>

      <div className="mt-6">
        {tab === 'profile' && <ProfileTab />}
        {tab === 'orders' && <OrdersTab />}
        {tab === 'reservations' && <ReservationsTab />}
        {tab === 'reviews' && <ReviewsTab />}
      </div>
    </div>
  );
}
