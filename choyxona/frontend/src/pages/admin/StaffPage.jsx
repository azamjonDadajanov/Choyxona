import { useMemo, useState } from 'react';
import toast from 'react-hot-toast';
import api, { getErrorMessage } from '../../api/client';
import { useAuth } from '../../contexts/AuthContext';
import { useI18n } from '../../contexts/I18nContext';
import useApi from '../../hooks/useApi';
import { ConfirmDialog, EmptyState, ErrorState, Field, Modal, Pagination, Spinner, TableSkeleton } from '../../components/ui';
import Select from '../../components/Select';
import { formatDate } from '../../lib/format';

export default function StaffPage() {
  const { t } = useI18n();
  const { user: currentUser } = useAuth();
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [roleFilter, setRoleFilter] = useState('');
  const [modal, setModal] = useState(null);
  const [deactivateTarget, setDeactivateTarget] = useState(null);
  const [busy, setBusy] = useState(false);
  const [form, setForm] = useState({
    email: '', first_name: '', last_name: '', phone: '', role: 'WAITER', password: '', is_active: true,
  });

  const { data: roleOptions } = useApi('/users/staff/role-options/');
  const roles = roleOptions?.roles || ['WAITER', 'COOK', 'CASHIER', 'WAREHOUSE_MANAGER'];

  const query = useMemo(() => {
    const params = new URLSearchParams({ page: String(page), page_size: '10' });
    if (search.trim()) params.set('search', search.trim());
    if (roleFilter) params.set('role', roleFilter);
    return params.toString();
  }, [page, search, roleFilter]);

  const { data, loading, error, reload } = useApi(`/users/staff/?${query}`, [query]);
  const rows = data?.results || [];

  const openCreate = () => {
    setForm({ email: '', first_name: '', last_name: '', phone: '', role: roles[0] || 'WAITER', password: '', is_active: true });
    setModal({ mode: 'create' });
  };
  const openEdit = (staff) => {
    setForm({ email: staff.email, first_name: staff.first_name || '', last_name: staff.last_name || '', phone: staff.phone || '', role: staff.role, password: '', is_active: staff.is_active });
    setModal({ mode: 'edit', staff });
  };

  const save = async () => {
    if (!form.email.trim() || !form.role) { toast.error(t('common.errorTitle')); return; }
    if (modal.mode === 'create' && !form.password) { toast.error(t('customer.password')); return; }
    setBusy(true);
    try {
      const payload = { email: form.email.trim(), first_name: form.first_name.trim(), last_name: form.last_name.trim(), phone: form.phone.trim(), role: form.role, is_active: form.is_active };
      if (form.password) payload.password = form.password;
      if (modal.mode === 'create') await api.post('/users/staff/', payload);
      else await api.patch(`/users/staff/${modal.staff.id}/`, payload);
      toast.success(t('common.saved'));
      setModal(null);
      reload();
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const deactivate = async () => {
    setBusy(true);
    try {
      await api.delete(`/users/staff/${deactivateTarget.id}/`);
      toast.success(t('common.saved'));
      setDeactivateTarget(null);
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
          <h1 className="font-display text-3xl font-extrabold">{t('nav.staff')}</h1>
          <p className="mt-1 text-sm text-stone-500 dark:text-stone-400">{data?.count ?? 0} {t('nav.staff')}</p>
        </div>
        <button type="button" className="btn-primary" onClick={openCreate}>+ {t('common.add')}</button>
      </div>

      <div className="card flex flex-col gap-3 p-4 sm:flex-row">
        <input type="search" className="input sm:flex-1" placeholder={t('common.search')} value={search} onChange={(e) => { setSearch(e.target.value); setPage(1); }} aria-label={t('common.search')} />
        <Select className="input sm:w-56" value={roleFilter} onChange={(e) => { setRoleFilter(e.target.value); setPage(1); }} aria-label={t('admin.role')}>
          <option value="">{t('common.all')}</option>
          {['OWNER', 'MANAGER', 'WAITER', 'COOK', 'CASHIER', 'WAREHOUSE_MANAGER'].map((role) => <option key={role} value={role}>{t(`roles.${role}`)}</option>)}
        </Select>
      </div>

      <div className="card overflow-hidden">
        {loading && !data ? <TableSkeleton rows={6} /> : error ? <ErrorState message={error} onRetry={reload} /> : rows.length === 0 ? (
          <EmptyState icon="users" title={t('common.empty')} />
        ) : (
          <div className={`table-wrap ${loading ? 'opacity-60' : ''}`}>
            <table className="data-table">
              <thead><tr><th>{t('common.name')}</th><th>{t('common.email')}</th><th>{t('common.phone')}</th><th>{t('admin.role')}</th><th>{t('common.status')}</th><th>{t('common.date')}</th><th className="text-right">{t('common.actions')}</th></tr></thead>
              <tbody>
                {rows.map((staff) => (
                  <tr key={staff.id}>
                    <td className="font-semibold">{staff.full_name}</td>
                    <td>{staff.email}</td>
                    <td>{staff.phone || '—'}</td>
                    <td><span className="badge bg-accent-50 text-accent-800 dark:bg-accent-500/15 dark:text-accent-300">{t(`roles.${staff.role}`)}</span></td>
                    <td><span className={`badge ${staff.is_active ? 'bg-emerald-100 text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-300' : 'bg-stone-200 text-stone-600 dark:bg-white/10 dark:text-stone-300'}`}>{staff.is_active ? t('common.active') : t('common.inactive')}</span></td>
                    <td className="text-xs text-stone-500 dark:text-stone-400">{formatDate(staff.date_joined)}</td>
                    <td className="text-right">
                      <div className="flex justify-end gap-1.5">
                        <button type="button" className="btn-outline btn-sm" onClick={() => openEdit(staff)}>{t('common.edit')}</button>
                        {staff.id !== currentUser?.id && staff.is_active && (
                          <button type="button" className="btn-ghost btn-sm text-red-600 dark:text-red-400" onClick={() => setDeactivateTarget(staff)}>{t('admin.deactivate')}</button>
                        )}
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
        open={Boolean(modal)}
        onClose={() => setModal(null)}
        title={modal?.mode === 'edit' ? `${t('common.edit')}: ${modal.staff.full_name}` : `${t('common.add')} — ${t('nav.staff')}`}
        size="md"
        footer={
          <>
            <button type="button" className="btn-outline" onClick={() => setModal(null)}>{t('common.cancel')}</button>
            <button type="button" className="btn-primary" onClick={save} disabled={busy}>{busy && <Spinner className="h-4 w-4" />}{t('common.save')}</button>
          </>
        }
      >
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label={t('common.email')} htmlFor="s-email" required>
            <input id="s-email" type="email" className="input" value={form.email} onChange={(e) => setForm((p) => ({ ...p, email: e.target.value }))} autoComplete="off" />
          </Field>
          <Field label={t('admin.role')} htmlFor="s-role" required>
            <Select id="s-role" className="input" value={form.role} onChange={(e) => setForm((p) => ({ ...p, role: e.target.value }))}>
              {roles.map((role) => <option key={role} value={role}>{t(`roles.${role}`)}</option>)}
            </Select>
          </Field>
          <Field label={t('customer.firstName')} htmlFor="s-first"><input id="s-first" className="input" value={form.first_name} onChange={(e) => setForm((p) => ({ ...p, first_name: e.target.value }))} /></Field>
          <Field label={t('customer.lastName')} htmlFor="s-last"><input id="s-last" className="input" value={form.last_name} onChange={(e) => setForm((p) => ({ ...p, last_name: e.target.value }))} /></Field>
          <Field label={t('common.phone')} htmlFor="s-phone"><input id="s-phone" className="input" value={form.phone} onChange={(e) => setForm((p) => ({ ...p, phone: e.target.value }))} /></Field>
          <Field label={modal?.mode === 'edit' ? t('admin.passwordOptional') : t('customer.password')} htmlFor="s-pass" required={modal?.mode === 'create'}>
            <input id="s-pass" type="password" className="input" value={form.password} onChange={(e) => setForm((p) => ({ ...p, password: e.target.value }))} autoComplete="new-password" />
          </Field>
          <label className="flex items-center gap-2 text-sm font-medium sm:col-span-2">
            <input type="checkbox" className="h-4 w-4 rounded border-stone-300 text-accent-600" checked={form.is_active} onChange={(e) => setForm((p) => ({ ...p, is_active: e.target.checked }))} />
            {t('common.active')}
          </label>
        </div>
      </Modal>

      <ConfirmDialog open={Boolean(deactivateTarget)} message={`${t('common.confirmDelete')} ${deactivateTarget?.full_name || ''}`} loading={busy} onCancel={() => setDeactivateTarget(null)} onConfirm={deactivate} />
    </div>
  );
}
