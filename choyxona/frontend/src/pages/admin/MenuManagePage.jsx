import { useMemo, useState } from 'react';
import toast from 'react-hot-toast';
import api, { getErrorMessage } from '../../api/client';
import { useI18n } from '../../contexts/I18nContext';
import useApi from '../../hooks/useApi';
import { ConfirmDialog, EmptyState, ErrorState, Field, Modal, Pagination, Spinner, TableSkeleton } from '../../components/ui';
import Select from '../../components/Select';
import Icon from '../../components/Icon';
import { formatMoney, localized } from '../../lib/format';

export default function MenuManagePage() {
  const { t, lang } = useI18n();
  const [tab, setTab] = useState('items');
  const [search, setSearch] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('');
  const [page, setPage] = useState(1);
  const [itemModal, setItemModal] = useState(null);
  const [categoryModal, setCategoryModal] = useState(null);
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [busy, setBusy] = useState(false);
  const [itemForm, setItemForm] = useState({
    name: '', name_ru: '', description: '', description_ru: '', category: '', price: '', prep_time_minutes: 10,
    image_url: '', is_available: true, is_featured: false,
  });
  const [categoryForm, setCategoryForm] = useState({ name: '', name_ru: '', description: '', sort_order: 0, is_active: true });

  const { data: categoriesData, reload: reloadCategories } = useApi('/menu/categories/?page_size=100&ordering=sort_order');
  const categories = categoriesData?.results || [];

  const query = useMemo(() => {
    const params = new URLSearchParams({ page: String(page), page_size: '10', ordering: 'name' });
    if (search.trim()) params.set('search', search.trim());
    if (categoryFilter) params.set('category', categoryFilter);
    return params.toString();
  }, [search, categoryFilter, page]);

  const { data, loading, error, reload } = useApi(`/menu/items/?${query}`, [query]);
  const items = data?.results || [];

  const openCreateItem = () => {
    setItemForm({
      name: '', name_ru: '', description: '', description_ru: '', category: categories[0]?.id ? String(categories[0].id) : '',
      price: '', prep_time_minutes: 10, image_url: '', is_available: true, is_featured: false,
    });
    setItemModal({ mode: 'create' });
  };
  const openEditItem = (item) => {
    setItemForm({
      name: item.name, name_ru: item.name_ru || '', description: item.description || '', description_ru: item.description_ru || '',
      category: String(item.category), price: item.price, prep_time_minutes: item.prep_time_minutes, image_url: item.image_url || '',
      is_available: item.is_available, is_featured: item.is_featured,
    });
    setItemModal({ mode: 'edit', item });
  };

  const saveItem = async () => {
    if (!itemForm.name.trim() || !itemForm.category || !Number(itemForm.price)) {
      toast.error(t('common.errorTitle'));
      return;
    }
    setBusy(true);
    try {
      const payload = {
        ...itemForm,
        name: itemForm.name.trim(),
        category: Number(itemForm.category),
        price: itemForm.price,
        prep_time_minutes: Number(itemForm.prep_time_minutes) || 10,
      };
      if (itemModal.mode === 'create') await api.post('/menu/items/', payload);
      else await api.patch(`/menu/items/${itemModal.item.id}/`, payload);
      toast.success(t('common.saved'));
      setItemModal(null);
      reload();
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const openCreateCategory = () => {
    setCategoryForm({ name: '', name_ru: '', description: '', sort_order: categories.length, is_active: true });
    setCategoryModal({ mode: 'create' });
  };
  const openEditCategory = (category) => {
    setCategoryForm({ name: category.name, name_ru: category.name_ru || '', description: category.description || '', sort_order: category.sort_order, is_active: category.is_active });
    setCategoryModal({ mode: 'edit', category });
  };

  const saveCategory = async () => {
    if (!categoryForm.name.trim()) { toast.error(t('common.name')); return; }
    setBusy(true);
    try {
      const payload = { ...categoryForm, name: categoryForm.name.trim(), sort_order: Number(categoryForm.sort_order) || 0 };
      if (categoryModal.mode === 'create') await api.post('/menu/categories/', payload);
      else await api.patch(`/menu/categories/${categoryModal.category.id}/`, payload);
      toast.success(t('common.saved'));
      setCategoryModal(null);
      reloadCategories();
      reload();
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const confirmDelete = async () => {
    setBusy(true);
    try {
      if (deleteTarget.type === 'item') await api.delete(`/menu/items/${deleteTarget.id}/`);
      else await api.delete(`/menu/categories/${deleteTarget.id}/`);
      toast.success(t('common.deleted'));
      setDeleteTarget(null);
      reloadCategories();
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
          <h1 className="font-display text-3xl font-extrabold">{t('nav.menuMgmt')}</h1>
          <p className="mt-1 text-sm text-stone-500 dark:text-stone-400">{categories.length} {t('admin.categories')} · {data?.count ?? 0} {t('admin.itemsCount')}</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button type="button" className="btn-outline" onClick={openCreateCategory}>+ {t('admin.newCategory')}</button>
          <button type="button" className="btn-primary" onClick={openCreateItem}>+ {t('admin.newItem')}</button>
        </div>
      </div>

      <div className="flex gap-2">
        {['items', 'categories'].map((key) => (
          <button key={key} type="button" onClick={() => setTab(key)} className={`rounded-xl px-4 py-2 text-sm font-semibold ${tab === key ? 'bg-accent-700 text-white' : 'bg-white text-stone-600 ring-1 ring-stone-200 dark:bg-white/5 dark:text-stone-300 dark:ring-white/10'}`}>
            {key === 'items' ? t('customer.items') : t('admin.categories')}
          </button>
        ))}
      </div>

      {tab === 'items' ? (
        <>
          <div className="card flex flex-col gap-3 p-4 sm:flex-row">
            <input type="search" className="input sm:flex-1" placeholder={t('customer.searchMenu')} value={search} onChange={(e) => { setSearch(e.target.value); setPage(1); }} aria-label={t('common.search')} />
            <Select className="input sm:w-52" value={categoryFilter} onChange={(e) => { setCategoryFilter(e.target.value); setPage(1); }} aria-label={t('admin.categories')}>
              <option value="">{t('customer.allCategories')}</option>
              {categories.map((category) => <option key={category.id} value={category.id}>{localized(category, 'name', lang)}</option>)}
            </Select>
          </div>
          <div className="card overflow-hidden">
            {loading && !data ? <TableSkeleton rows={6} /> : error ? <ErrorState message={error} onRetry={reload} /> : items.length === 0 ? (
              <EmptyState icon="book" title={t('common.empty')} />
            ) : (
              <div className={`table-wrap ${loading ? 'opacity-60' : ''}`}>
                <table className="data-table">
                  <thead>
                    <tr><th>{t('common.name')}</th><th>{t('admin.categories')}</th><th className="text-right">{t('common.price')}</th><th>{t('admin.recipeCost')}</th><th>{t('admin.availability')}</th><th>{t('admin.featuredLabel')}</th><th className="text-right">{t('common.actions')}</th></tr>
                  </thead>
                  <tbody>
                    {items.map((item) => (
                      <tr key={item.id}>
                        <td>
                          <div className="flex items-center gap-3">
                            <div className="h-11 w-11 shrink-0 overflow-hidden rounded-lg bg-stone-100 dark:bg-white/10">
                              {item.image_src ? <img src={item.image_src} alt="" className="h-full w-full object-cover" /> : <span className="flex h-full w-full items-center justify-center text-stone-400"><Icon name="soup" className="h-5 w-5" /></span>}
                            </div>
                            <div>
                              <p className="font-semibold">{localized(item, 'name', lang)}</p>
                              <p className="flex items-center gap-1 text-xs text-stone-400"><Icon name="clock" className="h-3 w-3" /> {item.prep_time_minutes} {t('customer.min')}</p>
                            </div>
                          </div>
                        </td>
                        <td>{localized({ name: item.category_name, name_ru: item.category_name_ru }, 'name', lang)}</td>
                        <td className="text-right font-semibold">{formatMoney(item.price, 'UZS')}</td>
                        <td>{formatMoney(item.recipe_cost, 'UZS')}</td>
                        <td><span className={`badge ${item.is_available ? 'bg-emerald-100 text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-300' : 'bg-stone-200 text-stone-600 dark:bg-white/10 dark:text-stone-300'}`}>{item.is_available ? t('common.yes') : t('common.no')}</span></td>
                        <td>{item.is_featured ? <Icon name="sparkles" className="h-4 w-4 text-accent-500" /> : '—'}</td>
                        <td className="text-right">
                          <div className="flex justify-end gap-1.5">
                            <button type="button" className="btn-outline btn-sm" onClick={() => openEditItem(item)}>{t('common.edit')}</button>
                            <button type="button" className="btn-ghost btn-sm text-red-600 dark:text-red-400" onClick={() => setDeleteTarget({ type: 'item', id: item.id, name: item.name })}>{t('common.delete')}</button>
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
        </>
      ) : (
        <div className="card overflow-hidden">
          <div className="table-wrap">
            <table className="data-table">
              <thead><tr><th>{t('common.name')}</th><th>{t('admin.nameRu')}</th><th>{t('admin.itemsCount')}</th><th>#</th><th>{t('common.status')}</th><th className="text-right">{t('common.actions')}</th></tr></thead>
              <tbody>
                {categories.map((category) => (
                  <tr key={category.id}>
                    <td className="font-semibold">{category.name}</td>
                    <td>{category.name_ru || '—'}</td>
                    <td>{category.item_count}</td>
                    <td>{category.sort_order}</td>
                    <td><span className={`badge ${category.is_active ? 'bg-emerald-100 text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-300' : 'bg-stone-200 text-stone-600'}`}>{category.is_active ? t('common.active') : t('common.inactive')}</span></td>
                    <td className="text-right">
                      <div className="flex justify-end gap-1.5">
                        <button type="button" className="btn-outline btn-sm" onClick={() => openEditCategory(category)}>{t('common.edit')}</button>
                        <button type="button" className="btn-ghost btn-sm text-red-600 dark:text-red-400" onClick={() => setDeleteTarget({ type: 'category', id: category.id, name: category.name })}>{t('common.delete')}</button>
                      </div>
                    </td>
                  </tr>
                ))}
                {categories.length === 0 && <tr><td colSpan={6} className="text-center text-stone-500">{t('common.noData')}</td></tr>}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <Modal
        open={Boolean(itemModal)}
        onClose={() => setItemModal(null)}
        title={itemModal?.mode === 'edit' ? `${t('common.edit')}: ${itemModal.item.name}` : t('admin.newItem')}
        size="lg"
        footer={
          <>
            <button type="button" className="btn-outline" onClick={() => setItemModal(null)}>{t('common.cancel')}</button>
            <button type="button" className="btn-primary" onClick={saveItem} disabled={busy}>
              {busy && <Spinner className="h-4 w-4" />}
              {t('common.save')}
            </button>
          </>
        }
      >
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label={t('admin.nameUz')} htmlFor="i-name" required>
            <input id="i-name" className="input" value={itemForm.name} onChange={(e) => setItemForm((p) => ({ ...p, name: e.target.value }))} />
          </Field>
          <Field label={t('admin.nameRu')} htmlFor="i-name-ru">
            <input id="i-name-ru" className="input" value={itemForm.name_ru} onChange={(e) => setItemForm((p) => ({ ...p, name_ru: e.target.value }))} />
          </Field>
          <Field label={t('admin.category')} htmlFor="i-cat" required>
            <Select id="i-cat" className="input" value={itemForm.category} onChange={(e) => setItemForm((p) => ({ ...p, category: e.target.value }))}>
              <option value="">—</option>
              {categories.map((category) => <option key={category.id} value={category.id}>{localized(category, 'name', lang)}</option>)}
            </Select>
          </Field>
          <Field label={t('admin.priceLabel')} htmlFor="i-price" required>
            <input id="i-price" type="number" min="0" step="100" className="input" value={itemForm.price} onChange={(e) => setItemForm((p) => ({ ...p, price: e.target.value }))} />
          </Field>
          <Field label={t('customer.prepTime')} htmlFor="i-prep">
            <input id="i-prep" type="number" min="1" max="240" className="input" value={itemForm.prep_time_minutes} onChange={(e) => setItemForm((p) => ({ ...p, prep_time_minutes: e.target.value }))} />
          </Field>
          <Field label={t('admin.imageUrl')} htmlFor="i-image">
            <input id="i-image" type="url" className="input" value={itemForm.image_url} onChange={(e) => setItemForm((p) => ({ ...p, image_url: e.target.value }))} placeholder="https://..." />
          </Field>
          <div className="sm:col-span-2">
            <Field label={t('common.description')} htmlFor="i-desc">
              <textarea id="i-desc" rows={2} className="input" value={itemForm.description} onChange={(e) => setItemForm((p) => ({ ...p, description: e.target.value }))} />
            </Field>
          </div>
          <div className="sm:col-span-2">
            <Field label={t('admin.descriptionRu')} htmlFor="i-desc-ru">
              <textarea id="i-desc-ru" rows={2} className="input" value={itemForm.description_ru} onChange={(e) => setItemForm((p) => ({ ...p, description_ru: e.target.value }))} />
            </Field>
          </div>
          <label className="flex items-center gap-2 text-sm font-medium">
            <input type="checkbox" className="h-4 w-4 rounded border-stone-300 text-accent-600" checked={itemForm.is_available} onChange={(e) => setItemForm((p) => ({ ...p, is_available: e.target.checked }))} />
            {t('admin.availability')}
          </label>
          <label className="flex items-center gap-2 text-sm font-medium">
            <input type="checkbox" className="h-4 w-4 rounded border-stone-300 text-accent-600" checked={itemForm.is_featured} onChange={(e) => setItemForm((p) => ({ ...p, is_featured: e.target.checked }))} />
            {t('admin.featuredLabel')}
          </label>
        </div>
      </Modal>

      <Modal
        open={Boolean(categoryModal)}
        onClose={() => setCategoryModal(null)}
        title={categoryModal?.mode === 'edit' ? `${t('common.edit')}: ${categoryModal.category.name}` : t('admin.newCategory')}
        size="sm"
        footer={
          <>
            <button type="button" className="btn-outline" onClick={() => setCategoryModal(null)}>{t('common.cancel')}</button>
            <button type="button" className="btn-primary" onClick={saveCategory} disabled={busy}>
              {busy && <Spinner className="h-4 w-4" />}
              {t('common.save')}
            </button>
          </>
        }
      >
        <div className="space-y-4">
          <Field label={t('admin.nameUz')} htmlFor="c-name" required>
            <input id="c-name" className="input" value={categoryForm.name} onChange={(e) => setCategoryForm((p) => ({ ...p, name: e.target.value }))} />
          </Field>
          <Field label={t('admin.nameRu')} htmlFor="c-name-ru">
            <input id="c-name-ru" className="input" value={categoryForm.name_ru} onChange={(e) => setCategoryForm((p) => ({ ...p, name_ru: e.target.value }))} />
          </Field>
          <Field label={t('common.description')} htmlFor="c-desc">
            <textarea id="c-desc" rows={2} className="input" value={categoryForm.description} onChange={(e) => setCategoryForm((p) => ({ ...p, description: e.target.value }))} />
          </Field>
          <Field label="#" htmlFor="c-order">
            <input id="c-order" type="number" min="0" className="input" value={categoryForm.sort_order} onChange={(e) => setCategoryForm((p) => ({ ...p, sort_order: e.target.value }))} />
          </Field>
          <label className="flex items-center gap-2 text-sm font-medium">
            <input type="checkbox" className="h-4 w-4 rounded border-stone-300 text-accent-600" checked={categoryForm.is_active} onChange={(e) => setCategoryForm((p) => ({ ...p, is_active: e.target.checked }))} />
            {t('common.active')}
          </label>
        </div>
      </Modal>

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        message={`${t('common.confirmDelete')} ${deleteTarget?.name || ''}`}
        loading={busy}
        onCancel={() => setDeleteTarget(null)}
        onConfirm={confirmDelete}
      />
    </div>
  );
}
