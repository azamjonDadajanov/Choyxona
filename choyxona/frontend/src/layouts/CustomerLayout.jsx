import { useEffect, useState } from 'react';
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { useCart } from '../contexts/CartContext';
import { useI18n } from '../contexts/I18nContext';
import { useTheme } from '../contexts/ThemeContext';
import { initials } from '../lib/format';
import Icon from '../components/Icon';

export function ThemeToggle({ className = '' }) {
  const { theme, toggleTheme } = useTheme();
  return (
    <button
      type="button"
      onClick={toggleTheme}
      className={`rounded-xl p-2 text-lg leading-none transition hover:bg-stone-100 dark:hover:bg-white/10 ${className}`}
      aria-label={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
      title={theme === 'dark' ? 'Light mode' : 'Dark mode'}
    >
      <Icon name={theme === 'dark' ? 'sun' : 'moon'} className="h-5 w-5" />
    </button>
  );
}

export function LanguageToggle({ className = '' }) {
  const { lang, toggleLang } = useI18n();
  return (
    <button
      type="button"
      onClick={toggleLang}
      className={`rounded-xl px-2.5 py-1.5 text-xs font-bold uppercase tracking-wide text-stone-600 transition hover:bg-stone-100 dark:text-stone-300 dark:hover:bg-white/10 ${className}`}
      aria-label="Change language"
    >
      {lang === 'uz' ? 'UZ' : 'RU'}
    </button>
  );
}

export function Logo({ light = false }) {
  return (
    <Link to="/" className="flex items-center gap-2.5">
      <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-accent-600 to-accent-800 text-white shadow-soft">
        <Icon name="coffee" className="h-5 w-5" />
      </span>
      <span className={`font-display text-xl font-extrabold tracking-tight ${light ? 'text-white' : 'text-stone-900 dark:text-white'}`}>
        Choyxona
      </span>
    </Link>
  );
}

export default function CustomerLayout() {
  const { t } = useI18n();
  const { user, isStaff, logout } = useAuth();
  const { count } = useCart();
  const [open, setOpen] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();

  useEffect(() => {
    setOpen(false);
    window.scrollTo({ top: 0 });
  }, [location.pathname]);

  const links = [
    { to: '/', label: t('nav.home'), end: true },
    { to: '/menu', label: t('nav.menu') },
    { to: '/reserve', label: t('nav.reserve') },
    { to: '/contact', label: t('nav.contact') },
  ];

  const handleLogout = async () => {
    await logout();
    navigate('/');
  };

  return (
    <div className="flex min-h-screen flex-col">
      <header className="sticky top-0 z-50 border-b border-stone-200/70 bg-stone-50/85 backdrop-blur-lg dark:border-white/10 dark:bg-stone-950/85">
        <div className="container-x flex h-16 items-center justify-between gap-3">
          <Logo />
          <nav className="hidden items-center gap-1 lg:flex" aria-label="Main navigation">
            {links.map((link) => (
              <NavLink
                key={link.to}
                to={link.to}
                end={link.end}
                className={({ isActive }) =>
                  `rounded-xl px-3.5 py-2 text-sm font-semibold transition ${
                    isActive
                      ? 'bg-accent-100 text-accent-800 dark:bg-accent-500/15 dark:text-accent-200'
                      : 'text-stone-600 hover:bg-stone-100 hover:text-stone-900 dark:text-stone-300 dark:hover:bg-white/5 dark:hover:text-white'
                  }`
                }
              >
                {link.label}
              </NavLink>
            ))}
          </nav>

          <div className="flex items-center gap-1.5">
            <LanguageToggle />
            <ThemeToggle />
            <Link
              to="/cart"
              className="relative rounded-xl p-2 text-xl leading-none transition hover:bg-stone-100 dark:hover:bg-white/10"
              aria-label={t('nav.cart')}
            >
              <Icon name="cart" className="h-5 w-5" />
              {count > 0 && (
                <span className="absolute -right-1 -top-1 flex h-5 min-w-[20px] items-center justify-center rounded-full bg-accent-700 px-1 text-[10px] font-bold text-white">
                  {count}
                </span>
              )}
            </Link>
            {user ? (
              <div className="hidden items-center gap-1.5 sm:flex">
                {isStaff && (
                  <Link to="/admin" className="btn-outline btn-sm">
                    {t('nav.admin')}
                  </Link>
                )}
                <Link to="/account" className="flex items-center gap-2 rounded-xl px-2 py-1.5 transition hover:bg-stone-100 dark:hover:bg-white/5" title={t('nav.account')}>
                  <span className="flex h-8 w-8 items-center justify-center rounded-full bg-accent-700 text-xs font-bold text-white">
                    {initials(user.full_name)}
                  </span>
                  <span className="max-w-[110px] truncate text-sm font-semibold">{user.first_name || user.full_name}</span>
                </Link>
                <button type="button" onClick={handleLogout} className="btn-ghost btn-sm">
                  {t('nav.logout')}
                </button>
              </div>
            ) : (
              <div className="hidden items-center gap-2 sm:flex">
                <Link to="/login" className="btn-ghost btn-sm">
                  {t('nav.login')}
                </Link>
                <Link to="/register" className="btn-primary btn-sm">
                  {t('nav.register')}
                </Link>
              </div>
            )}
            <button
              type="button"
              className="rounded-xl p-2 text-xl leading-none transition hover:bg-stone-100 dark:hover:bg-white/10 lg:hidden"
              onClick={() => setOpen((value) => !value)}
              aria-label="Toggle menu"
              aria-expanded={open}
            >
              <Icon name={open ? 'x' : 'menu'} className="h-5 w-5" />
            </button>
          </div>
        </div>

        {open && (
          <div className="border-t border-stone-200 bg-stone-50 px-4 pb-5 pt-3 dark:border-white/10 dark:bg-stone-950 lg:hidden">
            <nav className="flex flex-col gap-1" aria-label="Mobile navigation">
              {links.map((link) => (
                <NavLink
                  key={link.to}
                  to={link.to}
                  end={link.end}
                  className={({ isActive }) =>
                    `rounded-xl px-3 py-2.5 text-sm font-semibold ${
                      isActive ? 'bg-accent-100 text-accent-800 dark:bg-accent-500/15 dark:text-accent-200' : 'text-stone-700 dark:text-stone-200'
                    }`
                  }
                >
                  {link.label}
                </NavLink>
              ))}
            </nav>
            <div className="mt-4 flex flex-wrap gap-2 border-t border-stone-200 pt-4 dark:border-white/10">
              {user ? (
                <>
                  <Link to="/account" className="btn-outline btn-sm">{t('nav.account')}</Link>
                  {isStaff && <Link to="/admin" className="btn-primary btn-sm">{t('nav.admin')}</Link>}
                  <button type="button" onClick={handleLogout} className="btn-ghost btn-sm">{t('nav.logout')}</button>
                </>
              ) : (
                <>
                  <Link to="/login" className="btn-outline btn-sm">{t('nav.login')}</Link>
                  <Link to="/register" className="btn-primary btn-sm">{t('nav.register')}</Link>
                </>
              )}
            </div>
          </div>
        )}
      </header>

      <main className="flex-1">
        <Outlet />
      </main>

      <footer className="mt-16 border-t border-stone-200 bg-white/60 dark:border-white/10 dark:bg-stone-950">
        <div className="container-x grid gap-8 py-10 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <Logo />
            <p className="mt-3 max-w-xs text-sm text-stone-500 dark:text-stone-400">{t('customer.aboutText')}</p>
          </div>
          <div>
            <h3 className="mb-3 text-sm font-bold uppercase tracking-wide text-stone-500 dark:text-stone-400">{t('nav.menu')}</h3>
            <ul className="space-y-2 text-sm">
              <li><Link className="hover:text-accent-700 dark:hover:text-accent-300" to="/menu">{t('nav.menu')}</Link></li>
              <li><Link className="hover:text-accent-700 dark:hover:text-accent-300" to="/reserve">{t('nav.reserve')}</Link></li>
              <li><Link className="hover:text-accent-700 dark:hover:text-accent-300" to="/cart">{t('nav.cart')}</Link></li>
              <li><Link className="hover:text-accent-700 dark:hover:text-accent-300" to="/contact">{t('nav.contact')}</Link></li>
            </ul>
          </div>
          <div>
            <h3 className="mb-3 text-sm font-bold uppercase tracking-wide text-stone-500 dark:text-stone-400">{t('nav.accountArea')}</h3>
            <ul className="space-y-2 text-sm">
              <li><Link className="hover:text-accent-700 dark:hover:text-accent-300" to="/account">{t('nav.account')}</Link></li>
              <li><Link className="hover:text-accent-700 dark:hover:text-accent-300" to="/account?tab=orders">{t('customer.myOrders')}</Link></li>
              <li><Link className="hover:text-accent-700 dark:hover:text-accent-300" to="/account?tab=reservations">{t('customer.myReservations')}</Link></li>
            </ul>
          </div>
          <div>
            <h3 className="mb-3 text-sm font-bold uppercase tracking-wide text-stone-500 dark:text-stone-400">{t('nav.contact')}</h3>
            <ul className="space-y-2 text-sm text-stone-600 dark:text-stone-300">
              <li>Tashkent, Navoi street 12</li>
              <li>+998 71 200 12 12</li>
              <li>hello@choyxona.uz</li>
              <li>09:00 — 23:00</li>
            </ul>
          </div>
        </div>
        <div className="border-t border-stone-200 py-4 text-center text-xs text-stone-500 dark:border-white/10 dark:text-stone-400">
          © {new Date().getFullYear()} Choyxona. {t('customer.readyToVisit')}
        </div>
      </footer>
    </div>
  );
}
