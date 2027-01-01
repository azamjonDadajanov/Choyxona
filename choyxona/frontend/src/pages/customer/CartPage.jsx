import { Link } from 'react-router-dom';
import { useCart } from '../../contexts/CartContext';
import { useI18n } from '../../contexts/I18nContext';
import useApi from '../../hooks/useApi';
import { formatMoney } from '../../lib/format';
import Icon from '../../components/Icon';

export default function CartPage() {
  const { t } = useI18n();
  const { items, updateQuantity, removeItem, clearCart, subtotal, cartKey } = useCart();
  const { data: restaurant } = useApi('/restaurants/current/');
  const currency = restaurant?.currency || 'UZS';

  if (items.length === 0) {
    return (
      <div className="container-x py-16">
        <div className="card mx-auto max-w-lg px-6 py-14 text-center">
          <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-2xl bg-accent-50 text-accent-700 dark:bg-accent-500/10 dark:text-accent-300">
            <Icon name="cart" className="h-8 w-8" />
          </div>
          <h1 className="font-display text-3xl font-extrabold">{t('customer.emptyCart')}</h1>
          <p className="mt-2 text-stone-500 dark:text-stone-400">{t('customer.emptyCartText')}</p>
          <Link to="/menu" className="btn-primary mt-6">{t('customer.browseMenu')}</Link>
        </div>
      </div>
    );
  }

  return (
    <div className="container-x py-10">
      <h1 className="font-display text-4xl font-extrabold">{t('customer.yourCart')}</h1>
      <div className="mt-8 grid gap-8 lg:grid-cols-[1.4fr_.6fr]">
        <div className="space-y-4">
          {items.map((item) => {
            const key = cartKey(item);
            return (
              <div key={key} className="card flex flex-col gap-4 p-4 sm:flex-row sm:items-center">
                <div className="h-20 w-20 shrink-0 overflow-hidden rounded-xl bg-stone-200 dark:bg-white/5">
                  {item.image_src ? (
                    <img src={item.image_src} alt={item.name} className="h-full w-full object-cover" />
                  ) : (
                    <div className="flex h-full w-full items-center justify-center text-stone-400">
                      <Icon name="soup" className="h-7 w-7" />
                    </div>
                  )}
                </div>
                <div className="min-w-0 flex-1">
                  <p className="font-semibold">{item.name}</p>
                  {item.comment && <p className="mt-1 text-xs text-stone-500 dark:text-stone-400">“{item.comment}”</p>}
                  <p className="mt-1 text-sm text-stone-500 dark:text-stone-400">{formatMoney(item.price, currency)}</p>
                </div>
                <div className="flex items-center justify-between gap-4 sm:justify-end">
                  <div className="flex items-center rounded-xl border border-stone-300 dark:border-white/15">
                    <button type="button" className="px-3 py-2 font-bold" onClick={() => updateQuantity(key, item.quantity - 1)} aria-label="Decrease">−</button>
                    <span className="w-8 text-center text-sm font-bold">{item.quantity}</span>
                    <button type="button" className="px-3 py-2 font-bold" onClick={() => updateQuantity(key, item.quantity + 1)} aria-label="Increase">+</button>
                  </div>
                  <p className="w-28 text-right font-bold">{formatMoney(Number(item.price) * item.quantity, currency)}</p>
                  <button type="button" onClick={() => removeItem(key)} className="rounded-lg p-2 text-stone-400 hover:bg-red-50 hover:text-red-600 dark:hover:bg-red-500/10" aria-label={t('common.delete')}>
                    <Icon name="trash" className="h-5 w-5" />
                  </button>
                </div>
              </div>
            );
          })}
          <button type="button" onClick={clearCart} className="btn-ghost btn-sm text-red-600 dark:text-red-400">
            {t('common.reset')}
          </button>
        </div>

        <aside className="card h-fit p-6 lg:sticky lg:top-24">
          <h2 className="font-display text-xl font-bold">{t('customer.orderSummary')}</h2>
          <div className="mt-4 flex items-center justify-between text-sm">
            <span className="text-stone-500 dark:text-stone-400">{t('customer.subtotalLabel')}</span>
            <span className="font-semibold">{formatMoney(subtotal, currency)}</span>
          </div>
          <div className="mt-2 flex items-center justify-between text-sm text-stone-500 dark:text-stone-400">
            <span>{t('customer.serviceFee')}</span>
            <span>{restaurant?.service_fee_percent ? `${restaurant.service_fee_percent}%` : '0%'}</span>
          </div>
          <div className="mt-4 flex items-center justify-between border-t border-stone-200 pt-4 dark:border-white/10">
            <span className="font-semibold">{t('common.total')}</span>
            <span className="font-display text-2xl font-extrabold text-accent-800 dark:text-accent-300">{formatMoney(subtotal, currency)}</span>
          </div>
          <Link to="/checkout" className="btn-accent mt-6 w-full py-3">{t('customer.checkout')} <Icon name="arrowRight" /></Link>
          <Link to="/menu" className="btn-ghost mt-2 w-full">{t('customer.browseMenu')}</Link>
        </aside>
      </div>
    </div>
  );
}
