import { useMemo, useState } from 'react';
import toast from 'react-hot-toast';
import api, { getErrorMessage } from '../../api/client';
import { useI18n } from '../../contexts/I18nContext';
import useApi from '../../hooks/useApi';
import { EmptyState, ErrorState, Field, Modal, Pagination, Spinner, StatusBadge, TableSkeleton } from '../../components/ui';
import Select from '../../components/Select';
import Icon from '../../components/Icon';
import { formatDate, formatTime, todayISO } from '../../lib/format';

const ACTIONS_BY_STATUS = {
  PENDING: ['confirm', 'reject', 'cancel'],
  CONFIRMED: ['complete', 'no_show', 'cancel'],
};
const ACTION_LABEL = {
  confirm: 'common.confirm', reject: 'admin.reject', cancel: 'admin.cancel',
  complete: 'admin.markCompleted', no_show: 'admin.markNoShow',
};

function CreateReservationModal({ open, onClose, onCreated }) {
  const { t } = useI18n();
  const { data: tablesData } = useApi('/tables/?is_active=true&page_size=100', [], { skip: !open });
  const [form, setForm] = useState({
    table: '', customer_name: '', customer_phone: '', guests: 2, date: todayISO(1), start_time: '18:00', end_time: '20:00', note: '',
  });
  const [busy, setBusy] = useState(false);
  const tables = (tablesData?.results || []).filter((table) => table.status !== 'INACTIVE' && table.is_active);

  const submit = async () => {
    if (!form.table) { toast.error(t('customer.selectTable')); return; }
    setBusy(true);
    try {
      await api.post('/reservations/', { ...form, table: Number(form.table), guests: Number(form.guests) });
      toast.success(t('common.saved'));
      onCreated();
      onClose();
    } catch (error) {
      toast.error(getErrorMessage(error));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={t('admin.newReservation')}
      footer={
        <>
          <button type="button" className="btn-outline" onClick={onClose}>{t('common.cancel')}</button>
          <button type="button" className="btn-primary" onClick={submit} disabled={busy}>
            {busy && <Spinner className="h-4 w-4" />}
            {t('common.create')}
          </button>
        </>
      }
    >
      <div className="grid gap-4 sm:grid-cols-2">
        <Field label={t('customer.selectTable')} htmlFor="res-table" required>
          <Select id="res-table" className="input" value={form.table} onChange={(e) => setForm((p) => ({ ...p, table: e.target.value }))}>
            <option value="">—</option>
            {tables.map((table) => <option key={table.id} value={table.id}>№{table.number} · {table.capacity} {t('customer.guests')}</option>)}
          </Select>
        </Field>
        <Field label={t('customer.guests')} htmlFor="res-guests" required>
          <input id="res-guests" type="number" min="1" max="100" className="input" value={form.guests} onChange={(e) => setForm((p) => ({ ...p, guests: e.target.value }))} />
        </Field>
        <Field label={t('customer.contactName')} htmlFor="res-name" required>
          <input id="res-name" className="input" value={form.customer_name} onChange={(e) => setForm((p) => ({ ...p, customer_name: e.target.value }))} />
        </Field>
        <Field label={t('common.phone')} htmlFor="res-phone" required>
          <input id="res-phone" className="input" value={form.customer_phone} onChange={(e) => setForm((p) => ({ ...p, customer_phone: e.target.value }))} />
        </Field>
        <Field label={t('common.date')} htmlFor="res-date" required>
          <input id="res-date" type="date" className="input" value={form.date} onChange={(e) => setForm((p) => ({ ...p, date: e.target.value }))} />
        </Field>
        <div className="grid grid-cols-2 gap-3">
          <Field label={t('customer.startTime')} htmlFor="res-start"><input id="res-start" type="time" className="input" value={form.start_time} onChange={(e) => setForm((p) => ({ ...p, start_time: e.target.value }))} /></Field>
          <Field label={t('customer.endTime')} htmlFor="res-end"><input id="res-end" type="time" className="input" value={form.end_time} onChange={(e) => setForm((p) => ({ ...p, end_time: e.target.value }))} /></Field>
        </div>
      </div>
      <div className="mt-4">
        <Field label={t('common.comment')} htmlFor="res-note">
          <textarea id="res-note" rows={2} className="input" value={form.note} onChange={(e) => setForm((p) => ({ ...p, note: e.target.value }))} maxLength={255} />
        </Field>
      </div>
    </Modal>
  );
}

function ReservationActionModal({ reservation, onClose, onChanged }) {
  const { t } = useI18n();
  const [busy, setBusy] = useState('');
  const [reason, setReason] = useState('');
  const [rejecting, setRejecting] = useState(false);
  if (!reservation) return null;
  const actions = ACTIONS_BY_STATUS[reservation.status] || [];

  const run = async (action, withReason = '') => {
    setBusy(action);
    try {
      await api.post(`/reservations/${reservation.id}/transition/`, { action, reason: withReason });
      toast.success(t('common.saved'));
      onChanged();
      onClose();
    } catch (error) {
      toast.error(getErrorMessage(error));
    } finally {
      setBusy('');
    }
  };

  return (
    <Modal open onClose={onClose} title={`${t('nav.reservations')} #${reservation.id}`} size="sm">
      <dl className="space-y-2 text-sm">
        <div className="flex justify-between"><dt className="text-stone-500">{t('customer.contactName')}</dt><dd className="font-semibold">{reservation.customer_name}</dd></div>
        <div className="flex justify-between"><dt className="text-stone-500">{t('common.phone')}</dt><dd>{reservation.customer_phone}</dd></div>
        <div className="flex justify-between"><dt className="text-stone-500">{t('common.date')}</dt><dd>{formatDate(reservation.date)}</dd></div>
        <div className="flex justify-between"><dt className="text-stone-500">{t('common.time')}</dt><dd>{formatTime(reservation.start_time)} – {formatTime(reservation.end_time)}</dd></div>
        <div className="flex justify-between"><dt className="text-stone-500">{t('nav.tables')}</dt><dd>№{reservation.table_number} ({reservation.table_capacity})</dd></div>
        <div className="flex justify-between"><dt className="text-stone-500">{t('customer.guests')}</dt><dd>{reservation.guests}</dd></div>
        <div className="flex justify-between"><dt className="text-stone-500">{t('common.status')}</dt><dd><StatusBadge status={reservation.status} /></dd></div>
        {reservation.note && <div className="flex items-start gap-2 rounded-xl bg-stone-50 p-3 dark:bg-white/5"><Icon name="message" className="mt-0.5 h-4 w-4 shrink-0 text-stone-400" /> {reservation.note}</div>}
        {reservation.status_reason && <div className="rounded-xl bg-red-50 p-3 text-red-700 dark:bg-red-500/10 dark:text-red-300">{reservation.status_reason}</div>}
      </dl>

      {rejecting ? (
        <div className="mt-5 space-y-3">
          <Field label={t('admin.reason')} htmlFor="res-reason">
            <textarea id="res-reason" rows={2} className="input" value={reason} onChange={(e) => setReason(e.target.value)} />
          </Field>
          <div className="flex justify-end gap-2">
            <button type="button" className="btn-outline btn-sm" onClick={() => setRejecting(false)}>{t('common.back')}</button>
            <button type="button" className="btn-danger btn-sm" disabled={Boolean(busy) || !reason.trim()} onClick={() => run('reject', reason)}>
              {busy === 'reject' && <Spinner className="h-4 w-4" />}
              {t('admin.reject')}
            </button>
          </div>
        </div>
      ) : (
        <div className="mt-5 flex flex-wrap gap-2">
          {actions.map((action) => (
            <button
              key={action}
              type="button"
              className={`btn-sm ${action === 'confirm' || action === 'complete' ? 'btn-primary' : 'btn-outline text-red-600 dark:text-red-400'}`}
              disabled={Boolean(busy)}
              onClick={() => (action === 'reject' ? setRejecting(true) : run(action))}
            >
              {busy === action && <Spinner className="h-4 w-4" />}
              {t(ACTION_LABEL[action])}
            </button>
          ))}
          {actions.length === 0 && <span className="text-sm text-stone-500 dark:text-stone-400">{t('common.noData')}</span>}
        </div>
      )}
    </Modal>
  );
}

function CalendarView({ onSelect }) {
  const { t } = useI18n();
  const [month, setMonth] = useState(() => {
    const now = new Date();
    return new Date(now.getFullYear(), now.getMonth(), 1);
  });
  const start = new Date(month.getFullYear(), month.getMonth(), 1);
  const end = new Date(month.getFullYear(), month.getMonth() + 1, 0);
  const fmt = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
  const { data, loading } = useApi(`/reservations/?date_from=${fmt(start)}&date_to=${fmt(end)}&page_size=100&ordering=start_time`, [month]);
  const byDate = {};
  (data?.results || []).forEach((reservation) => {
    if (!byDate[reservation.date]) byDate[reservation.date] = [];
    byDate[reservation.date].push(reservation);
  });
  const firstWeekday = (start.getDay() + 6) % 7; // Monday first
  const cells = [];
  for (let i = 0; i < firstWeekday; i += 1) cells.push(null);
  for (let day = 1; day <= end.getDate(); day += 1) cells.push(new Date(month.getFullYear(), month.getMonth(), day));
  const weekDays = t('admin.weekDays');
  const today = todayISO(0);

  return (
    <div className="card p-4 sm:p-5">
      <div className="mb-4 flex items-center justify-between gap-3">
        <button type="button" className="btn-outline btn-sm" onClick={() => setMonth(new Date(month.getFullYear(), month.getMonth() - 1, 1))} aria-label={t('common.previous')}><Icon name="arrowLeft" className="h-4 w-4" /></button>
        <h2 className="font-display text-lg font-bold">{month.toLocaleDateString('en-GB', { month: 'long', year: 'numeric' })}</h2>
        <button type="button" className="btn-outline btn-sm" onClick={() => setMonth(new Date(month.getFullYear(), month.getMonth() + 1, 1))} aria-label={t('common.next')}><Icon name="arrowRight" className="h-4 w-4" /></button>
      </div>
      <div className="grid grid-cols-7 gap-1 text-center text-xs font-semibold text-stone-500 dark:text-stone-400">
        {weekDays.map((day) => <div key={day} className="py-2">{day}</div>)}
      </div>
      <div className={`grid grid-cols-7 gap-1 ${loading ? 'opacity-60' : ''}`}>
        {cells.map((date, index) => (
          <div
            key={index}
            className={`min-h-[88px] rounded-xl border p-1.5 text-left ${date ? (fmt(date) === today ? 'border-accent-500 bg-accent-50/60 dark:bg-accent-500/10' : 'border-stone-200 dark:border-white/10') : 'border-transparent'}`}
          >
            {date && (
              <>
                <p className="mb-1 text-xs font-bold text-stone-500 dark:text-stone-400">{date.getDate()}</p>
                <div className="space-y-1">
                  {(byDate[fmt(date)] || []).slice(0, 3).map((reservation) => (
                    <button
                      key={reservation.id}
                      type="button"
                      onClick={() => onSelect(reservation)}
                      className={`block w-full truncate rounded-md px-1.5 py-0.5 text-left text-[10px] font-semibold ${
                        reservation.status === 'PENDING' ? 'bg-amber-100 text-amber-800 dark:bg-amber-500/20 dark:text-amber-200'
                          : reservation.status === 'CONFIRMED' ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-500/20 dark:text-emerald-200'
                            : 'bg-stone-100 text-stone-500 line-through dark:bg-white/10 dark:text-stone-400'
                      }`}
                      title={`${reservation.customer_name} · ${formatTime(reservation.start_time)}`}
                    >
                      {formatTime(reservation.start_time)} {reservation.customer_name}
                    </button>
                  ))}
                  {(byDate[fmt(date)] || []).length > 3 && (
                    <p className="px-1.5 text-[10px] text-stone-400">+{(byDate[fmt(date)] || []).length - 3}</p>
                  )}
                </div>
              </>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

export default function ReservationsPage() {
  const { t } = useI18n();
  const [view, setView] = useState('list');
  const [status, setStatus] = useState('');
  const [dateFilter, setDateFilter] = useState('');
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState(null);
  const [createOpen, setCreateOpen] = useState(false);

  const query = useMemo(() => {
    const params = new URLSearchParams({ page: String(page), page_size: '10', ordering: '-date' });
    if (status) params.set('status', status);
    if (dateFilter) { params.set('date_from', dateFilter); params.set('date_to', dateFilter); }
    if (search.trim()) params.set('search', search.trim());
    return params.toString();
  }, [status, dateFilter, search, page]);

  const { data, loading, error, reload } = useApi(`/reservations/?${query}`, [query]);
  const rows = data?.results || [];

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-3xl font-extrabold">{t('nav.reservations')}</h1>
          <p className="mt-1 text-sm text-stone-500 dark:text-stone-400">{data?.count ?? 0} {t('admin.totalReservations')}</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <div className="flex rounded-xl bg-stone-100 p-1 dark:bg-white/5">
            {['list', 'calendar'].map((mode) => (
              <button key={mode} type="button" onClick={() => setView(mode)} className={`rounded-lg px-3 py-1.5 text-xs font-semibold ${view === mode ? 'bg-white shadow dark:bg-white/15' : 'text-stone-500 dark:text-stone-400'}`}>
                {mode === 'list' ? t('admin.listView') : t('admin.calendarView')}
              </button>
            ))}
          </div>
          <button type="button" className="btn-primary" onClick={() => setCreateOpen(true)}>+ {t('admin.newReservation')}</button>
        </div>
      </div>

      {view === 'calendar' ? (
        <CalendarView onSelect={setSelected} />
      ) : (
        <>
          <div className="card flex flex-col gap-3 p-4 sm:flex-row sm:items-center">
            <input type="search" className="input sm:flex-1" placeholder={t('admin.searchReservations')} value={search} onChange={(e) => { setSearch(e.target.value); setPage(1); }} aria-label={t('common.search')} />
            <input type="date" className="input sm:w-44" value={dateFilter} onChange={(e) => { setDateFilter(e.target.value); setPage(1); }} aria-label={t('common.date')} />
            <Select className="input sm:w-48" value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }} aria-label={t('common.status')}>
              <option value="">{t('common.all')}</option>
              {['PENDING', 'CONFIRMED', 'COMPLETED', 'CANCELLED', 'REJECTED', 'NO_SHOW'].map((value) => (
                <option key={value} value={value}>{t(`status.${value}`)}</option>
              ))}
            </Select>
          </div>
          <div className="card overflow-hidden">
            {loading && !data ? <TableSkeleton rows={5} /> : error ? <ErrorState message={error} onRetry={reload} /> : rows.length === 0 ? (
              <EmptyState icon="calendar" title={t('common.empty')} />
            ) : (
              <div className={`table-wrap ${loading ? 'opacity-60' : ''}`}>
                <table className="data-table">
                  <thead>
                    <tr><th>{t('common.date')}</th><th>{t('common.time')}</th><th>{t('customer.contactName')}</th><th>{t('common.phone')}</th><th>{t('nav.tables')}</th><th>{t('customer.guests')}</th><th>{t('common.status')}</th><th className="text-right">{t('common.actions')}</th></tr>
                  </thead>
                  <tbody>
                    {rows.map((reservation) => (
                      <tr key={reservation.id} className="cursor-pointer" onClick={() => setSelected(reservation)}>
                        <td>{formatDate(reservation.date)}</td>
                        <td className="whitespace-nowrap">{formatTime(reservation.start_time)} – {formatTime(reservation.end_time)}</td>
                        <td className="font-medium">{reservation.customer_name}</td>
                        <td>{reservation.customer_phone}</td>
                        <td>№{reservation.table_number}</td>
                        <td>{reservation.guests}</td>
                        <td><StatusBadge status={reservation.status} /></td>
                        <td className="text-right"><button type="button" className="btn-outline btn-sm" onClick={(e) => { e.stopPropagation(); setSelected(reservation); }}>{t('common.details')}</button></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
            <Pagination page={data?.page || 1} pages={data?.pages || 1} onChange={setPage} />
          </div>
        </>
      )}

      <ReservationActionModal reservation={selected} onClose={() => setSelected(null)} onChanged={reload} />
      <CreateReservationModal open={createOpen} onClose={() => setCreateOpen(false)} onCreated={() => { setPage(1); reload(); }} />
    </div>
  );
}
