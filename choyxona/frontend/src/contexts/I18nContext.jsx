import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { translate } from '../i18n/translations';

const I18nContext = createContext(null);

export function I18nProvider({ children }) {
  const [lang, setLang] = useState(() => localStorage.getItem('choyxona_lang') || 'uz');

  useEffect(() => {
    localStorage.setItem('choyxona_lang', lang);
    document.documentElement.lang = lang;
  }, [lang]);

  const t = useCallback((key, vars) => translate(lang, key, vars), [lang]);
  const toggleLang = useCallback(() => setLang((current) => (current === 'uz' ? 'ru' : 'uz')), []);
  const value = useMemo(() => ({ lang, setLang, toggleLang, t }), [lang, t, toggleLang]);
  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export function useI18n() {
  const ctx = useContext(I18nContext);
  if (!ctx) throw new Error('useI18n must be used inside I18nProvider');
  return ctx;
}
