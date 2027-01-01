import { Link, Navigate, useLocation } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { useI18n } from '../contexts/I18nContext';
import { Spinner } from '../components/ui';
import Icon from '../components/Icon';

export function Forbidden() {
  const { t } = useI18n();
  return (
    <div className="flex min-h-[50vh] flex-col items-center justify-center px-4 text-center">
      <div className="mb-4 text-red-500" aria-hidden="true">
        <Icon name="ban" className="h-16 w-16" />
      </div>
      <h1 className="font-display text-3xl font-bold">{t('admin.noAccess')}</h1>
      <p className="mt-2 text-stone-500 dark:text-stone-400">{t('admin.forbiddenText')}</p>
      <Link to="/" className="btn-primary mt-6">{t('admin.goHome')}</Link>
    </div>
  );
}

export default function ProtectedRoute({ children, staff = false, roles = null }) {
  const { user, loading, isStaff } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="flex min-h-[60vh] items-center justify-center">
        <Spinner className="h-8 w-8 text-accent-700" />
      </div>
    );
  }
  if (!user) {
    return <Navigate to="/login" replace state={{ from: location.pathname + location.search }} />;
  }
  if (staff && !isStaff) return <Forbidden />;
  if (roles && !(user.is_superuser || roles.includes(user.role))) return <Forbidden />;
  return children;
}
