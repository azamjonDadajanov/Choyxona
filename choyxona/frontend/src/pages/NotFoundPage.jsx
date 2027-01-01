import { Link } from 'react-router-dom';
import { useI18n } from '../contexts/I18nContext';

export default function NotFoundPage() {
  const { t } = useI18n();
  return (
    <div className="container-x flex min-h-[55vh] flex-col items-center justify-center py-16 text-center">
      <p className="font-display text-7xl font-extrabold text-accent-700 dark:text-accent-300">404</p>
      <h1 className="mt-4 font-display text-3xl font-extrabold">{t('admin.pageNotFound')}</h1>
      <p className="mt-2 text-stone-500 dark:text-stone-400">{t('admin.pageNotFoundText')}</p>
      <Link to="/" className="btn-primary mt-6">{t('admin.goHome')}</Link>
    </div>
  );
}
