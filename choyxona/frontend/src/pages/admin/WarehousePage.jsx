import { useMemo, useState } from 'react';
import toast from 'react-hot-toast';
import api, { getErrorMessage } from '../../api/client';
import { useAuth } from '../../contexts/AuthContext';
import { useI18n } from '../../contexts/I18nContext';
import useApi from '../../hooks/useApi';
import { ConfirmDialog, EmptyState, ErrorState, Field, Modal, Pagination, Spinner, TableSkeleton } from '../../components/ui';
import Select from '../../components/Select';
import Icon from '../../components/Icon';
import { formatDate, formatMoney, formatNumber } from '../../lib/format';

const UNITS = ['KG', 'G', 'L', 'ML', 'PCS'];
const MOVEMENT_LABELS = {
  IN: 'movement.IN', OUT: 'movement.OUT', WASTE: 'movement.WASTE', ADJUSTMENT: 'movement.ADJUSTMENT',
  ORDER_DEDUCT: 'movement.ORDER_DEDUCT', ORDER_RELEASE: 'movement.ORDER_RELEASE',
};

function IngredientsTab({ canWrite }) {
  const { t } = useI18n();
  const [search, setSearch] = useState('');
  const [lowOnly, setLowOnly] = useState(false);
  const [page, setPage] = useState(1);
  const [ingredientModal, setIngredientModal] = useState(null);
  const [stockModal, setStockModal] = useState(null);
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [busy, setBusy] = useState(false);
  const [form, setForm] = useState({ name: '', unit: 'KG', min_stock: '0', purchase_price: '0', is_active: true });
  const [stockForm, setStockForm] = useState({ quantity: '', unit_cost: '', new_stock: '', movement_type: 'OUT', note: '' });

  const query = useMemo(() => {
    const params = new URLSearchParams({ page: String(page), page_size: '10', ordering: 'name' });
    if (search.trim()) params.set('search', search.trim());
    if (lowOnly) params.set('low_stock', 'true');
    return params.toString();
  }, [search, lowOnly, page]);

  const { data, loading, error, reload } = useApi(`/warehouse/ingredients/?${query}`, [query]);
  const rows = data?.results || [];

  const openCreate = () => {
    setForm({ name: '', unit: 'KG', min_stock: '0', purchase_price: '0', is_active: true });
    setIngredientModal({ mode: 'create' });
  };
  const openEdit = (ingredient) => {
    setForm({ name: ingredient.name, unit: ingredient.unit, min_stock: ingredient.min_stock, purchase_price: ingredient.purchase_price, is_active: ingredient.is_active });
    setIngredientModal({ mode: 'edit', ingredient });
  };
  const openStock = (ingredient, type) => {
    setStockForm({ quantity: '', unit_cost: ingredient.purchase_price, new_stock: ingredient.current_stock, movement_type: type === 'write_off' ? 'OUT' : type, note: '' });
    setStockModal({ ingredient, type });
  };

  const saveIngredient = async () => {
    if (!form.name.trim()) { toast.error(t('common.name')); return; }
    setBusy(true);
    try {
      const payload = { ...form, name: form.name.trim(), min_stock: form.min_stock, purchase_price: form.purchase_price };
      if (ingredientModal.mode === 'create') await api.post('/warehouse/ingredients/', payload);
      else await api.patch(`/warehouse/ingredients/${ingredientModal.ingredient.id}/`, payload);
      toast.success(t('common.saved'));
      setIngredientModal(null);
      reload();
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const submitStock = async () => {
    const { ingredient, type } = stockModal;
    setBusy(true);
    try {
      if (type === 'receive') {
        await api.post(`/warehouse/ingredients/${ingredient.id}/receive/`, {
          quantity: stockForm.quantity, unit_cost: stockForm.unit_cost === '' ? null : stockForm.unit_cost, note: stockForm.note,
        });
      } else if (type === 'write_off') {
        await api.post(`/warehouse/ingredients/${ingredient.id}/write-off/`, {
          quantity: stockForm.quantity, movement_type: stockForm.movement_type, note: stockForm.note,
        });
      } else {
        await api.post(`/warehouse/ingredients/${ingredient.id}/adjust/`, { new_stock: stockForm.new_stock, note: stockForm.note });
      }
      toast.success(t('common.saved'));
      setStockModal(null);
      reload();
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const remove = async () => {
    setBusy(true);
    try {
      await api.delete(`/warehouse/ingredients/${deleteTarget.id}/`);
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
    <>
      <div className="card flex flex-col gap-3 p-4 sm:flex-row sm:items-center">
        <input type="search" className="input sm:flex-1" placeholder={t('common.search')} value={search} onChange={(e) => { setSearch(e.target.value); setPage(1); }} aria-label={t('common.search')} />
        <label className="flex items-center gap-2 text-sm font-medium">
          <input type="checkbox" className="h-4 w-4 rounded border-stone-300 text-accent-600" checked={lowOnly} onChange={(e) => { setLowOnly(e.target.checked); setPage(1); }} />
          {t('admin.lowStock')}
        </label>
        {canWrite && <button type="button" className="btn-primary" onClick={openCreate}>+ {t('admin.newIngredient')}</button>}
      </div>

      <div className="card overflow-hidden">
        {loading && !data ? <TableSkeleton rows={6} /> : error ? <ErrorState message={error} onRetry={reload} /> : rows.length === 0 ? (
          <EmptyState icon="package" title={t('common.empty')} />
        ) : (
          <div className={`table-wrap ${loading ? 'opacity-60' : ''}`}>
            <table className="data-table">
              <thead>
                <tr><th>{t('common.name')}</th><th className="text-right">{t('admin.currentStock')}</th><th className="text-right">{t('admin.reserved')}</th><th className="text-right">{t('admin.available')}</th><th className="text-right">{t('admin.minStock')}</th><th className="text-right">{t('admin.purchasePrice')}</th><th className="text-right">{t('common.total')}</th><th className="text-right">{t('common.actions')}</th></tr>
              </thead>
              <tbody>
                {rows.map((ingredient) => (
                  <tr key={ingredient.id}>
                    <td>
                      <p className="font-semibold">{ingredient.name}</p>
                      <p className="text-xs text-stone-400">{ingredient.unit}{!ingredient.is_active && ` · ${t('common.inactive')}`}</p>
                    </td>
                    <td className="text-right">{formatNumber(ingredient.current_stock, 3)}</td>
                    <td className="text-right text-amber-700 dark:text-amber-300">{formatNumber(ingredient.reserved_stock, 3)}</td>
                    <td className={`text-right font-semibold ${ingredient.is_low_stock ? 'text-red-600 dark:text-red-400' : ''}`}>
                      {formatNumber(ingredient.available_stock, 3)}
                      {ingredient.is_low_stock && <span className="badge ml-2 bg-red-100 text-red-700 dark:bg-red-500/15 dark:text-red-300">!</span>}
                    </td>
                    <td className="text-right">{formatNumber(ingredient.min_stock, 2)}</td>
                    <td className="text-right">{formatMoney(ingredient.purchase_price, 'UZS')}</td>
                    <td className="text-right">{formatMoney(ingredient.stock_value, 'UZS')}</td>
                    <td>
                      {canWrite ? (
                        <div className="flex flex-wrap justify-end gap-1.5">
                          <button type="button" className="btn-outline btn-sm" onClick={() => openStock(ingredient, 'receive')}>+ {t('admin.stockIn')}</button>
                          <button type="button" className="btn-outline btn-sm" onClick={() => openStock(ingredient, 'write_off')}>− {t('admin.writeOff')}</button>
                          <button type="button" className="btn-outline btn-sm" onClick={() => openStock(ingredient, 'adjust')}>{t('admin.adjust')}</button>
                          <button type="button" className="btn-ghost btn-sm" onClick={() => openEdit(ingredient)} aria-label={t('common.edit')}><Icon name="pencil" className="h-4 w-4" /></button>
                          <button type="button" className="btn-ghost btn-sm text-red-600 dark:text-red-400" onClick={() => setDeleteTarget(ingredient)} aria-label={t('common.delete')}><Icon name="trash" className="h-4 w-4" /></button>
                        </div>
                      ) : <span className="block text-right text-xs text-stone-400">—</span>}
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
        open={Boolean(ingredientModal)}
        onClose={() => setIngredientModal(null)}
        title={ingredientModal?.mode === 'edit' ? `${t('common.edit')}: ${ingredientModal.ingredient.name}` : t('admin.newIngredient')}
        size="sm"
        footer={
          <>
            <button type="button" className="btn-outline" onClick={() => setIngredientModal(null)}>{t('common.cancel')}</button>
            <button type="button" className="btn-primary" onClick={saveIngredient} disabled={busy}>{busy && <Spinner className="h-4 w-4" />}{t('common.save')}</button>
          </>
        }
      >
        <div className="space-y-4">
          <Field label={t('common.name')} htmlFor="ing-name" required><input id="ing-name" className="input" value={form.name} onChange={(e) => setForm((p) => ({ ...p, name: e.target.value }))} /></Field>
          <div className="grid grid-cols-2 gap-3">
            <Field label={t('admin.unit')} htmlFor="ing-unit">
              <Select id="ing-unit" className="input" value={form.unit} onChange={(e) => setForm((p) => ({ ...p, unit: e.target.value }))}>
                {UNITS.map((unit) => <option key={unit} value={unit}>{unit}</option>)}
              </Select>
            </Field>
            <Field label={t('admin.minStock')} htmlFor="ing-min"><input id="ing-min" type="number" min="0" step="0.001" className="input" value={form.min_stock} onChange={(e) => setForm((p) => ({ ...p, min_stock: e.target.value }))} /></Field>
          </div>
          <Field label={t('admin.purchasePrice')} htmlFor="ing-price"><input id="ing-price" type="number" min="0" step="0.01" className="input" value={form.purchase_price} onChange={(e) => setForm((p) => ({ ...p, purchase_price: e.target.value }))} /></Field>
          <label className="flex items-center gap-2 text-sm font-medium">
            <input type="checkbox" className="h-4 w-4 rounded border-stone-300 text-accent-600" checked={form.is_active} onChange={(e) => setForm((p) => ({ ...p, is_active: e.target.checked }))} />
            {t('common.active')}
          </label>
          {ingredientModal?.mode === 'create' && <p className="flex items-center gap-1 text-xs text-stone-500 dark:text-stone-400">{t('admin.stockIn')}: 0 <Icon name="arrowRight" className="h-3 w-3" /> {t('admin.currentStock')}</p>}
        </div>
      </Modal>

      <Modal
        open={Boolean(stockModal)}
        onClose={() => setStockModal(null)}
        title={`${t(stockModal?.type === 'receive' ? 'admin.stockIn' : stockModal?.type === 'write_off' ? 'admin.writeOff' : 'admin.adjust')} — ${stockModal?.ingredient?.name || ''}`}
        size="sm"
        footer={
          <>
            <button type="button" className="btn-outline" onClick={() => setStockModal(null)}>{t('common.cancel')}</button>
            <button type="button" className="btn-primary" onClick={submitStock} disabled={busy}>{busy && <Spinner className="h-4 w-4" />}{t('common.save')}</button>
          </>
        }
      >
        <div className="space-y-4">
          {stockModal?.type === 'adjust' ? (
            <Field label={`${t('admin.newStock')} (${t('admin.currentStock')}: ${formatNumber(stockModal.ingredient.current_stock, 3)} ${stockModal.ingredient.unit})`} htmlFor="st-new" required>
              <input id="st-new" type="number" min="0" step="0.001" className="input" value={stockForm.new_stock} onChange={(e) => setStockForm((p) => ({ ...p, new_stock: e.target.value }))} />
            </Field>
          ) : (
            <>
              <Field label={`${t('common.quantity')} (${stockModal?.ingredient?.unit || ''})`} htmlFor="st-qty" required>
                <input id="st-qty" type="number" min="0.001" step="0.001" className="input" value={stockForm.quantity} onChange={(e) => setStockForm((p) => ({ ...p, quantity: e.target.value }))} />
              </Field>
              {stockModal?.type === 'receive' && (
                <Field label={t('admin.purchasePrice')} htmlFor="st-cost">
                  <input id="st-cost" type="number" min="0" step="0.01" className="input" value={stockForm.unit_cost} onChange={(e) => setStockForm((p) => ({ ...p, unit_cost: e.target.value }))} />
                </Field>
              )}
              {stockModal?.type === 'write_off' && (
                <Field label={t('common.status')} htmlFor="st-type">
                  <Select id="st-type" className="input" value={stockForm.movement_type} onChange={(e) => setStockForm((p) => ({ ...p, movement_type: e.target.value }))}>
                    <option value="OUT">{t('admin.writeOff')}</option>
                    <option value="WASTE">{t('admin.waste')}</option>
                  </Select>
                </Field>
              )}
            </>
          )}
          <Field label={t('common.comment')} htmlFor="st-note">
            <input id="st-note" className="input" value={stockForm.note} onChange={(e) => setStockForm((p) => ({ ...p, note: e.target.value }))} maxLength={255} />
          </Field>
        </div>
      </Modal>

      <ConfirmDialog open={Boolean(deleteTarget)} message={`${t('common.confirmDelete')} ${deleteTarget?.name || ''}`} loading={busy} onCancel={() => setDeleteTarget(null)} onConfirm={remove} />
    </>
  );
}

function MovementsTab({ ingredients }) {
  const { t } = useI18n();
  const [page, setPage] = useState(1);
  const [ingredientFilter, setIngredientFilter] = useState('');
  const [typeFilter, setTypeFilter] = useState('');
  const query = useMemo(() => {
    const params = new URLSearchParams({ page: String(page), page_size: '15' });
    if (ingredientFilter) params.set('ingredient', ingredientFilter);
    if (typeFilter) params.set('movement_type', typeFilter);
    return params.toString();
  }, [page, ingredientFilter, typeFilter]);
  const { data, loading, error, reload } = useApi(`/warehouse/movements/?${query}`, [query]);
  const rows = data?.results || [];

  return (
    <>
      <div className="card flex flex-col gap-3 p-4 sm:flex-row">
        <Select className="input sm:w-64" value={ingredientFilter} onChange={(e) => { setIngredientFilter(e.target.value); setPage(1); }} aria-label={t('admin.ingredients')}>
          <option value="">{t('common.all')}</option>
          {ingredients.map((ingredient) => <option key={ingredient.id} value={ingredient.id}>{ingredient.name}</option>)}
        </Select>
        <Select className="input sm:w-56" value={typeFilter} onChange={(e) => { setTypeFilter(e.target.value); setPage(1); }} aria-label={t('common.status')}>
          <option value="">{t('common.all')}</option>
          {Object.keys(MOVEMENT_LABELS).map((type) => <option key={type} value={type}>{t(MOVEMENT_LABELS[type])}</option>)}
        </Select>
      </div>
      <div className="card overflow-hidden">
        {loading && !data ? <TableSkeleton rows={8} /> : error ? <ErrorState message={error} onRetry={reload} /> : rows.length === 0 ? (
          <EmptyState icon="history" title={t('common.empty')} />
        ) : (
          <div className={`table-wrap ${loading ? 'opacity-60' : ''}`}>
            <table className="data-table">
              <thead><tr><th>{t('common.time')}</th><th>{t('admin.ingredients')}</th><th>{t('common.status')}</th><th className="text-right">{t('common.quantity')}</th><th className="text-right">{t('admin.currentStock')}</th><th>{t('common.comment')}</th><th>{t('admin.staff')}</th></tr></thead>
              <tbody>
                {rows.map((movement) => (
                  <tr key={movement.id}>
                    <td className="whitespace-nowrap text-xs text-stone-500 dark:text-stone-400">{formatDate(movement.created_at, true)}</td>
                    <td className="font-medium">{movement.ingredient_name}</td>
                    <td><span className="badge bg-stone-100 text-stone-700 dark:bg-white/10 dark:text-stone-200">{t(MOVEMENT_LABELS[movement.movement_type] || 'common.status')}</span></td>
                    <td className={`text-right font-semibold ${Number(movement.quantity) < 0 ? 'text-red-600' : ''}`}>{formatNumber(movement.quantity, 3)} {movement.ingredient_unit}</td>
                    <td className="text-right">{formatNumber(movement.stock_after, 3)}</td>
                    <td className="max-w-[220px] truncate text-xs text-stone-500 dark:text-stone-400">{movement.note || (movement.order_number ? `#${movement.order_number}` : '—')}</td>
                    <td className="text-xs">{movement.created_by_name || '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <Pagination page={data?.page || 1} pages={data?.pages || 1} onChange={setPage} />
      </div>
    </>
  );
}

export default function WarehousePage() {
  const { t } = useI18n();
  const { user } = useAuth();
  const [tab, setTab] = useState('ingredients');
  const canWrite = user?.is_superuser || ['SUPER_ADMIN', 'OWNER', 'MANAGER', 'WAREHOUSE_MANAGER'].includes(user?.role);
  const { data: allIngredients } = useApi('/warehouse/ingredients/?page_size=100&ordering=name');

  return (
    <div className="space-y-5">
      <div>
        <h1 className="font-display text-3xl font-extrabold">{t('nav.warehouse')}</h1>
        <p className="mt-1 text-sm text-stone-500 dark:text-stone-400">{t('admin.ingredients')}: {(allIngredients?.results || []).filter((item) => item.is_low_stock).length} {t('admin.lowStock').toLowerCase()}</p>
      </div>
      <div className="flex gap-2">
        {['ingredients', 'movements'].map((key) => (
          <button key={key} type="button" onClick={() => setTab(key)} className={`rounded-xl px-4 py-2 text-sm font-semibold ${tab === key ? 'bg-accent-700 text-white' : 'bg-white text-stone-600 ring-1 ring-stone-200 dark:bg-white/5 dark:text-stone-300 dark:ring-white/10'}`}>
            {key === 'ingredients' ? t('admin.ingredients') : t('admin.movements')}
          </button>
        ))}
      </div>
      {tab === 'ingredients' ? <IngredientsTab canWrite={canWrite} /> : <MovementsTab ingredients={allIngredients?.results || []} />}
    </div>
  );
}
