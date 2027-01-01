import { useState } from 'react';
import toast from 'react-hot-toast';
import api, { getErrorMessage } from '../../api/client';
import { useAuth } from '../../contexts/AuthContext';
import { useI18n } from '../../contexts/I18nContext';
import useApi from '../../hooks/useApi';
import { ConfirmDialog, EmptyState, ErrorState, Field, Modal, Skeleton, Spinner, StatusBadge } from '../../components/ui';
import Select from '../../components/Select';
import Icon from '../../components/Icon';

const TYPE_LABEL = { REGULAR: 'admin.regular', VIP: 'admin.vip', PRIVATE_ROOM: 'admin.privateRoom', OUTDOOR: 'admin.outdoor' };
const TYPE_ICON = { REGULAR: 'armchair', VIP: 'crown', PRIVATE_ROOM: 'doorOpen', OUTDOOR: 'leaf' };

export default function TablesPage() {
  const { t } = useI18n();
  const { user } = useAuth();
  const { data, loading, error, reload } = useApi('/tables/?page_size=100&ordering=number');
  const [modal, setModal] = useState(null); // {mode:'create'|'edit', table}
  const [form, setForm] = useState({ number: '', capacity: 4, table_type: 'REGULAR', description: '', is_active: true });
  const [busy, setBusy] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState(null);
  const canEdit = user?.is_superuser || ['SUPER_ADMIN', 'OWNER', 'MANAGER', 'WAITER'].includes(user?.role);
  const tables = data?.results || [];

  const openCreate = () => {
    setForm({ number: '', capacity: 4, table_type: 'REGULAR', description: '', is_active: true });
    setModal({ mode: 'create' });
  };
  const openEdit = (table) => {
    setForm({ number: table.number, capacity: table.capacity, table_type: table.table_type, description: table.description || '', is_active: table.is_active });
    setModal({ mode: 'edit', table });
  };

  const save = async () => {
    if (!form.number.trim()) { toast.error(t('admin.tableNumber')); return; }
    setBusy(true);
    try {
      const payload = { ...form, number: form.number.trim(), capacity: Number(form.capacity) };
      if (modal.mode === 'create') await api.post('/tables/', payload);
      else await api.patch(`/tables/${modal.table.id}/`, payload);
      toast.success(t('common.saved'));
      setModal(null);
      reload();
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const setStatus = async (table, status) => {
    try {
      await api.post(`/tables/${table.id}/set-status/`, { status });
      toast.success(t('common.saved'));
      reload();
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  const remove = async () => {
    setBusy(true);
    try {
      await api.delete(`/tables/${deleteTarget.id}/`);
      toast.success(t('common.deleted'));
      setDeleteTarget(null);
      reload();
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
          <h1 className="font-display text-3xl font-extrabold">{t('nav.tables')}</h1>
          <p className="mt-1 text-sm text-stone-500 dark:text-stone-400">{tables.length} {t('nav.tables')} · {tables.filter((table) => table.status === 'OCCUPIED').length} {t('status.OCCUPIED')}</p>
        </div>
        {canEdit && <button type="button" className="btn-primary" onClick={openCreate}>+ {t('common.add')}</button>}
      </div>

      {loading && !data ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {[0, 1, 2, 3, 4, 5, 6, 7].map((key) => <Skeleton key={key} className="h-44 w-full rounded-2xl" />)}
        </div>
      ) : error ? (
        <div className="card"><ErrorState message={error} onRetry={reload} /></div>
      ) : tables.length === 0 ? (
        <div className="card"><EmptyState icon="armchair" title={t('common.empty')} /></div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {tables.map((table) => (
            <div key={table.id} className="card flex flex-col p-5">
              <div className="flex items-start justify-between gap-2">
                <div className="flex items-center gap-2.5">
                  <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-accent-50 text-accent-700 dark:bg-accent-500/10 dark:text-accent-300" aria-hidden="true">
                    <Icon name={TYPE_ICON[table.table_type] || 'armchair'} className="h-5 w-5" />
                  </span>
                  <div>
                    <p className="font-display text-xl font-extrabold">№{table.number}</p>
                    <p className="text-xs text-stone-500 dark:text-stone-400">{t(TYPE_LABEL[table.table_type])}</p>
                  </div>
                </div>
                <StatusBadge status={table.is_active ? table.status : 'INACTIVE'} />
              </div>
              <p className="mt-3 flex items-center gap-1.5 text-sm text-stone-600 dark:text-stone-300">
                <Icon name="users" className="h-4 w-4" /> {table.capacity} {t('customer.guests')}
              </p>
              {table.description && <p className="mt-1 line-clamp-2 text-xs text-stone-500 dark:text-stone-400">{table.description}</p>}
              {canEdit && (
                <div className="mt-4 flex flex-wrap gap-1.5 border-t border-stone-100 pt-3 dark:border-white/5">
                  <button type="button" className="btn-outline btn-sm" onClick={() => openEdit(table)}>{t('common.edit')}</button>
                  {table.status === 'FREE' && <button type="button" className="btn-outline btn-sm" onClick={() => setStatus(table, 'RESERVED')}>{t('status.RESERVED')}</button>}
                  {table.status === 'RESERVED' && <button type="button" className="btn-outline btn-sm" onClick={() => setStatus(table, 'FREE')}>{t('status.FREE')}</button>}
                  {table.status !== 'INACTIVE' && table.status !== 'OCCUPIED' && (
                    <button type="button" className="btn-outline btn-sm" onClick={() => setStatus(table, 'INACTIVE')}>{t('status.INACTIVE')}</button>
                  )}
                  {table.status === 'INACTIVE' && <button type="button" className="btn-outline btn-sm" onClick={() => setStatus(table, 'FREE')}>{t('status.FREE')}</button>}
                  <button type="button" className="btn-ghost btn-sm text-red-600 dark:text-red-400" onClick={() => setDeleteTarget(table)}>{t('common.delete')}</button>
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      <Modal
        open={Boolean(modal)}
        onClose={() => setModal(null)}
        title={modal?.mode === 'edit' ? `${t('common.edit')} №${modal.table.number}` : t('common.add')}
        size="sm"
        footer={
          <>
            <button type="button" className="btn-outline" onClick={() => setModal(null)}>{t('common.cancel')}</button>
            <button type="button" className="btn-primary" onClick={save} disabled={busy}>
              {busy && <Spinner className="h-4 w-4" />}
              {t('common.save')}
            </button>
          </>
        }
      >
        <div className="space-y-4">
          <Field label={t('admin.tableNumber')} htmlFor="t-number" required>
            <input id="t-number" className="input" value={form.number} onChange={(e) => setForm((p) => ({ ...p, number: e.target.value }))} maxLength={16} />
          </Field>
          <Field label={t('admin.capacity')} htmlFor="t-capacity" required>
            <input id="t-capacity" type="number" min="1" max="100" className="input" value={form.capacity} onChange={(e) => setForm((p) => ({ ...p, capacity: e.target.value }))} />
          </Field>
          <Field label={t('admin.tableType')} htmlFor="t-type">
            <Select id="t-type" className="input" value={form.table_type} onChange={(e) => setForm((p) => ({ ...p, table_type: e.target.value }))}>
              {Object.entries(TYPE_LABEL).map(([value, key]) => <option key={value} value={value}>{t(key)}</option>)}
            </Select>
          </Field>
          <Field label={t('common.description')} htmlFor="t-desc">
            <input id="t-desc" className="input" value={form.description} onChange={(e) => setForm((p) => ({ ...p, description: e.target.value }))} maxLength={255} />
          </Field>
          <label className="flex items-center gap-2 text-sm font-medium">
            <input type="checkbox" className="h-4 w-4 rounded border-stone-300 text-accent-600" checked={form.is_active} onChange={(e) => setForm((p) => ({ ...p, is_active: e.target.checked }))} />
            {t('common.active')}
          </label>
        </div>
      </Modal>

      <ConfirmDialog open={Boolean(deleteTarget)} message={`${t('common.confirmDelete')} №${deleteTarget?.number}`} loading={busy} onCancel={() => setDeleteTarget(null)} onConfirm={remove} />
    </div>
  );
}
