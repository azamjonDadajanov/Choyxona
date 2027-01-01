import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';

const CartContext = createContext(null);
const STORAGE_KEY = 'choyxona_cart';

function loadCart() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    const parsed = raw ? JSON.parse(raw) : [];
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

function cartKey(item) {
  return `${item.menu_item}::${item.comment || ''}`;
}

export function CartProvider({ children }) {
  const [items, setItems] = useState(loadCart);

  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(items));
  }, [items]);

  const addItem = useCallback((menuItem, quantity = 1, comment = '') => {
    const qty = Math.max(1, Number(quantity) || 1);
    const entry = {
      menu_item: menuItem.id,
      name: menuItem.name,
      price: menuItem.price,
      image_src: menuItem.image_src || '',
      comment: (comment || '').trim(),
      quantity: qty,
    };
    setItems((current) => {
      const key = cartKey(entry);
      const existing = current.find((item) => cartKey(item) === key);
      if (existing) {
        return current.map((item) =>
          cartKey(item) === key ? { ...item, quantity: Math.min(50, item.quantity + qty) } : item,
        );
      }
      return [...current, entry];
    });
  }, []);

  const updateQuantity = useCallback((key, quantity) => {
    const qty = Number(quantity);
    setItems((current) =>
      current
        .map((item) => (cartKey(item) === key ? { ...item, quantity: Math.max(1, Math.min(50, qty || 1)) } : item)),
    );
  }, []);

  const removeItem = useCallback((key) => {
    setItems((current) => current.filter((item) => cartKey(item) !== key));
  }, []);

  const clearCart = useCallback(() => setItems([]), []);

  const subtotal = useMemo(
    () => items.reduce((sum, item) => sum + Number(item.price) * item.quantity, 0),
    [items],
  );
  const count = useMemo(() => items.reduce((sum, item) => sum + item.quantity, 0), [items]);

  const value = useMemo(
    () => ({ items, addItem, updateQuantity, removeItem, clearCart, subtotal, count, cartKey }),
    [items, addItem, updateQuantity, removeItem, clearCart, subtotal, count],
  );
  return <CartContext.Provider value={value}>{children}</CartContext.Provider>;
}

export function useCart() {
  const ctx = useContext(CartContext);
  if (!ctx) throw new Error('useCart must be used inside CartProvider');
  return ctx;
}
