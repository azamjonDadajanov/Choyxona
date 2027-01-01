import { useMemo, useState } from 'react';
import toast from 'react-hot-toast';
import api, { getErrorMessage } from '../../api/client';
import { useI18n } from '../../contexts/I18nContext';
import useApi from '../../hooks/useApi';
import { ConfirmDialog, EmptyState, ErrorState, Field, Modal, Pagination, Spinner, TableSkeleton } from '../../components/ui';
import Select from '../../components/Select';
import Icon from '../../components/Icon';
import { formatDate, formatMoney, todayISO } from '../../lib/format';

export default function ExpensesPage() {
  const { t } = useI18n();
  const [page, setPage] = useState(1);
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('');
  const [expenseModal, setExpenseModal] = useState(null);
  const [categoriesOpen, setCategoriesOpen] = useState(false);
  const [categoryForm, setCategoryForm] = useState({ name: '', is_active: true });
  const [editCategory, setEditCategory] = useState(null);
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [busy, setBusy] = useState(false);
  const [form, setForm] = useState({ category: '', amount: '', date: todayISO(0), description: '' });

  const { data: categoriesData, reload: reloadCategories } = useApi('/expenses/categories/?page_size=100&ordering=name');
  const categories = categoriesData?.results || [];

  const query = useMemo(() => {
    const params = new URLSearchParams({ page: String(page), page_size: '10' });
    if (dateFrom) params.set('date_from', dateFrom);
    if (dateTo) params.set('date_to', dateTo);
    if (categoryFilter) params.set('category', categoryFilter);
    return params.toString();
  }, [page, dateFrom, dateTo, categoryFilter]);

  const { data, loading, error, reload } = useApi(`/expenses/?${query}`, [query]);
  const rows = data?.results || [];

  const openCreate = () => {
    setForm({ category: categories[0]?.id ? String(categories[0].id) : '', amount: '', date: todayISO(0), description: '' });
    setExpenseModal({ mode: 'create' });
  };
  const openEdit = (expense) => {
    setForm({ category: String(expense.category), amount: expense.amount, date: expense.date, description: expense.description || '' });
    setExpenseModal({ mode: 'edit', expense });
  };

  const saveExpense = async () => {
    if (!form.category || !Number(form.amount)) { toast.error(t('common.errorTitle')); return; }
    setBusy(true);
    try {
      const payload = { ...form, category: Number(form.category), amount: form.amount };
      if (expenseModal.mode === 'create') await api.post('/expenses/', payload);
      else await api.patch(`/expenses/${expenseModal.expense.id}/`, payload);
      toast.success(t('common.saved'));
      setExpenseModal(null);
      reload();
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const saveCategory = async () => {
    if (!categoryForm.name.trim()) { toast.error(t('common.name')); return; }
    setBusy(true);
    try {
      if (editCategory) await api.patch(`/expenses/categories/${editCategory.id}/`, categoryForm);
      else await api.post('/expenses/categories/', categoryForm);
      toast.success(t('common.saved'));
      setCategoryForm({ name: '', is_active: true });
      setEditCategory(null);
      reloadCategories();
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const deleteCategory = async (category) => {
    setBusy(`cat-${category.id}`);
    try {
      await api.delete(`/expenses/categories/${category.id}/`);
      toast.success(t('common.deleted'));
      reloadCategories();
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setBusy('');
    }
  };

  const confirmDelete = async () => {
    setBusy(true);
    try {
      await api.delete(`/expenses/${deleteTarget.id}/`);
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
          <h1 className="font-display text-3xl font-extrabold">{t('nav.expenses')}</h1>
          <p className="mt-1 text-sm text-stone-500 dark:text-stone-400">{data?.count ?? 0} {t('nav.expenses')}</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button type="button" className="btn-outline" onClick={() => setCategoriesOpen(true)}>{t('admin.expenseCategories')}</button>
          <button type="button" className="btn-primary" onClick={openCreate}>+ {t('admin.newExpense')}</button>
        </div>
      </div>

      <div className="card flex flex-col gap-3 p-4 sm:flex-row">
        <input type="date" className="input sm:w-44" value={dateFrom} onChange={(e) => { setDateFrom(e.target.value); setPage(1); }} aria-label={t('common.from')} />
        <input type="date" className="input sm:w-44" value={dateTo} onChange={(e) => { setDateTo(e.target.value); setPage(1); }} aria-label={t('common.to')} />
        <Select className="input sm:w-56" value={categoryFilter} onChange={(e) => { setCategoryFilter(e.target.value); setPage(1); }} aria-label={t('admin.category')}>
          <option value="">{t('common.all')}</option>
          {categories.map((category) => <option key={category.id} value={category.id}>{category.name}</option>)}
        </Select>
        <button type="button" className="btn-ghost btn-sm" onClick={() => { setDateFrom(''); setDateTo(''); setCategoryFilter(''); setPage(1); }}>{t('common.reset')}</button>
      </div>

      <div className="card overflow-hidden">
        {loading && !data ? <TableSkeleton rows={6} /> : error ? <ErrorState message={error} onRetry={reload} /> : rows.length === 0 ? (
          <EmptyState icon="wallet" title={t('common.empty')} />
        ) : (
          <div className={`table-wrap ${loading ? 'opacity-60' : ''}`}>
            <table className="data-table">
              <thead><tr><th>{t('common.date')}</th><th>{t('admin.category')}</th><th className="text-right">{t('admin.amount')}</th><th>{t('common.description')}</th><th>{t('admin.staff')}</th><th className="text-right">{t('common.actions')}</th></tr></thead>
              <tbody>
                {rows.map((expense) => (
                  <tr key={expense.id}>
                    <td>{formatDate(expense.date)}</td>
                    <td><span className="badge bg-stone-100 text-stone-700 dark:bg-white/10 dark:text-stone-200">{expense.category_name}</span></td>
                    <td className="text-right font-semibold text-red-600 dark:text-red-400">{formatMoney(expense.amount, 'UZS')}</td>
                    <td>{expense.description || '—'}</td>
                    <td className="text-xs">{expense.created_by_name || '—'}</td>
                    <td className="text-right">
                      <div className="flex justify-end gap-1.5">
                        <button type="button" className="btn-outline btn-sm" onClick={() => openEdit(expense)}>{t('common.edit')}</button>
                        <button type="button" className="btn-ghost btn-sm text-red-600 dark:text-red-400" onClick={() => setDeleteTarget(expense)}>{t('common.delete')}</button>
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
        open={Boolean(expenseModal)}
        onClose={() => setExpenseModal(null)}
        title={expenseModal?.mode === 'edit' ? t('common.edit') : t('admin.newExpense')}
        size="sm"
        footer={
          <>
            <button type="button" className="btn-outline" onClick={() => setExpenseModal(null)}>{t('common.cancel')}</button>
            <button type="button" className="btn-primary" onClick={saveExpense} disabled={busy}>{busy && <Spinner className="h-4 w-4" />}{t('common.save')}</button>
          </>
        }
      >
        <div className="space-y-4">
          <Field label={t('admin.category')} htmlFor="exp-cat" required>
            <Select id="exp-cat" className="input" value={form.category} onChange={(e) => setForm((p) => ({ ...p, category: e.target.value }))}>
              <option value="">—</option>
              {categories.map((category) => <option key={category.id} value={category.id}>{category.name}</option>)}
            </Select>
          </Field>
          <div className="grid grid-cols-2 gap-3">
            <Field label={t('admin.amount')} htmlFor="exp-amount" required><input id="exp-amount" type="number" min="0.01" step="0.01" className="input" value={form.amount} onChange={(e) => setForm((p) => ({ ...p, amount: e.target.value }))} /></Field>
            <Field label={t('common.date')} htmlFor="exp-date" required><input id="exp-date" type="date" className="input" value={form.date} onChange={(e) => setForm((p) => ({ ...p, date: e.target.value }))} /></Field>
          </div>
          <Field label={t('common.description')} htmlFor="exp-desc"><textarea id="exp-desc" rows={2} className="input" value={form.description} onChange={(e) => setForm((p) => ({ ...p, description: e.target.value }))} maxLength={500} /></Field>
        </div>
      </Modal>

      <Modal open={categoriesOpen} onClose={() => setCategoriesOpen(false)} title={t('admin.expenseCategories')} size="sm">
        <div className="space-y-3">
          <div className="flex gap-2">
            <input className="input" placeholder={t('common.name')} value={categoryForm.name} onChange={(e) => setCategoryForm((p) => ({ ...p, name: e.target.value }))} aria-label={t('common.name')} />
            <button type="button" className="btn-primary" onClick={saveCategory} disabled={busy}>{editCategory ? t('common.save') : t('common.add')}</button>
            {editCategory && <button type="button" className="btn-outline" onClick={() => { setEditCategory(null); setCategoryForm({ name: '', is_active: true }); }}>{t('common.cancel')}</button>}
          </div>
          <ul className="divide-y divide-stone-100 dark:divide-white/5">
            {categories.map((category) => (
              <li key={category.id} className="flex items-center justify-between gap-2 py-2.5 text-sm">
                <span className="font-medium">{category.name} <span className="text-xs text-stone-400">({category.expense_count})</span></span>
                <div className="flex gap-1.5">
                  <button type="button" className="btn-ghost btn-sm" onClick={() => { setEditCategory(category); setCategoryForm({ name: category.name, is_active: category.is_active }); }}><Icon name="pencil" className="h-4 w-4" /></button>
                  <button type="button" className="btn-ghost btn-sm text-red-600 dark:text-red-400" onClick={() => deleteCategory(category)} disabled={busy === `cat-${category.id}`}><Icon name="trash" className="h-4 w-4" /></button>
                </div>
              </li>
            ))}
          </ul>
        </div>
      </Modal>

      <ConfirmDialog open={Boolean(deleteTarget)} message={`${t('common.confirmDelete')} ${deleteTarget?.description || deleteTarget?.category_name || ''}`} loading={busy} onCancel={() => setDeleteTarget(null)} onConfirm={confirmDelete} />
    </div>
  );
}
