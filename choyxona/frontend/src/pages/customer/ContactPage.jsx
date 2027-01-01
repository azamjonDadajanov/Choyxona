import useApi from '../../hooks/useApi';
import { useI18n } from '../../contexts/I18nContext';
import { ErrorState, Skeleton } from '../../components/ui';
import Icon from '../../components/Icon';
import { palette } from '../../theme/palette';

export default function ContactPage() {
  const { t } = useI18n();
  const { data: restaurant, loading, error, reload } = useApi('/restaurants/current/');

  return (
    <div className="container-x py-10 sm:py-14">
      <header className="mb-10 max-w-2xl">
        <p className="text-sm font-bold uppercase tracking-widest text-accent-600 dark:text-accent-400">Choyxona</p>
        <h1 className="mt-1 font-display text-4xl font-extrabold">{t('customer.contactTitle')}</h1>
        <p className="mt-2 text-stone-500 dark:text-stone-400">{t('customer.contactSubtitle')}</p>
      </header>

      {loading ? (
        <div className="grid gap-5 md:grid-cols-3">
          {[0, 1, 2].map((key) => <Skeleton key={key} className="h-36 w-full rounded-2xl" />)}
        </div>
      ) : error ? (
        <ErrorState message={error} onRetry={reload} />
      ) : (
        <>
          <div className="grid gap-5 md:grid-cols-3">
            <div className="card p-6">
              <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-xl bg-accent-50 text-accent-700 dark:bg-accent-500/10 dark:text-accent-300">
                <Icon name="leaf" className="h-6 w-6" />
              </div>
              <h2 className="font-display text-lg font-bold">{t('customer.address')}</h2>
              <p className="mt-2 text-sm text-stone-600 dark:text-stone-300">{restaurant?.address || '—'}</p>
            </div>
            <div className="card p-6">
              <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-xl bg-accent-50 text-accent-700 dark:bg-accent-500/10 dark:text-accent-300">
                <Icon name="phone" className="h-6 w-6" />
              </div>
              <h2 className="font-display text-lg font-bold">{t('customer.callUs')}</h2>
              <p className="mt-2 text-sm text-stone-600 dark:text-stone-300">
                {restaurant?.phone ? <a className="hover:text-accent-700 hover:underline dark:hover:text-accent-300" href={`tel:${restaurant.phone}`}>{restaurant.phone}</a> : '—'}
              </p>
              {restaurant?.email && (
                <p className="mt-1 text-sm text-stone-600 dark:text-stone-300">
                  <a className="hover:text-accent-700 hover:underline dark:hover:text-accent-300" href={`mailto:${restaurant.email}`}>{restaurant.email}</a>
                </p>
              )}
            </div>
            <div className="card p-6">
              <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-xl bg-blue-50 text-blue-700 dark:bg-blue-500/10 dark:text-blue-300">
                <Icon name="clock" className="h-6 w-6" />
              </div>
              <h2 className="font-display text-lg font-bold">{t('customer.workingHours')}</h2>
              <p className="mt-2 text-sm text-stone-600 dark:text-stone-300">
                {restaurant?.working_hours ? `${restaurant.working_hours.open} – ${restaurant.working_hours.close}` : '—'}
              </p>
              <p className="mt-1 text-sm font-semibold text-accent-700 dark:text-accent-300">
                {restaurant?.is_open_now ? t('customer.openNow') : t('customer.closedNow')}
              </p>
            </div>
          </div>

          <div className="mt-8 overflow-hidden rounded-3xl border border-stone-200 bg-white dark:border-white/10 dark:bg-stone-900">
            <div
              className="relative flex h-72 items-center justify-center text-white sm:h-80"
              style={{ backgroundImage: `radial-gradient(circle at 30% 30%, ${palette.accent[800]}, ${palette.accent[950]})` }}
            >
              <div className="absolute inset-0 opacity-20" style={{ backgroundImage: 'linear-gradient(rgba(255,255,255,.25) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,.25) 1px, transparent 1px)', backgroundSize: '48px 48px' }} aria-hidden="true" />
              <div className="relative text-center">
                <Icon name="map" className="mx-auto h-12 w-12" />
                <p className="mt-3 font-display text-2xl font-bold">{restaurant?.name}</p>
                <p className="mt-1 text-accent-100">{restaurant?.address}</p>
                <a
                  href={`https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(restaurant?.address || 'Tashkent')}`}
                  target="_blank"
                  rel="noreferrer"
                  className="btn-accent btn-sm mt-5"
                >
                  {t('customer.findUs')} <Icon name="arrowRight" />
                </a>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
