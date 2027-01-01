import { describe, expect, it } from 'vitest';
import { act, renderHook } from '@testing-library/react';
import { CartProvider, useCart } from '../contexts/CartContext';

const wrapper = ({ children }) => <CartProvider>{children}</CartProvider>;
const item = { id: 1, name: 'Osh (Plov)', price: '32000', image_src: '' };
const tea = { id: 2, name: 'Green Tea', price: '6000', image_src: '' };

describe('CartContext', () => {
  it('adds items and aggregates duplicates with the same comment', () => {
    const { result } = renderHook(() => useCart(), { wrapper });
    act(() => result.current.addItem(item, 1));
    act(() => result.current.addItem(item, 2));
    expect(result.current.items).toHaveLength(1);
    expect(result.current.items[0].quantity).toBe(3);
    expect(result.current.count).toBe(3);
    expect(result.current.subtotal).toBe(96000);
  });

  it('keeps separate lines when comments differ', () => {
    const { result } = renderHook(() => useCart(), { wrapper });
    act(() => result.current.addItem(item, 1, ''));
    act(() => result.current.addItem(item, 1, 'No onions'));
    expect(result.current.items).toHaveLength(2);
  });

  it('updates quantities with clamping and removes items', () => {
    const key = `${item.id}::`;
    const { result } = renderHook(() => useCart(), { wrapper });
    act(() => result.current.addItem(item, 1));
    act(() => result.current.updateQuantity(key, 5));
    expect(result.current.items[0].quantity).toBe(5);
    act(() => result.current.updateQuantity(key, 100));
    expect(result.current.items[0].quantity).toBe(50);
    act(() => result.current.updateQuantity(key, 0));
    expect(result.current.items[0].quantity).toBe(1);
    act(() => result.current.removeItem(key));
    expect(result.current.items).toHaveLength(0);
    expect(result.current.subtotal).toBe(0);
  });

  it('calculates subtotal across items, clears, and persists to localStorage', () => {
    const { result } = renderHook(() => useCart(), { wrapper });
    act(() => result.current.addItem(item, 2));
    act(() => result.current.addItem(tea, 3));
    expect(result.current.subtotal).toBe(82000);
    expect(JSON.parse(localStorage.getItem('choyxona_cart'))).toHaveLength(2);
    act(() => result.current.clearCart());
    expect(result.current.items).toHaveLength(0);
    expect(JSON.parse(localStorage.getItem('choyxona_cart'))).toHaveLength(0);
  });

  it('loads an existing cart from localStorage', () => {
    localStorage.setItem(
      'choyxona_cart',
      JSON.stringify([{ menu_item: 1, name: 'Osh', price: 30000, quantity: 2, comment: '' }]),
    );
    const { result } = renderHook(() => useCart(), { wrapper });
    expect(result.current.count).toBe(2);
    expect(result.current.subtotal).toBe(60000);
  });
});
