import { Link } from 'react-router-dom';
import toast from 'react-hot-toast';
import useApi from '../../hooks/useApi';
import { useCart } from '../../contexts/CartContext';
import { useI18n } from '../../contexts/I18nContext';
import { CardSkeleton, ErrorState, Rating } from '../../components/ui';
import Icon from '../../components/Icon';
import { formatMoney, localized } from '../../lib/format';

const HERO_IMAGE =
  'https://images.unsplash.com/photo-1512058564366-18510be2db19?auto=format&fit=crop&w=1600&q=80';

export function MenuItemCard({ item, currency }) {
  const { t, lang } = useI18n();
  const { addItem } = useCart();
  return (
    <article className="card group flex flex-col overflow-hidden transition duration-300 hover:-translate-y-1 hover:shadow-soft">
      <Link to={`/menu/${item.id}`} className="relative block aspect-[4/3] overflow-hidden bg-stone-200 dark:bg-white/5">
        {item.image_src ? (
          <img
            src={item.image_src}
            alt={localized(item, 'name', lang)}
            loading="lazy"
            className="h-full w-full object-cover transition duration-500 group-hover:scale-105"
          />
        ) : (
          <div className="flex h-full w-full items-center justify-center bg-accent-100 text-accent-700 dark:bg-accent-900/40 dark:text-accent-300">
            <Icon name="soup" className="h-12 w-12" />
          </div>
        )}
        {item.is_featured && (
          <span className="badge absolute left-3 top-3 bg-accent-700 text-white shadow">
            <Icon name="sparkles" className="h-3.5 w-3.5" /> {t('admin.featuredLabel')}
          </span>
        )}
      </Link>
      <div className="flex flex-1 flex-col p-4">
        <div className="flex items-start justify-between gap-2">
          <Link to={`/menu/${item.id}`} className="font-display text-lg font-bold leading-snug hover:text-accent-700 dark:hover:text-accent-300">
            {localized(item, 'name', lang)}
          </Link>
        </div>
        <p className="mt-1 line-clamp-2 flex-1 text-sm text-stone-500 dark:text-stone-400">
          {localized(item, 'description', lang) || '—'}
        </p>
        <div className="mt-2 flex items-center justify-between gap-2 text-xs text-stone-500 dark:text-stone-400">
          <Rating value={item.rating_avg} count={item.rating_count} size="text-xs" />
          <span className="inline-flex items-center gap-1">
            <Icon name="clock" className="h-3.5 w-3.5" /> {item.prep_time_minutes} {t('customer.min')}
          </span>
        </div>
        <div className="mt-4 flex items-center justify-between gap-3">
          <span className="font-display text-xl font-bold text-accent-800 dark:text-accent-300">
            {formatMoney(item.price, currency)}
          </span>
          <button
            type="button"
            className="btn-accent btn-sm"
            onClick={() => {
              addItem(item);
              toast.success(t('customer.addedToCart'));
            }}
          >
            + {t('customer.addToCart')}
          </button>
        </div>
      </div>
    </article>
  );
}

export default function HomePage() {
  const { t, lang } = useI18n();
  const { data: restaurant, loading: rLoading, error: rError, reload } = useApi('/restaurants/current/');
  const { data: featured, loading: fLoading } = useApi('/menu/items/?featured=true&page_size=6&ordering=-rating_avg');
  const currency = restaurant?.currency || 'UZS';
  const items = featured?.results || [];

  return (
    <div>
      <section className="relative overflow-hidden bg-accent-950 text-white">
        <div className="absolute inset-0">
          <img src={HERO_IMAGE} alt="" className="h-full w-full object-cover opacity-35" />
          <div className="absolute inset-0 bg-gradient-to-r from-accent-950 via-accent-950/85 to-accent-900/40" />
        </div>
        <div className="container-x relative grid gap-10 py-16 sm:py-20 lg:grid-cols-[1.15fr_.85fr] lg:py-28">
          <div className="animate-fade-up">
            <span className="badge bg-accent-500/20 text-accent-200 ring-1 ring-accent-400/40">
              <Icon name="leaf" className="h-3.5 w-3.5" /> {t('customer.heroBadge')}
            </span>
            <h1 className="mt-5 max-w-2xl font-display text-4xl font-extrabold leading-tight sm:text-5xl lg:text-6xl">
              {restaurant?.name || 'Choyxona'} — {t('customer.heroTitle')}
            </h1>
            <p className="mt-5 max-w-xl text-base leading-relaxed text-accent-100 sm:text-lg">
              {restaurant?.description || t('customer.heroSubtitle')}
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link to="/menu" className="btn-accent px-6 py-3 text-base">{t('customer.viewMenu')}</Link>
              <Link to="/reserve" className="btn border border-white/30 bg-white/10 px-6 py-3 text-base text-white backdrop-blur hover:bg-white/20">
                {t('customer.bookTable')}
              </Link>
            </div>
            <dl className="mt-10 grid max-w-lg grid-cols-2 gap-4 text-sm sm:grid-cols-3">
              <div className="rounded-2xl bg-white/10 p-4 backdrop-blur">
                <dt className="text-accent-200">{t('customer.workingHours')}</dt>
                <dd className="mt-1 font-semibold">{restaurant?.working_hours ? `${restaurant.working_hours.open} – ${restaurant.working_hours.close}` : '—'}</dd>
              </div>
              <div className="rounded-2xl bg-white/10 p-4 backdrop-blur">
                <dt className="text-accent-200">{t('nav.contact')}</dt>
                <dd className="mt-1 font-semibold">{restaurant?.phone || '—'}</dd>
              </div>
              <div className="rounded-2xl bg-white/10 p-4 backdrop-blur max-sm:col-span-2">
                <dt className="text-accent-200">{t('customer.address')}</dt>
                <dd className="mt-1 font-semibold">{restaurant?.address || '—'}</dd>
              </div>
            </dl>
          </div>
          <div className="hidden items-end lg:flex">
            <div className="w-full rounded-3xl border border-white/15 bg-white/10 p-6 backdrop-blur-lg">
              <div className="flex items-center justify-between">
                <p className="font-display text-lg font-bold">{t('customer.featured')}</p>
                <span className={`badge ${restaurant?.is_open_now ? 'bg-emerald-400/20 text-emerald-200' : 'bg-red-400/20 text-red-200'}`}>
                  <span className="h-1.5 w-1.5 rounded-full bg-current" aria-hidden="true" />
                  {restaurant?.is_open_now ? t('customer.openNow') : t('customer.closedNow')}
                </span>
              </div>
              <div className="mt-5 space-y-3 text-sm">
                {items.slice(0, 3).map((item, index) => (
                  <div key={item.id} className="flex items-center justify-between gap-3 rounded-xl bg-black/20 px-4 py-3">
                    <span className="flex min-w-0 items-center gap-2 font-medium">
                      <Icon name="soup" className="h-4 w-4 shrink-0" /> <span className="truncate">{localized(item, 'name', lang)}</span>
                    </span>
                    <span className="inline-flex shrink-0 items-center gap-1 text-accent-100">
                      <Icon name="star" className="h-3.5 w-3.5 fill-current" /> {Number(item.rating_avg).toFixed(1)}
                    </span>
                  </div>
                ))}
                {!fLoading && items.length === 0 && (
                  <p className="text-sm text-accent-100/80">{t('common.noData')}</p>
                )}
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="container-x py-16">
        <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="text-sm font-bold uppercase tracking-widest text-accent-600 dark:text-accent-400">{t('nav.menu')}</p>
            <h2 className="mt-1 font-display text-3xl font-extrabold sm:text-4xl">{t('customer.featured')}</h2>
            <p className="mt-2 text-stone-500 dark:text-stone-400">{t('customer.featuredSubtitle')}</p>
          </div>
          <Link to="/menu" className="btn-outline">{t('customer.viewMenu')} <Icon name="arrowRight" /></Link>
        </div>
        {rError && <ErrorState message={rError} onRetry={reload} />}
        {fLoading || rLoading ? (
          <CardSkeleton count={6} />
        ) : items.length ? (
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {items.map((item) => (
              <MenuItemCard key={item.id} item={item} currency={currency} />
            ))}
          </div>
        ) : (
          <div className="card p-10 text-center text-stone-500 dark:text-stone-400">{t('common.noData')}</div>
        )}
      </section>

      <section className="bg-white py-16 dark:bg-stone-900">
        <div className="container-x grid items-center gap-10 lg:grid-cols-2">
          <div className="overflow-hidden rounded-3xl shadow-soft">
            <img
              src="https://images.unsplash.com/photo-1544787219-7f47ccb76574?auto=format&fit=crop&w=1200&q=80"
              alt="Traditional tea"
              loading="lazy"
              className="aspect-[4/3] w-full object-cover"
            />
          </div>
          <div>
            <p className="text-sm font-bold uppercase tracking-widest text-accent-600 dark:text-accent-400">Choyxona</p>
            <h2 className="mt-1 font-display text-3xl font-extrabold sm:text-4xl">{t('customer.aboutTitle')}</h2>
            <p className="mt-4 leading-relaxed text-stone-600 dark:text-stone-300">{restaurant?.description || t('customer.aboutText')}</p>
            <div className="mt-8 grid grid-cols-3 gap-4">
              {[
                { value: '25+', label: t('customer.menuTitle') },
                { value: '10', label: t('nav.tables') },
                { value: '4.8', label: t('customer.reviews') },
              ].map((stat) => (
                <div key={stat.label} className="rounded-2xl bg-accent-50 p-4 text-center dark:bg-white/5">
                  <p className="font-display text-2xl font-extrabold text-accent-800 dark:text-accent-300">{stat.value}</p>
                  <p className="mt-1 text-xs font-medium text-stone-500 dark:text-stone-400">{stat.label}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      <section className="container-x py-16">
        <div className="relative overflow-hidden rounded-3xl bg-gradient-to-r from-accent-800 to-accent-600 px-6 py-12 text-center text-white sm:px-12">
          <div className="absolute -right-10 -top-10 h-48 w-48 rounded-full bg-accent-500/30 blur-2xl" aria-hidden="true" />
          <h2 className="font-display text-3xl font-extrabold sm:text-4xl">{t('customer.readyToVisit')}</h2>
          <p className="mx-auto mt-3 max-w-xl text-accent-100">{t('customer.reserveSubtitle')}</p>
          <div className="mt-7 flex flex-wrap justify-center gap-3">
            <Link to="/reserve" className="btn-accent px-6 py-3">{t('customer.bookTable')}</Link>
            <Link to="/contact" className="btn border border-white/30 bg-white/10 px-6 py-3 text-white hover:bg-white/20">{t('nav.contact')}</Link>
          </div>
        </div>
      </section>
    </div>
  );
}
