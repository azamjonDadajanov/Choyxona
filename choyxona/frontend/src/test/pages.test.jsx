import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import api, { getErrorMessage } from '../api/client';
import { AuthProvider } from '../contexts/AuthContext';
import { CartProvider } from '../contexts/CartContext';
import { I18nProvider } from '../contexts/I18nContext';
import { ThemeProvider } from '../contexts/ThemeContext';
import { Toaster } from 'react-hot-toast';
import HomePage, { MenuItemCard } from '../pages/customer/HomePage';
import CartPage from '../pages/customer/CartPage';
import AuthPage from '../pages/customer/AuthPage';
import MenuItemPage from '../pages/customer/MenuItemPage';
import ReservePage from '../pages/customer/ReservePage';

vi.mock('../api/client', () => {
  const api = {
    get: vi.fn(),
    post: vi.fn(),
    patch: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
    interceptors: { request: { use: vi.fn() }, response: { use: vi.fn() } },
  };
  return {
    default: api,
    getErrorMessage: (error) => error?.response?.data?.detail || error?.message || 'Something went wrong. Please try again.',
    tokenStore: { access: null, refresh: null, set: vi.fn(), clear: vi.fn() },
  };
});

const restaurant = {
  id: 1,
  name: 'Choyxona Navoi',
  description: 'Best teahouse',
  address: 'Navoi 12',
  phone: '+998 71 200 12 12',
  currency: 'UZS',
  is_open_now: true,
  working_hours: { open: '09:00', close: '23:00', days: [0, 1, 2, 3, 4, 5, 6] },
  service_fee_percent: '0',
};

const plov = {
  id: 10,
  name: 'Osh (Plov)',
  name_ru: 'Плов',
  description: 'Traditional plov',
  price: '32000',
  prep_time_minutes: 25,
  rating_avg: '4.80',
  rating_count: 5,
  is_featured: true,
  is_available: true,
  image_src: '',
};

function Providers({ children, initialEntries = ['/'] }) {
  return (
    <MemoryRouter initialEntries={initialEntries}>
      <ThemeProvider>
        <I18nProvider>
          <AuthProvider>
            <CartProvider>
              {children}
              <Toaster />
            </CartProvider>
          </AuthProvider>
        </I18nProvider>
      </ThemeProvider>
    </MemoryRouter>
  );
}

beforeEach(() => {
  vi.clearAllMocks();
  localStorage.clear();
});

describe('customer pages', () => {
  it('renders the home page hero and featured items from the API', async () => {
    api.get.mockImplementation((url) => {
      if (url.startsWith('/restaurants/current/')) return Promise.resolve({ data: restaurant });
      if (url.startsWith('/menu/items/')) return Promise.resolve({ data: { count: 1, results: [plov] } });
      return Promise.resolve({ data: {} });
    });
    render(<Providers><HomePage /></Providers>);
    expect(await screen.findByText(/Choyxona Navoi/)).toBeInTheDocument();
    expect((await screen.findAllByText('Osh (Plov)')).length).toBeGreaterThan(0);
    expect(screen.getByText(/32 000 UZS/)).toBeInTheDocument();
  });

  it('shows an error state with retry when the API fails', async () => {
    api.get.mockRejectedValue({ response: { data: { detail: 'Server is down' } } });
    render(<Providers><HomePage /></Providers>);
    expect(await screen.findByText('Server is down')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Qayta urinish' })).toBeInTheDocument();
  });

  it('adds a menu item to the cart and updates the cart page', async () => {
    api.get.mockImplementation((url) => {
      if (url.startsWith('/restaurants/current/')) return Promise.resolve({ data: restaurant });
      return Promise.resolve({ data: { count: 0, results: [] } });
    });
    render(
      <Providers initialEntries={['/']}>
        <MenuItemCard item={plov} currency="UZS" />
        <CartPage />
      </Providers>,
    );
    const addButtons = screen.getAllByRole('button', { name: /Savatga/ });
    fireEvent.click(addButtons[0]);
    expect(screen.getAllByText('Osh (Plov)').length).toBeGreaterThan(1);
    expect(screen.getAllByText(/32 000 UZS/).length).toBeGreaterThan(0);
    expect(localStorage.getItem('choyxona_cart')).toContain('Osh (Plov)');
    fireEvent.click(screen.getByRole('button', { name: 'Increase' }));
    expect(JSON.parse(localStorage.getItem('choyxona_cart'))[0].quantity).toBe(2);
    fireEvent.click(screen.getByRole('button', { name: 'Decrease' }));
    fireEvent.click(screen.getByLabelText("O'chirish"));
    expect(await screen.findByText('Savatingiz bo‘sh')).toBeInTheDocument();
  });

  it('shows the empty cart state', () => {
    api.get.mockResolvedValue({ data: restaurant });
    render(<Providers initialEntries={['/cart']}><CartPage /></Providers>);
    expect(screen.getByText('Savatingiz bo‘sh')).toBeInTheDocument();
  });

  it('validates the login form before calling the API', async () => {
    api.get.mockResolvedValue({ data: restaurant });
    render(
      <Providers initialEntries={['/login']}>
        <Routes><Route path="/login" element={<AuthPage mode="login" />} /></Routes>
      </Providers>,
    );
    fireEvent.change(screen.getByLabelText(/Email/), { target: { value: 'bad-email' } });
    fireEvent.change(screen.getByLabelText(/Parol/), { target: { value: 'short' } });
    fireEvent.click(screen.getByRole('button', { name: 'Kirish' }));
    expect(await screen.findByText('Enter a valid email.')).toBeInTheDocument();
    expect(screen.getByText('Password must be at least 8 characters.')).toBeInTheDocument();
    expect(api.post).not.toHaveBeenCalled();
  });

  it('shows a server error toast on failed login', async () => {
    api.get.mockResolvedValue({ data: restaurant });
    api.post.mockRejectedValue({ response: { data: { detail: 'Invalid email or password.' } } });
    render(
      <Providers initialEntries={['/login']}>
        <Routes><Route path="/login" element={<AuthPage mode="login" />} /></Routes>
      </Providers>,
    );
    fireEvent.change(screen.getByLabelText(/Email/), { target: { value: 'user@test.uz' } });
    fireEvent.change(screen.getByLabelText(/Parol/), { target: { value: 'StrongPass123!' } });
    fireEvent.click(screen.getByRole('button', { name: 'Kirish' }));
    expect(await screen.findByText('Invalid email or password.')).toBeInTheDocument();
  });

  it('renders a menu item page with reviews and adds to cart', async () => {
    api.get.mockImplementation((url) => {
      if (url.startsWith('/menu/items/10/')) return Promise.resolve({ data: plov });
      if (url.startsWith('/reviews/')) {
        return Promise.resolve({
          data: { count: 1, results: [{ id: 1, user_name: 'Nodira', rating: 5, comment: 'Great!', created_at: '2026-01-01T10:00:00Z', admin_reply: 'Thanks!' }] },
        });
      }
      if (url.startsWith('/restaurants/current/')) return Promise.resolve({ data: restaurant });
      return Promise.resolve({ data: {} });
    });
    render(
      <Providers initialEntries={['/menu/10']}>
        <Routes><Route path="/menu/:id" element={<MenuItemPage />} /></Routes>
      </Providers>,
    );
    expect(await screen.findByRole('heading', { name: 'Osh (Plov)' })).toBeInTheDocument();
    expect(await screen.findByText('Great!')).toBeInTheDocument();
    expect(screen.getByText('Thanks!')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /Savatga/ }));
    await waitFor(() => expect(JSON.parse(localStorage.getItem('choyxona_cart'))).toHaveLength(1));
  });

  it('validates and submits a table reservation flow', async () => {
    const future = new Date(Date.now() + 86400000).toISOString().slice(0, 10);
    api.get.mockImplementation((url) => {
      if (url.startsWith('/restaurants/current/')) return Promise.resolve({ data: restaurant });
      if (url.startsWith('/tables/available/')) {
        return Promise.resolve({ data: [{ id: 3, number: '5', capacity: 6, table_type: 'VIP', description: 'VIP hall' }] });
      }
      return Promise.resolve({ data: {} });
    });
    api.post.mockResolvedValue({
      data: { id: 1, status: 'PENDING', date: future, start_time: '18:00', end_time: '20:00', table_number: '5', guests: 2 },
    });
    render(
      <Providers initialEntries={['/reserve']}>
        <Routes><Route path="/reserve" element={<ReservePage />} /></Routes>
      </Providers>,
    );
    fireEvent.change(screen.getByLabelText(/Ismingiz/), { target: { value: 'Nodira' } });
    fireEvent.change(screen.getByLabelText(/Telefon/), { target: { value: '+998901112233' } });
    const tableButton = await screen.findByRole('button', { name: /№5/ });
    fireEvent.click(tableButton);
    fireEvent.click(screen.getByRole('button', { name: 'Band qilish' }));
    await waitFor(() =>
      expect(api.post).toHaveBeenCalledWith(
        '/reservations/',
        expect.objectContaining({ table: 3, guests: 2, customer_name: 'Nodira', start_time: '18:00', end_time: '20:00' }),
      ),
    );
    expect((await screen.findAllByText('Rezervatsiya so‘rovi yuborildi')).length).toBeGreaterThan(0);
  });

  it('shows the reservation error when the slot is taken', async () => {
    api.get.mockImplementation((url) => {
      if (url.startsWith('/restaurants/current/')) return Promise.resolve({ data: restaurant });
      if (url.startsWith('/tables/available/')) {
        return Promise.resolve({ data: [{ id: 3, number: '5', capacity: 6, table_type: 'VIP' }] });
      }
      return Promise.resolve({ data: {} });
    });
    api.post.mockRejectedValue({ response: { data: { detail: 'This table is already reserved for the selected time.' } } });
    render(
      <Providers initialEntries={['/reserve']}>
        <Routes><Route path="/reserve" element={<ReservePage />} /></Routes>
      </Providers>,
    );
    fireEvent.change(screen.getByLabelText(/Ismingiz/), { target: { value: 'Nodira' } });
    fireEvent.change(screen.getByLabelText(/Telefon/), { target: { value: '+998901112233' } });
    fireEvent.click(await screen.findByRole('button', { name: /№5/ }));
    fireEvent.click(screen.getByRole('button', { name: 'Band qilish' }));
    expect(await screen.findByText('This table is already reserved for the selected time.')).toBeInTheDocument();
  });
});
