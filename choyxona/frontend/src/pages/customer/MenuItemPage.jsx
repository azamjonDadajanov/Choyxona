import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import toast from 'react-hot-toast';
import useApi from '../../hooks/useApi';
import { useCart } from '../../contexts/CartContext';
import { useI18n } from '../../contexts/I18nContext';
import { ErrorState, Rating, Skeleton } from '../../components/ui';
import Icon from '../../components/Icon';
import { formatDate, formatMoney, localized } from '../../lib/format';

export default function MenuItemPage() {
  const { id } = useParams();
  const { t, lang } = useI18n();
  const { addItem } = useCart();
  const [quantity, setQuantity] = useState(1);
  const [comment, setComment] = useState('');
  const { data: item, loading, error, reload } = useApi(`/menu/items/${id}/`);
  const { data: reviewsData } = useApi(`/reviews/?menu_item=${id}&ordering=-created_at&page_size=6`);
  const { data: restaurant } = useApi('/restaurants/current/');
  const currency = restaurant?.currency || 'UZS';

  if (loading) {
    return (
      <div className="container-x grid gap-8 py-10 lg:grid-cols-2">
        <Skeleton className="aspect-[4/3] w-full rounded-3xl" />
        <div className="space-y-4">
          <Skeleton className="h-10 w-2/3" />
          <Skeleton className="h-5 w-1/3" />
          <Skeleton className="h-24 w-full" />
          <Skeleton className="h-12 w-48" />
        </div>
      </div>
    );
  }
  if (error || !item) return <div className="container-x py-10"><ErrorState message={error || 'Not found'} onRetry={reload} /></div>;

  const reviews = reviewsData?.results || [];

  const handleAdd = () => {
    addItem(item, quantity, comment);
    toast.success(t('customer.addedToCart'));
    setComment('');
    setQuantity(1);
  };

  return (
    <div className="container-x py-8 sm:py-12">
      <Link to="/menu" className="mb-6 inline-flex items-center gap-2 text-sm font-semibold text-accent-700 hover:underline dark:text-accent-300">
        <Icon name="arrowLeft" /> {t('customer.backToMenu')}
      </Link>

      <div className="grid gap-8 lg:grid-cols-[1.05fr_.95fr]">
        <div className="overflow-hidden rounded-3xl bg-stone-200 shadow-soft dark:bg-white/5">
          {item.image_src ? (
            <img src={item.image_src} alt={localized(item, 'name', lang)} className="aspect-[4/3] w-full object-cover" />
          ) : (
            <div className="flex aspect-[4/3] items-center justify-center text-stone-400">
              <Icon name="soup" className="h-16 w-16" />
            </div>
          )}
        </div>

        <div>
          {item.category_name && (
            <span className="badge bg-accent-100 text-accent-800 dark:bg-accent-500/15 dark:text-accent-300">
              {localized({ name: item.category_name, name_ru: item.category_name_ru }, 'name', lang)}
            </span>
          )}
          <h1 className="mt-3 font-display text-4xl font-extrabold">{localized(item, 'name', lang)}</h1>
          <div className="mt-3 flex flex-wrap items-center gap-4 text-sm text-stone-500 dark:text-stone-400">
            <Rating value={item.rating_avg} count={item.rating_count} />
            <span className="inline-flex items-center gap-1">
              <Icon name="clock" className="h-4 w-4" /> {item.prep_time_minutes} {t('customer.min')}
            </span>
            {!item.is_available && <span className="badge bg-red-100 text-red-700">{t('admin.availability')}: {t('common.no')}</span>}
          </div>
          <p className="mt-5 leading-relaxed text-stone-600 dark:text-stone-300">
            {localized(item, 'description', lang) || '—'}
          </p>
          <p className="mt-6 font-display text-3xl font-extrabold text-accent-800 dark:text-accent-300">
            {formatMoney(item.price, currency)}
          </p>

          {item.is_available && (
            <div className="card mt-6 space-y-4 p-5">
              <div className="flex flex-wrap items-end gap-4">
                <div>
                  <label className="label" htmlFor="qty">{t('common.quantity')}</label>
                  <div className="flex items-center rounded-xl border border-stone-300 dark:border-white/15">
                    <button type="button" className="px-4 py-2.5 text-lg font-bold" onClick={() => setQuantity((q) => Math.max(1, q - 1))} aria-label="Decrease">−</button>
                    <input
                      id="qty"
                      type="number"
                      min="1"
                      max="50"
                      value={quantity}
                      onChange={(event) => setQuantity(Math.max(1, Math.min(50, Number(event.target.value) || 1)))}
                      className="w-14 border-0 bg-transparent p-0 text-center text-base font-bold focus:ring-0"
                    />
                    <button type="button" className="px-4 py-2.5 text-lg font-bold" onClick={() => setQuantity((q) => Math.min(50, q + 1))} aria-label="Increase">+</button>
                  </div>
                </div>
                <div className="min-w-[200px] flex-1">
                  <label className="label" htmlFor="comment">{t('customer.instructions')}</label>
                  <input id="comment" value={comment} onChange={(event) => setComment(event.target.value)} className="input" maxLength={255} placeholder={t('common.optional')} />
                </div>
              </div>
              <button type="button" className="btn-accent w-full py-3 text-base" onClick={handleAdd}>
                <Icon name="cart" /> {t('customer.addToCart')} · {formatMoney(Number(item.price) * quantity, currency)}
              </button>
            </div>
          )}
        </div>
      </div>

      <section className="mt-14">
        <h2 className="font-display text-2xl font-extrabold">{t('customer.reviews')} <span className="text-stone-400">({item.rating_count})</span></h2>
        {reviews.length === 0 ? (
          <p className="mt-4 text-sm text-stone-500 dark:text-stone-400">{t('customer.noReviews')}</p>
        ) : (
          <div className="mt-5 grid gap-4 md:grid-cols-2">
            {reviews.map((review) => (
              <article key={review.id} className="card p-5">
                <div className="flex items-center justify-between gap-3">
                  <div className="flex items-center gap-2.5">
                    <span className="flex h-9 w-9 items-center justify-center rounded-full bg-accent-100 text-sm font-bold text-accent-800 dark:bg-accent-500/20 dark:text-accent-200">
                      {review.user_name?.[0] || 'G'}
                    </span>
                    <div>
                      <p className="text-sm font-semibold">{review.user_name}</p>
                      <p className="text-xs text-stone-400">{formatDate(review.created_at)}</p>
                    </div>
                  </div>
                  <Rating value={review.rating} />
                </div>
                {review.comment && <p className="mt-3 text-sm text-stone-600 dark:text-stone-300">{review.comment}</p>}
                {review.admin_reply && (
                  <div className="mt-3 rounded-xl bg-accent-50 p-3 text-sm dark:bg-white/5">
                    <p className="font-semibold text-accent-800 dark:text-accent-300">Choyxona</p>
                    <p className="mt-1 text-stone-600 dark:text-stone-300">{review.admin_reply}</p>
                  </div>
                )}
              </article>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
