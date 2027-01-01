import { useCallback, useEffect, useState } from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import api from '../api/client';
import { useAuth } from '../contexts/AuthContext';
import { useI18n } from '../contexts/I18nContext';
import { initials } from '../lib/format';
import Icon from '../components/Icon';
import { LanguageToggle, ThemeToggle } from './CustomerLayout';

const OWNER = ['SUPER_ADMIN', 'OWNER'];
const MGMT = ['SUPER_ADMIN', 'OWNER', 'MANAGER'];
const FINANCE = ['SUPER_ADMIN', 'OWNER', 'MANAGER', 'CASHIER'];
const WAREHOUSE = ['SUPER_ADMIN', 'OWNER', 'MANAGER', 'WAREHOUSE_MANAGER', 'COOK'];
const KITCHEN = ['SUPER_ADMIN', 'OWNER', 'MANAGER', 'COOK'];

const NAV_ITEMS = [
  { to: '/admin', key: 'dashboard', icon: 'dashboard', roles: null, end: true },
  { to: '/admin/orders', key: 'orders', icon: 'receipt', roles: null },
  { to: '/admin/reservations', key: 'reservations', icon: 'calendar', roles: null },
  { to: '/admin/tables', key: 'tables', icon: 'armchair', roles: null },
  { to: '/admin/menu', key: 'menuMgmt', icon: 'book', roles: MGMT },
  { to: '/admin/warehouse', key: 'warehouse', icon: 'package', roles: WAREHOUSE },
  { to: '/admin/recipes', key: 'recipes', icon: 'chefHat', roles: KITCHEN },
  { to: '/admin/payments', key: 'payments', icon: 'creditCard', roles: FINANCE },
  { to: '/admin/expenses', key: 'expenses', icon: 'wallet', roles: MGMT },
  { to: '/admin/staff', key: 'staff', icon: 'users', roles: MGMT },
  { to: '/admin/reviews', key: 'reviews', icon: 'star', roles: MGMT },
  { to: '/admin/notifications', key: 'notifications', icon: 'bell', roles: null },
  { to: '/admin/reports', key: 'reports', icon: 'trendingUp', roles: FINANCE },
  { to: '/admin/settings', key: 'settings', icon: 'settings', roles: MGMT },
  { to: '/admin/audit', key: 'audit', icon: 'shield', roles: OWNER },
];

export default function AdminLayout() {
  const { t } = useI18n();
  const { user, logout, refreshUser } = useAuth();
  const [open, setOpen] = useState(false);
  const [unread, setUnread] = useState(0);
  const navigate = useNavigate();

  const isSuper = Boolean(user?.is_superuser);
  const visibleItems = NAV_ITEMS.filter((item) => !item.roles || isSuper || item.roles.includes(user?.role));

  const loadUnread = useCallback(async () => {
    try {
      const res = await api.get('/notifications/unread-count/');
      setUnread(res.data.unread || 0);
    } catch {
      // ignore background errors
    }
  }, []);

  useEffect(() => {
    refreshUser();
    loadUnread();
    const timer = setInterval(loadUnread, 30000);
    return () => clearInterval(timer);
  }, [loadUnread, refreshUser]);

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  return (
    <div className="min-h-screen bg-stone-50 dark:bg-stone-950">
      {open && <div className="fixed inset-0 z-40 bg-black/50 lg:hidden" onClick={() => setOpen(false)} aria-hidden="true" />}

      <aside
        className={`fixed inset-y-0 left-0 z-50 flex w-64 flex-col border-r border-stone-200 bg-white transition-transform dark:border-white/10 dark:bg-stone-900 lg:translate-x-0 ${
          open ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex h-16 items-center gap-2.5 border-b border-stone-200 px-5 dark:border-white/10">
          <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-accent-600 to-accent-800 text-white">
            <Icon name="coffee" className="h-5 w-5" />
          </span>
          <div className="min-w-0">
            <p className="font-display text-lg font-extrabold leading-tight">Choyxona</p>
            <p className="truncate text-[11px] font-medium uppercase tracking-wide text-stone-500 dark:text-stone-400">{t('nav.admin')}</p>
          </div>
          <button type="button" className="ml-auto rounded-lg p-1.5 text-stone-500 lg:hidden" onClick={() => setOpen(false)} aria-label={t('common.close')}>
            <Icon name="x" className="h-5 w-5" />
          </button>
        </div>
        <nav className="flex-1 space-y-1 overflow-y-auto p-3" aria-label="Admin navigation">
          {visibleItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              onClick={() => setOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-semibold transition ${
                  isActive
                    ? 'bg-accent-700 text-white shadow-sm dark:bg-accent-600'
                    : 'text-stone-600 hover:bg-stone-100 hover:text-stone-900 dark:text-stone-300 dark:hover:bg-white/5 dark:hover:text-white'
                }`
              }
            >
              <Icon name={item.icon} className="h-[18px] w-[18px] shrink-0" />
              <span className="truncate">{t(`nav.${item.key}`)}</span>
            </NavLink>
          ))}
        </nav>
        <div className="border-t border-stone-200 p-3 dark:border-white/10">
          <div className="flex items-center gap-3 rounded-xl bg-stone-50 p-3 dark:bg-white/5">
            <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-accent-700 text-xs font-bold text-white">
              {initials(user?.full_name)}
            </span>
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-semibold">{user?.full_name}</p>
              <p className="truncate text-xs text-stone-500 dark:text-stone-400">{t(`roles.${user?.role}`)}</p>
            </div>
          </div>
        </div>
      </aside>

      <div className="flex min-h-screen flex-col lg:pl-64">
        <header className="sticky top-0 z-30 flex h-16 items-center gap-3 border-b border-stone-200 bg-stone-50/85 px-4 backdrop-blur-lg dark:border-white/10 dark:bg-stone-950/85 sm:px-6">
          <button
            type="button"
            className="rounded-xl p-2 text-xl leading-none hover:bg-stone-100 dark:hover:bg-white/10 lg:hidden"
            onClick={() => setOpen(true)}
            aria-label="Open sidebar"
          >
            <Icon name="menu" className="h-5 w-5" />
          </button>
          <div className="min-w-0 flex-1">
            <p className="hidden truncate text-sm font-semibold text-stone-500 dark:text-stone-400 sm:block">{user?.restaurant_name || 'Choyxona'}</p>
          </div>
          <NavLink
            to="/admin/notifications"
            className="relative rounded-xl p-2 text-xl leading-none hover:bg-stone-100 dark:hover:bg-white/10"
            aria-label={t('nav.notifications')}
          >
            <Icon name="bell" className="h-5 w-5" />
            {unread > 0 && (
              <span className="absolute -right-0.5 -top-0.5 flex h-5 min-w-[20px] items-center justify-center rounded-full bg-red-600 px-1 text-[10px] font-bold text-white">
                {unread > 99 ? '99+' : unread}
              </span>
            )}
          </NavLink>
          <LanguageToggle />
          <ThemeToggle />
          <NavLink to="/" className="btn-ghost btn-sm hidden sm:inline-flex">
            {t('nav.home')}
          </NavLink>
          <button type="button" onClick={handleLogout} className="btn-outline btn-sm">
            {t('nav.logout')}
          </button>
        </header>
        <main className="flex-1 p-4 sm:p-6 lg:p-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
