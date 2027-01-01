import { describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen } from '@testing-library/react';
import { I18nProvider } from '../contexts/I18nContext';
import { ConfirmDialog, EmptyState, ErrorState, Field, Pagination, Rating, Skeleton, StatusBadge } from '../components/ui';

const wrap = (ui) => render(<I18nProvider>{ui}</I18nProvider>);

describe('shared UI components', () => {
  it('renders translated status badges', () => {
    wrap(<StatusBadge status="PREPARING" />);
    expect(screen.getByText('Tayyorlanmoqda')).toBeInTheDocument();
  });

  it('renders empty state with action', () => {
    wrap(<EmptyState title="Nothing here" text="Empty text" action={<button type="button">Go</button>} />);
    expect(screen.getByText('Nothing here')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Go' })).toBeInTheDocument();
  });

  it('renders error state and calls retry', () => {
    const onRetry = vi.fn();
    wrap(<ErrorState message="Network down" onRetry={onRetry} />);
    expect(screen.getByRole('alert')).toHaveTextContent('Network down');
    fireEvent.click(screen.getByRole('button', { name: 'Qayta urinish' }));
    expect(onRetry).toHaveBeenCalledTimes(1);
  });

  it('shows field label, hint and error', () => {
    wrap(<Field label="Email" htmlFor="email" error="Invalid email" required><input id="email" /></Field>);
    expect(screen.getByLabelText(/Email/)).toBeInTheDocument();
    expect(screen.getByText('Invalid email')).toBeInTheDocument();
  });

  it('renders rating stars and count', () => {
    wrap(<Rating value={4} count={3} />);
    expect(screen.getByText(/4\.0/)).toBeInTheDocument();
    expect(screen.getByText(/3/)).toBeInTheDocument();
  });

  it('paginates only when there is more than one page', () => {
    const onChange = vi.fn();
    const { rerender } = wrap(<Pagination page={1} pages={1} onChange={onChange} />);
    expect(screen.queryByRole('button')).toBeNull();
    rerender(
      <I18nProvider>
        <Pagination page={1} pages={3} onChange={onChange} />
      </I18nProvider>,
    );
    fireEvent.click(screen.getByRole('button', { name: /Keyingi/ }));
    expect(onChange).toHaveBeenCalledWith(2);
  });

  it('renders confirmation dialog and handles actions', () => {
    const onConfirm = vi.fn();
    const onCancel = vi.fn();
    wrap(<ConfirmDialog open title="Delete?" message="Sure?" onConfirm={onConfirm} onCancel={onCancel} />);
    expect(screen.getByText('Sure?')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Tasdiqlash' }));
    expect(onConfirm).toHaveBeenCalled();
    fireEvent.click(screen.getByRole('button', { name: 'Bekor qilish' }));
    expect(onCancel).toHaveBeenCalled();
  });

  it('renders a skeleton placeholder', () => {
    const { container } = wrap(<Skeleton className="h-8 w-20" />);
    expect(container.querySelector('.skeleton')).toBeTruthy();
  });
});
