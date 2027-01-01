import { Suspense, lazy } from 'react';
import { Link, Route, Routes } from 'react-router-dom';
import { Spinner } from './components/ui';
import Icon from './components/Icon';
import CustomerLayout from './layouts/CustomerLayout';
import AdminLayout from './layouts/AdminLayout';
import ProtectedRoute from './layouts/ProtectedRoute';
import { useI18n } from './contexts/I18nContext';

import HomePage from './pages/customer/HomePage';
import MenuPage from './pages/customer/MenuPage';
import MenuItemPage from './pages/customer/MenuItemPage';
import CartPage from './pages/customer/CartPage';
import CheckoutPage from './pages/customer/CheckoutPage';
import ReservePage from './pages/customer/ReservePage';
import TrackOrderPage from './pages/customer/TrackOrderPage';
import AccountPage from './pages/customer/AccountPage';
import ContactPage from './pages/customer/ContactPage';
import AuthPage from './pages/customer/AuthPage';
import NotFoundPage from './pages/NotFoundPage';

const DashboardPage = lazy(() => import('./pages/admin/DashboardPage'));
const OrdersPage = lazy(() => import('./pages/admin/OrdersPage'));
const ReservationsPage = lazy(() => import('./pages/admin/ReservationsPage'));
const TablesPage = lazy(() => import('./pages/admin/TablesPage'));
const MenuManagePage = lazy(() => import('./pages/admin/MenuManagePage'));
const WarehousePage = lazy(() => import('./pages/admin/WarehousePage'));
const RecipesPage = lazy(() => import('./pages/admin/RecipesPage'));
const PaymentsPage = lazy(() => import('./pages/admin/PaymentsPage'));
const ExpensesPage = lazy(() => import('./pages/admin/ExpensesPage'));
const StaffPage = lazy(() => import('./pages/admin/StaffPage'));
const ReviewsPage = lazy(() => import('./pages/admin/ReviewsPage'));
const NotificationsPage = lazy(() => import('./pages/admin/NotificationsPage'));
const ReportsPage = lazy(() => import('./pages/admin/ReportsPage'));
const SettingsPage = lazy(() => import('./pages/admin/SettingsPage'));
const AuditPage = lazy(() => import('./pages/admin/AuditPage'));

function PageFallback() {
  return (
    <div className="flex min-h-[40vh] items-center justify-center">
      <Spinner className="h-8 w-8 text-accent-700" />
    </div>
  );
}

function ForbiddenRedirect() {
  const { t } = useI18n();
  return (
    <div className="flex min-h-screen flex-col items-center justify-center px-4 text-center">
      <div className="mb-4 text-red-500" aria-hidden="true">
        <Icon name="ban" className="h-16 w-16" />
      </div>
      <h1 className="font-display text-3xl font-bold">{t('admin.noAccess')}</h1>
      <p className="mt-2 text-stone-500 dark:text-stone-400">{t('admin.forbiddenText')}</p>
      <Link to="/" className="btn-primary mt-6">{t('admin.goHome')}</Link>
    </div>
  );
}

export default function App() {
  return (
    <Suspense fallback={<PageFallback />}>
      <Routes>
        <Route element={<CustomerLayout />}>
          <Route path="/" element={<HomePage />} />
          <Route path="/menu" element={<MenuPage />} />
          <Route path="/menu/:id" element={<MenuItemPage />} />
          <Route path="/cart" element={<CartPage />} />
          <Route path="/reserve" element={<ProtectedRoute><ReservePage /></ProtectedRoute>} />
          <Route path="/checkout" element={<ProtectedRoute><CheckoutPage /></ProtectedRoute>} />
          <Route path="/track/:id" element={<ProtectedRoute><TrackOrderPage /></ProtectedRoute>} />
          <Route path="/account" element={<ProtectedRoute><AccountPage /></ProtectedRoute>} />
          <Route path="/contact" element={<ContactPage />} />
          <Route path="/login" element={<AuthPage mode="login" />} />
          <Route path="/register" element={<AuthPage mode="register" />} />
          <Route path="*" element={<NotFoundPage />} />
        </Route>

        <Route
          path="/admin"
          element={
            <ProtectedRoute staff>
              <AdminLayout />
            </ProtectedRoute>
          }
        >
          <Route index element={<ProtectedRoute staff><DashboardPage /></ProtectedRoute>} />
          <Route path="orders" element={<OrdersPage />} />
          <Route path="reservations" element={<ReservationsPage />} />
          <Route path="tables" element={<TablesPage />} />
          <Route path="menu" element={<ProtectedRoute staff roles={['SUPER_ADMIN', 'OWNER', 'MANAGER']}><MenuManagePage /></ProtectedRoute>} />
          <Route path="warehouse" element={<ProtectedRoute staff roles={['SUPER_ADMIN', 'OWNER', 'MANAGER', 'WAREHOUSE_MANAGER', 'COOK']}><WarehousePage /></ProtectedRoute>} />
          <Route path="recipes" element={<ProtectedRoute staff roles={['SUPER_ADMIN', 'OWNER', 'MANAGER', 'COOK']}><RecipesPage /></ProtectedRoute>} />
          <Route path="payments" element={<ProtectedRoute staff roles={['SUPER_ADMIN', 'OWNER', 'MANAGER', 'CASHIER']}><PaymentsPage /></ProtectedRoute>} />
          <Route path="expenses" element={<ProtectedRoute staff roles={['SUPER_ADMIN', 'OWNER', 'MANAGER']}><ExpensesPage /></ProtectedRoute>} />
          <Route path="staff" element={<ProtectedRoute staff roles={['SUPER_ADMIN', 'OWNER', 'MANAGER']}><StaffPage /></ProtectedRoute>} />
          <Route path="reviews" element={<ProtectedRoute staff roles={['SUPER_ADMIN', 'OWNER', 'MANAGER']}><ReviewsPage /></ProtectedRoute>} />
          <Route path="notifications" element={<NotificationsPage />} />
          <Route path="reports" element={<ProtectedRoute staff roles={['SUPER_ADMIN', 'OWNER', 'MANAGER', 'CASHIER']}><ReportsPage /></ProtectedRoute>} />
          <Route path="settings" element={<ProtectedRoute staff roles={['SUPER_ADMIN', 'OWNER', 'MANAGER']}><SettingsPage /></ProtectedRoute>} />
          <Route path="audit" element={<ProtectedRoute staff roles={['SUPER_ADMIN', 'OWNER']}><AuditPage /></ProtectedRoute>} />
        </Route>

        <Route path="/forbidden" element={<ForbiddenRedirect />} />
      </Routes>
    </Suspense>
  );
}
