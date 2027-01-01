import { describe, expect, it } from 'vitest';
import { act, render, screen } from '@testing-library/react';
import { I18nProvider, useI18n } from '../contexts/I18nContext';
import { translations, translate } from '../i18n/translations';

function Probe() {
  const { t, lang, toggleLang } = useI18n();
  return (
    <div>
      <span data-testid="lang">{lang}</span>
      <span data-testid="label">{t('nav.menu')}</span>
      <span data-testid="greeting">{t('customer.guests')}</span>
      <button type="button" onClick={toggleLang}>toggle</button>
    </div>
  );
}

describe('i18n', () => {
  it('returns Uzbek translations by default', () => {
    render(<I18nProvider><Probe /></I18nProvider>);
    expect(screen.getByTestId('lang').textContent).toBe('uz');
    expect(screen.getByTestId('label').textContent).toBe('Menyu');
  });

  it('toggles between Uzbek and Russian and persists the choice', () => {
    render(<I18nProvider><Probe /></I18nProvider>);
    act(() => screen.getByRole('button', { name: 'toggle' }).click());
    expect(screen.getByTestId('lang').textContent).toBe('ru');
    expect(screen.getByTestId('label').textContent).toBe('Меню');
    expect(localStorage.getItem('choyxona_lang')).toBe('ru');
  });

  it('has the same top-level sections in both languages', () => {
    expect(Object.keys(translations.uz).sort()).toEqual(Object.keys(translations.ru).sort());
    expect(Object.keys(translations.uz.status).sort()).toEqual(Object.keys(translations.ru.status).sort());
  });

  it('falls back to Uzbek and then the key when missing', () => {
    expect(translate('ru', 'nav.menu')).toBe('Меню');
    expect(translate('ru', 'missing.key')).toBe('missing.key');
    expect(translate('uz', 'customer.workingHours')).toBe('Ish vaqti');
  });
});
