import { describe, expect, it } from 'vitest';
import { formatDate, formatMoney, formatNumber, formatTime, initials, localized, todayISO, uuid } from '../lib/format';

describe('format helpers', () => {
  it('formats money with currency', () => {
    expect(formatMoney(32000, 'UZS')).toBe('32\u00a0000 UZS');
    expect(formatMoney('1500.5', 'UZS')).toContain('1\u00a0501');
    expect(formatMoney(null, 'UZS')).toBe('0 UZS');
    expect(formatMoney('abc', 'UZS')).toBe('0 UZS');
  });

  it('formats numbers', () => {
    expect(formatNumber(1234.5678, 2)).toBe('1\u00a0234,57');
    expect(formatNumber(undefined)).toBe('0');
  });

  it('formats dates and times safely', () => {
    expect(formatDate(null)).toBe('—');
    expect(formatDate('not-a-date')).toBe('—');
    expect(formatDate('2026-05-15T10:30:00Z')).toMatch(/2026/);
    expect(formatTime('10:30:00')).toBe('10:30');
  });

  it('localizes menu item names to Russian when available', () => {
    const item = { name: 'Osh', name_ru: 'Плов' };
    expect(localized(item, 'name', 'uz')).toBe('Osh');
    expect(localized(item, 'name', 'ru')).toBe('Плов');
    expect(localized({ name: 'Tea' }, 'name', 'ru')).toBe('Tea');
  });

  it('returns short initials', () => {
    expect(initials('Aziz Karimov')).toBe('AK');
    expect(initials('Dilnoza')).toBe('D');
    expect(initials('')).toBe('');
  });

  it('creates unique ids', () => {
    expect(uuid()).not.toBe(uuid());
  });

  it('returns ISO dates', () => {
    expect(todayISO()).toMatch(/^\d{4}-\d{2}-\d{2}$/);
    expect(todayISO(1) > todayISO(0)).toBe(true);
  });
});
