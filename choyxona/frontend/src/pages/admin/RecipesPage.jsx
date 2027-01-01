import { useState } from 'react';
import toast from 'react-hot-toast';
import api, { getErrorMessage } from '../../api/client';
import { useAuth } from '../../contexts/AuthContext';
import { useI18n } from '../../contexts/I18nContext';
import useApi from '../../hooks/useApi';
import { EmptyState, ErrorState, Field, Skeleton, Spinner } from '../../components/ui';
import Select from '../../components/Select';
import Icon from '../../components/Icon';
import { formatMoney, formatNumber, localized } from '../../lib/format';

export default function RecipesPage() {
  const { t, lang } = useI18n();
  const { user } = useAuth();
  const canWrite = user?.is_superuser || ['SUPER_ADMIN', 'OWNER', 'MANAGER'].includes(user?.role);
  const { data: itemsData, loading: itemsLoading, error: itemsError, reload: reloadItems } = useApi('/menu/items/?page_size=100&ordering=name', []);
  const { data: ingredientsData } = useApi('/warehouse/ingredients/?page_size=100&ordering=name', []);
  const [selectedId, setSelectedId] = useState('');
  const [newRow, setNewRow] = useState({ ingredient: '', quantity: '' });
  const [busy, setBusy] = useState('');
  const [editing, setEditing] = useState(null); // {id, quantity}

  const items = itemsData?.results || [];
  const ingredients = (ingredientsData?.results || []).filter((item) => item.is_active);
  const selected = items.find((item) => String(item.id) === String(selectedId)) || null;

  const { data: recipeData, loading: recipeLoading, error: recipeError, reload: reloadRecipe } = useApi(
    selectedId ? `/recipes/?menu_item=${selectedId}&page_size=100` : '',
    [selectedId],
    { skip: !selectedId },
  );
  const recipe = recipeData?.results || [];

  const reloadAll = () => {
    reloadRecipe(true);
    reloadItems(true);
  };

  const addRow = async () => {
    if (!selectedId || !newRow.ingredient || !Number(newRow.quantity)) {
      toast.error(t('common.errorTitle'));
      return;
    }
    setBusy('add');
    try {
      await api.post('/recipes/', { menu_item: Number(selectedId), ingredient: Number(newRow.ingredient), quantity: newRow.quantity });
      toast.success(t('common.saved'));
      setNewRow({ ingredient: '', quantity: '' });
      reloadAll();
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setBusy('');
    }
  };

  const saveQuantity = async (row) => {
    setBusy(`edit-${row.id}`);
    try {
      await api.patch(`/recipes/${row.id}/`, { quantity: editing.quantity });
      toast.success(t('common.saved'));
      setEditing(null);
      reloadAll();
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setBusy('');
    }
  };

  const removeRow = async (row) => {
    setBusy(`del-${row.id}`);
    try {
      await api.delete(`/recipes/${row.id}/`);
      toast.success(t('common.deleted'));
      reloadAll();
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setBusy('');
    }
  };

  return (
    <div className="space-y-5">
      <div>
        <h1 className="font-display text-3xl font-extrabold">{t('nav.recipes')}</h1>
        <p className="mt-1 text-sm text-stone-500 dark:text-stone-400">{t('admin.recipeFor')} {t('admin.recipeCost')} / {t('admin.margin')}</p>
      </div>

      <div className="card p-5">
        <Field label={t('admin.selectItem')} htmlFor="recipe-item">
          <Select id="recipe-item" className="input max-w-xl" value={selectedId} onChange={(e) => { setSelectedId(e.target.value); setEditing(null); }}>
            <option value="">— {t('admin.selectItem')} —</option>
            {items.map((item) => (
              <option key={item.id} value={item.id}>{localized(item, 'name', lang)} — {formatMoney(item.price, 'UZS')}</option>
            ))}
          </Select>
        </Field>
        {itemsError && <p className="mt-2 text-sm text-red-600">{itemsError}</p>}
      </div>

      {itemsLoading ? (
        <Skeleton className="h-56 w-full rounded-2xl" />
      ) : !selected ? (
        <div className="card"><EmptyState icon="chefHat" title={t('admin.selectItem')} /></div>
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-3">
            <div className="card p-5">
              <p className="text-xs font-semibold uppercase tracking-wide text-stone-500 dark:text-stone-400">{t('common.price')}</p>
              <p className="mt-2 font-display text-2xl font-bold">{formatMoney(selected.price, 'UZS')}</p>
            </div>
            <div className="card p-5">
              <p className="text-xs font-semibold uppercase tracking-wide text-stone-500 dark:text-stone-400">{t('admin.recipeCost')}</p>
              <p className="mt-2 font-display text-2xl font-bold text-amber-700 dark:text-amber-300">{formatMoney(selected.recipe_cost, 'UZS')}</p>
            </div>
            <div className="card p-5">
              <p className="text-xs font-semibold uppercase tracking-wide text-stone-500 dark:text-stone-400">{t('admin.margin')}</p>
              <p className="mt-2 font-display text-2xl font-bold text-emerald-700 dark:text-emerald-300">{formatMoney(selected.margin, 'UZS')}</p>
            </div>
          </div>

          <div className="card overflow-hidden">
            {recipeLoading && !recipeData ? (
              <div className="space-y-3 p-4">{[0, 1, 2].map((key) => <Skeleton key={key} className="h-11 w-full" />)}</div>
            ) : recipeError ? (
              <ErrorState message={recipeError} onRetry={reloadRecipe} />
            ) : recipe.length === 0 ? (
              <EmptyState icon="chefHat" title={t('common.noData')} text={t('admin.addIngredient')} />
            ) : (
              <div className="table-wrap">
                <table className="data-table">
                  <thead><tr><th>{t('admin.ingredients')}</th><th className="text-right">{t('common.quantity')}</th><th className="text-right">{t('admin.purchasePrice')}</th><th className="text-right">{t('admin.recipeCost')}</th>{canWrite && <th className="text-right">{t('common.actions')}</th>}</tr></thead>
                  <tbody>
                    {recipe.map((row) => (
                      <tr key={row.id}>
                        <td className="font-medium">{row.ingredient_name}</td>
                        <td className="text-right">
                          {editing?.id === row.id ? (
                            <input type="number" min="0.001" step="0.001" className="input ml-auto w-28 py-1.5 text-right" value={editing.quantity} onChange={(e) => setEditing((p) => ({ ...p, quantity: e.target.value }))} aria-label={t('common.quantity')} />
                          ) : (
                            <span>{formatNumber(row.quantity, 3)} {row.ingredient_unit}</span>
                          )}
                        </td>
                        <td className="text-right">{formatMoney(row.purchase_price, 'UZS')}</td>
                        <td className="text-right font-semibold">{formatMoney(row.cost, 'UZS')}</td>
                        {canWrite && (
                          <td className="text-right">
                            <div className="flex justify-end gap-1.5">
                              {editing?.id === row.id ? (
                                <>
                                  <button type="button" className="btn-primary btn-sm" onClick={() => saveQuantity(row)} disabled={busy === `edit-${row.id}`}>
                                    {busy === `edit-${row.id}` && <Spinner className="h-3.5 w-3.5" />}{t('common.save')}
                                  </button>
                                  <button type="button" className="btn-outline btn-sm" onClick={() => setEditing(null)}>{t('common.cancel')}</button>
                                </>
                              ) : (
                                <>
                                  <button type="button" className="btn-outline btn-sm" onClick={() => setEditing({ id: row.id, quantity: row.quantity })}>{t('common.edit')}</button>
                                  <button type="button" className="btn-ghost btn-sm text-red-600 dark:text-red-400" onClick={() => removeRow(row)} disabled={busy === `del-${row.id}`}><Icon name="trash" className="h-4 w-4" /></button>
                                </>
                              )}
                            </div>
                          </td>
                        )}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          {canWrite && (
            <div className="card p-5">
              <h2 className="font-display text-lg font-bold">{t('admin.addIngredient')}</h2>
              <div className="mt-3 grid gap-3 sm:grid-cols-[1fr_160px_auto]">
                <Select className="input" value={newRow.ingredient} onChange={(e) => setNewRow((p) => ({ ...p, ingredient: e.target.value }))} aria-label={t('admin.ingredients')}>
                  <option value="">{t('admin.ingredients')}</option>
                  {ingredients.filter((ing) => !recipe.some((row) => row.ingredient === ing.id)).map((ingredient) => (
                    <option key={ingredient.id} value={ingredient.id}>{ingredient.name} ({ingredient.unit}) — {formatMoney(ingredient.purchase_price, 'UZS')}</option>
                  ))}
                </Select>
                <input type="number" min="0.001" step="0.001" className="input" placeholder={t('common.quantity')} value={newRow.quantity} onChange={(e) => setNewRow((p) => ({ ...p, quantity: e.target.value }))} aria-label={t('common.quantity')} />
                <button type="button" className="btn-primary" onClick={addRow} disabled={busy === 'add'}>
                  {busy === 'add' && <Spinner className="h-4 w-4" />}
                  + {t('common.add')}
                </button>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
