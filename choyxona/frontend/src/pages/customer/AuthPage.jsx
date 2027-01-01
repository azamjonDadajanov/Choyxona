import { useState } from 'react';
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom';
import toast from 'react-hot-toast';
import { getErrorMessage } from '../../api/client';
import { useAuth } from '../../contexts/AuthContext';
import { useI18n } from '../../contexts/I18nContext';
import { Field, Spinner } from '../../components/ui';
import Icon from '../../components/Icon';

export default function AuthPage({ mode }) {
  const isLogin = mode === 'login';
  const { t } = useI18n();
  const { login, register, user, isStaff } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [form, setForm] = useState({
    email: '',
    password: '',
    password_confirm: '',
    first_name: '',
    last_name: '',
    phone: '',
  });
  const [errors, setErrors] = useState({});
  const [submitting, setSubmitting] = useState(false);

  const target = location.state?.from || (isStaff ? '/admin' : '/');

  if (user && !submitting) {
    return <Navigate to={isStaff ? (location.state?.from || '/admin') : '/'} replace />;
  }

  const update = (field) => (event) => setForm((prev) => ({ ...prev, [field]: event.target.value }));

  const validate = () => {
    const next = {};
    if (!form.email.trim() || !/^\S+@\S+\.\S+$/.test(form.email)) next.email = 'Enter a valid email.';
    if (!form.password || form.password.length < 8) next.password = 'Password must be at least 8 characters.';
    if (!isLogin) {
      if (form.password !== form.password_confirm) next.password_confirm = 'Passwords do not match.';
      if (form.phone && form.phone.replace(/\D/g, '').length < 7) next.phone = 'Enter a valid phone number.';
    }
    setErrors(next);
    return Object.keys(next).length === 0;
  };

  const onSubmit = async (event) => {
    event.preventDefault();
    if (!validate()) return;
    setSubmitting(true);
    try {
      if (isLogin) {
        const logged = await login(form.email.trim(), form.password);
        toast.success(t('customer.loginTitle'));
        const staff = logged.is_superuser || ['SUPER_ADMIN', 'OWNER', 'MANAGER', 'WAITER', 'COOK', 'CASHIER', 'WAREHOUSE_MANAGER'].includes(logged.role);
        navigate(location.state?.from || (staff ? '/admin' : '/'), { replace: true });
      } else {
        const created = await register({
          email: form.email.trim(),
          password: form.password,
          password_confirm: form.password_confirm,
          first_name: form.first_name.trim(),
          last_name: form.last_name.trim(),
          phone: form.phone.trim(),
        });
        toast.success(t('customer.registerTitle'));
        navigate(created.role === 'CUSTOMER' ? '/' : '/admin', { replace: true });
      }
    } catch (error) {
      const data = error?.response?.data;
      if (data?.errors && typeof data.errors === 'object') {
        const fieldErrors = {};
        Object.entries(data.errors).forEach(([key, value]) => {
          fieldErrors[key] = Array.isArray(value) ? String(value[0]) : String(value);
        });
        setErrors(fieldErrors);
      }
      toast.error(getErrorMessage(error));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="container-x flex justify-center py-12 sm:py-16">
      <div className="w-full max-w-md">
        <div className="card p-7 sm:p-8">
          <div className="mb-6 text-center">
            <span className="mx-auto mb-3 flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br from-accent-600 to-accent-800 text-white">
              <Icon name="coffee" className="h-7 w-7" />
            </span>
            <h1 className="font-display text-3xl font-extrabold">{isLogin ? t('customer.loginTitle') : t('customer.registerTitle')}</h1>
            <p className="mt-1 text-sm text-stone-500 dark:text-stone-400">{isLogin ? t('customer.loginSubtitle') : t('customer.registerSubtitle')}</p>
          </div>
          <form onSubmit={onSubmit} className="space-y-4" noValidate>
            {!isLogin && (
              <div className="grid grid-cols-2 gap-3">
                <Field label={t('customer.firstName')} htmlFor="first_name">
                  <input id="first_name" className="input" value={form.first_name} onChange={update('first_name')} autoComplete="given-name" />
                </Field>
                <Field label={t('customer.lastName')} htmlFor="last_name">
                  <input id="last_name" className="input" value={form.last_name} onChange={update('last_name')} autoComplete="family-name" />
                </Field>
              </div>
            )}
            <Field label={t('common.email')} htmlFor="email" required error={errors.email}>
              <input id="email" type="email" className="input" value={form.email} onChange={update('email')} autoComplete="email" required aria-invalid={Boolean(errors.email)} />
            </Field>
            {!isLogin && (
              <Field label={t('common.phone')} htmlFor="phone" error={errors.phone}>
                <input id="phone" type="tel" className="input" value={form.phone} onChange={update('phone')} placeholder="+998 90 123 45 67" autoComplete="tel" />
              </Field>
            )}
            <Field label={t('customer.password')} htmlFor="password" required error={errors.password}>
              <input id="password" type="password" className="input" value={form.password} onChange={update('password')} autoComplete={isLogin ? 'current-password' : 'new-password'} required aria-invalid={Boolean(errors.password)} />
            </Field>
            {!isLogin && (
              <Field label={t('customer.confirmPassword')} htmlFor="password_confirm" required error={errors.password_confirm}>
                <input id="password_confirm" type="password" className="input" value={form.password_confirm} onChange={update('password_confirm')} autoComplete="new-password" required aria-invalid={Boolean(errors.password_confirm)} />
              </Field>
            )}
            <button type="submit" className="btn-primary w-full py-3" disabled={submitting}>
              {submitting && <Spinner className="h-4 w-4" />}
              {isLogin ? t('nav.login') : t('nav.register')}
            </button>
          </form>
          <p className="mt-6 text-center text-sm text-stone-500 dark:text-stone-400">
            {isLogin ? t('customer.noAccount') : t('customer.haveAccount')}{' '}
            <Link to={isLogin ? '/register' : '/login'} className="font-semibold text-accent-700 hover:underline dark:text-accent-300">
              {isLogin ? t('nav.register') : t('nav.login')}
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
