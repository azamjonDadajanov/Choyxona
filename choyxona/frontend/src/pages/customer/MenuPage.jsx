import { useMemo, useState } from 'react';
import useApi from '../../hooks/useApi';
import { useI18n } from '../../contexts/I18nContext';
import { CardSkeleton, EmptyState, ErrorState, Pagination, Skeleton } from '../../components/ui';
import Icon from '../../components/Icon';
import Select from '../../components/Select';
import { localized } from '../../lib/format';
import { MenuItemCard } from './HomePage';

export default function MenuPage() {
  const { t, lang } = useI18n();
  const [category, setCategory] = useState('');
  const [search, setSearch] = useState('');
  const [ordering, setOrdering] = useState('');
  const [page, setPage] = useState(1);

  const { data: restaurant } = useApi('/restaurants/current/');
  const { data: categories } = useApi('/menu/categories/?page_size=100&ordering=sort_order');

  const query = useMemo(() => {
    const params = new URLSearchParams();
    params.set('is_available', 'true');
    params.set('page', String(page));
    params.set('page_size', '9');
    if (category) params.set('category', category);
    if (search.trim()) params.set('search', search.trim());
    if (ordering) params.set('ordering', ordering);
    return params.toString();
  }, [category, search, ordering, page]);

  const { data, loading, error, reload } = useApi(`/menu/items/?${query}`, [query]);
  const currency = restaurant?.currency || 'UZS';
  const items = data?.results || [];

  const resetPage = (setter) => (value) => {
    setter(value);
    setPage(1);
  };

  return (
    <div className="container-x py-10 sm:py-14">
      <header className="mb-8 max-w-2xl">
        <p className="text-sm font-bold uppercase tracking-widest text-accent-600 dark:text-accent-400">Choyxona</p>
        <h1 className="mt-1 font-display text-4xl font-extrabold">{t('customer.menuTitle')}</h1>
        <p className="mt-2 text-stone-500 dark:text-stone-400">{t('customer.menuSubtitle')}</p>
      </header>

      <div className="card mb-8 flex flex-col gap-4 p-4 lg:flex-row lg:items-center">
        <div className="relative flex-1">
          <span className="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 text-stone-400" aria-hidden="true">
            <Icon name="search" className="h-[18px] w-[18px]" />
          </span>
          <input
            type="search"
            value={search}
            onChange={(event) => resetPage(setSearch)(event.target.value)}
            placeholder={t('customer.searchMenu')}
            className="input pl-10"
            aria-label={t('common.search')}
          />
        </div>
        <Select
          value={ordering}
          onChange={(event) => resetPage(setOrdering)(event.target.value)}
          className="input lg:w-60"
          aria-label={t('customer.sortDefault')}
        >
          <option value="">{t('customer.sortDefault')}</option>
          <option value="price">{t('customer.sortPriceAsc')}</option>
          <option value="-price">{t('customer.sortPriceDesc')}</option>
          <option value="-rating_avg">{t('customer.sortRating')}</option>
        </Select>
      </div>

      <div className="mb-8 flex gap-2 overflow-x-auto pb-2">
        <button
          type="button"
          onClick={() => resetPage(setCategory)('')}
          className={`whitespace-nowrap rounded-full px-4 py-2 text-sm font-semibold transition ${
            category === '' ? 'bg-accent-700 text-white' : 'bg-white text-stone-600 ring-1 ring-stone-200 hover:ring-accent-400 dark:bg-white/5 dark:text-stone-300 dark:ring-white/10'
          }`}
        >
          {t('customer.allCategories')}
        </button>
        {(categories?.results || []).map((cat) => (
          <button
            key={cat.id}
            type="button"
            onClick={() => resetPage(setCategory)(String(cat.id))}
            className={`whitespace-nowrap rounded-full px-4 py-2 text-sm font-semibold transition ${
              category === String(cat.id) ? 'bg-accent-700 text-white' : 'bg-white text-stone-600 ring-1 ring-stone-200 hover:ring-accent-400 dark:bg-white/5 dark:text-stone-300 dark:ring-white/10'
            }`}
          >
            {localized(cat, 'name', lang)}
          </button>
        ))}
      </div>

      {loading && !data ? (
        <CardSkeleton count={6} />
      ) : error ? (
        <ErrorState message={error} onRetry={reload} />
      ) : items.length === 0 ? (
        <div className="card">
          <EmptyState icon="search" title={t('common.empty')} text={t('customer.menuSubtitle')} />
        </div>
      ) : (
        <>
          <div className={`grid gap-5 sm:grid-cols-2 lg:grid-cols-3 ${loading ? 'opacity-60' : ''}`}>
            {items.map((item) => (
              <MenuItemCard key={item.id} item={item} currency={currency} />
            ))}
          </div>
          <Pagination page={data?.page || 1} pages={data?.pages || 1} onChange={setPage} />
        </>
      )}
    </div>
  );
}
