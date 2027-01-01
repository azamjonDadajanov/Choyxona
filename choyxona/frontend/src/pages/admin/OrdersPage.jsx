import { useMemo, useState } from 'react';
import toast from 'react-hot-toast';
import api, { getErrorMessage } from '../../api/client';
import { useAuth } from '../../contexts/AuthContext';
import { useI18n } from '../../contexts/I18nContext';
import useApi from '../../hooks/useApi';
import { ConfirmDialog, EmptyState, ErrorState, Field, Modal, Pagination, Skeleton, Spinner, StatusBadge, TableSkeleton } from '../../components/ui';
import Select from '../../components/Select';
import Icon from '../../components/Icon';
import { formatDate, formatMoney, formatTime, localDateTimeInput } from '../../lib/format';

const STATUS_TABS = ['', 'NEW', 'ACCEPTED', 'PREPARING', 'READY', 'SERVED', 'COMPLETED', 'CANCELLED'];
const ACTION_LABELS = {
  accept: 'admin.accept', reject: 'admin.reject', prepare: 'admin.prepare', ready: 'admin.ready',
  serve: 'admin.serve', complete: 'admin.complete', cancel: 'admin.cancel',
};
const ACTION_STYLES = {
  accept: 'btn-primary', reject: 'btn-outline text-red-600 dark:text-red-400', prepare: 'btn-accent',
  ready: 'btn-primary', serve: 'btn-primary', complete: 'btn-primary', cancel: 'btn-outline text-red-600 dark:text-red-400',
};

function printReceipt(receipt) {
  const win = window.open('', '_blank', 'width=420,height=700');
  if (!win) return;
  const rows = receipt.items
    .map((item) => `<tr><td>${item.quantity}× ${item.name}</td><td style="text-align:right">${Number(item.line_total).toLocaleString('ru-RU')}</td></tr>`)
    .join('');
  win.document.write(`<!doctype html><html><head><title>Receipt #${receipt.order.id}</title>
    <style>body{font-family:monospace;width:300px;margin:0 auto;padding:16px;color:#000} h2,h3{text-align:center;margin:4px 0}
    table{width:100%;border-collapse:collapse;font-size:12px} td{padding:3px 0} .line{border-top:1px dashed #000;margin:8px 0}
    .row{display:flex;justify-content:space-between;font-size:12px;padding:2px 0} .big{font-weight:bold;font-size:14px} small{display:block;text-align:center}</style></head>
    <body><h2>${receipt.restaurant.name}</h2><small>${receipt.restaurant.address || ''}</small><small>${receipt.restaurant.phone || ''}</small>
    <div class="line"></div>
    <div class="row"><span>Order #${receipt.order.id}</span><span>${receipt.order.order_type_display}</span></div>
    <div class="row"><span>${new Date(receipt.order.created_at).toLocaleString()}</span><span>${receipt.order.table ? 'Table ' + receipt.order.table : ''}</span></div>
    <div class="line"></div><table>${rows}</table><div class="line"></div>
    <div class="row"><span>Subtotal</span><span>${Number(receipt.subtotal).toLocaleString('ru-RU')}</span></div>
    ${Number(receipt.service_fee) ? `<div class="row"><span>Service fee</span><span>${Number(receipt.service_fee).toLocaleString('ru-RU')}</span></div>` : ''}
    <div class="row big"><span>TOTAL</span><span>${Number(receipt.total_amount).toLocaleString('ru-RU')} ${receipt.restaurant.currency}</span></div>
    <div class="row"><span>Paid</span><span>${Number(receipt.paid_amount).toLocaleString('ru-RU')}</span></div>
    <div class="row"><span>Remaining</span><span>${Number(receipt.remaining_amount).toLocaleString('ru-RU')}</span></div>
    <div class="line"></div>
    ${receipt.payments.map((p) => `<div class="row"><span>${p.method_display}</span><span>${Number(p.amount).toLocaleString('ru-RU')}</span></div>`).join('')}
    ${receipt.refunds.map((r) => `<div class="row"><span>Refund: ${r.reason}</span><span>-${Number(r.amount).toLocaleString('ru-RU')}</span></div>`).join('')}
    <div class="line"></div><small>Thank you for visiting!</small>
    <script>window.onload=function(){window.print();}</script></body></html>`);
  win.document.close();
}

function NewOrderModal({ open, onClose, onCreated }) {
  const { t } = useI18n();
  const { data: menuData } = useApi('/menu/items/?page_size=100&is_available=true&ordering=name', [], { skip: !open });
  const { data: tablesData } = useApi('/tables/?is_active=true&page_size=100', [], { skip: !open });
  const [form, setForm] = useState({
    order_type: 'DINE_IN', table: '', scheduled_at: localDateTimeInput(2), customer_name: '', customer_phone: '', comment: '',
  });
  const [lines, setLines] = useState([]);
  const [picker, setPicker] = useState({ menu_item: '', quantity: 1, comment: '' });
  const [busy, setBusy] = useState(false);
  const menuItems = menuData?.results || [];
  const tables = (tablesData?.results || []).filter((table) => ['FREE', 'RESERVED'].includes(table.status));

  const addLine = () => {
    if (!picker.menu_item) return;
    const item = menuItems.find((entry) => String(entry.id) === String(picker.menu_item));
    if (!item) return;
    setLines((current) => [
      ...current,
      { menu_item: item.id, name: item.name, price: item.price, quantity: Math.max(1, Number(picker.quantity) || 1), comment: picker.comment },
    ]);
    setPicker({ menu_item: '', quantity: 1, comment: '' });
  };

  const submit = async () => {
    if (lines.length === 0) {
      toast.error(t('admin.noItems'));
      return;
    }
    if (form.order_type === 'DINE_IN' && !form.table) {
      toast.error(t('customer.selectTable'));
      return;
    }
    setBusy(true);
    try {
      const payload = {
        order_type: form.order_type,
        items: lines.map(({ menu_item, quantity, comment }) => ({ menu_item, quantity, comment })),
        customer_name: form.customer_name,
        customer_phone: form.customer_phone,
        comment: form.comment,
      };
      if (form.order_type === 'DINE_IN') payload.table = Number(form.table);
      if (form.order_type === 'PREORDER') payload.scheduled_at = new Date(form.scheduled_at).toISOString();
      const res = await api.post('/orders/', payload);
      toast.success(`${t('customer.orderSuccess')} #${res.data.id}`);
      setLines([]);
      setForm({ order_type: 'DINE_IN', table: '', scheduled_at: localDateTimeInput(2), customer_name: '', customer_phone: '', comment: '' });
      onCreated(res.data);
      onClose();
    } catch (error) {
      toast.error(getErrorMessage(error));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={t('admin.newOrder')}
      size="lg"
      footer={
        <>
          <button type="button" className="btn-outline" onClick={onClose}>{t('common.cancel')}</button>
          <button type="button" className="btn-primary" onClick={submit} disabled={busy}>
            {busy && <Spinner className="h-4 w-4" />}
            {t('common.create')}
          </button>
        </>
      }
    >
      <div className="grid gap-4 sm:grid-cols-2">
        <Field label={t('customer.orderType')} htmlFor="new-order-type">
          <Select id="new-order-type" className="input" value={form.order_type} onChange={(e) => setForm((p) => ({ ...p, order_type: e.target.value }))}>
            <option value="DINE_IN">{t('customer.dineIn')}</option>
            <option value="TAKEAWAY">{t('customer.takeaway')}</option>
            <option value="PREORDER">{t('customer.preorder')}</option>
          </Select>
        </Field>
        {form.order_type === 'DINE_IN' && (
          <Field label={t('customer.selectTable')} htmlFor="new-order-table">
            <Select id="new-order-table" className="input" value={form.table} onChange={(e) => setForm((p) => ({ ...p, table: e.target.value }))}>
              <option value="">—</option>
              {tables.map((table) => <option key={table.id} value={table.id}>№{table.number} ({table.capacity})</option>)}
            </Select>
          </Field>
        )}
        {form.order_type === 'PREORDER' && (
          <Field label={t('customer.preorderTime')} htmlFor="new-order-time">
            <input id="new-order-time" type="datetime-local" className="input" value={form.scheduled_at} min={localDateTimeInput(0)} onChange={(e) => setForm((p) => ({ ...p, scheduled_at: e.target.value }))} />
          </Field>
        )}
        <Field label={t('customer.contactName')} htmlFor="new-order-name">
          <input id="new-order-name" className="input" value={form.customer_name} onChange={(e) => setForm((p) => ({ ...p, customer_name: e.target.value }))} />
        </Field>
        <Field label={t('common.phone')} htmlFor="new-order-phone">
          <input id="new-order-phone" className="input" value={form.customer_phone} onChange={(e) => setForm((p) => ({ ...p, customer_phone: e.target.value }))} />
        </Field>
      </div>

      <div className="mt-5 rounded-2xl border border-stone-200 p-4 dark:border-white/10">
        <p className="label">{t('admin.addItem')}</p>
        <div className="grid gap-3 sm:grid-cols-[1fr_90px_auto]">
          <Select className="input" value={picker.menu_item} onChange={(e) => setPicker((p) => ({ ...p, menu_item: e.target.value }))} aria-label={t('admin.selectItem')}>
            <option value="">{t('admin.selectItem')}</option>
            {menuItems.map((item) => <option key={item.id} value={item.id}>{item.name} — {Number(item.price).toLocaleString('ru-RU')}</option>)}
          </Select>
          <input type="number" min="1" max="50" className="input" value={picker.quantity} onChange={(e) => setPicker((p) => ({ ...p, quantity: e.target.value }))} aria-label={t('common.quantity')} />
          <button type="button" className="btn-outline" onClick={addLine}>+ {t('common.add')}</button>
        </div>
        <input className="input mt-2" placeholder={`${t('common.comment')} (${t('common.optional')})`} value={picker.comment} onChange={(e) => setPicker((p) => ({ ...p, comment: e.target.value }))} maxLength={255} />
        <ul className="mt-3 space-y-2">
          {lines.map((line, index) => (
            <li key={index} className="flex items-center justify-between gap-3 rounded-xl bg-stone-50 px-3 py-2 text-sm dark:bg-white/5">
              <span>{line.quantity}× {line.name} <span className="text-stone-500">— {formatMoney(Number(line.price) * line.quantity, 'UZS')}</span>{line.comment && <em className="block text-xs text-stone-500">“{line.comment}”</em>}</span>
              <button type="button" className="text-red-500 hover:text-red-700" onClick={() => setLines((current) => current.filter((_, i) => i !== index))} aria-label={t('common.delete')}><Icon name="x" className="h-4 w-4" /></button>
            </li>
          ))}
          {lines.length === 0 && <li className="text-sm text-stone-500 dark:text-stone-400">{t('admin.noItems')}</li>}
        </ul>
        {lines.length > 0 && (
          <p className="mt-3 text-right font-display text-lg font-bold">
            {t('common.total')}: {formatMoney(lines.reduce((sum, line) => sum + Number(line.price) * line.quantity, 0), 'UZS')}
          </p>
        )}
      </div>
      <div className="mt-4">
        <Field label={t('customer.orderNotes')} htmlFor="new-order-comment">
          <input id="new-order-comment" className="input" value={form.comment} onChange={(e) => setForm((p) => ({ ...p, comment: e.target.value }))} maxLength={500} />
        </Field>
      </div>
    </Modal>
  );
}

function OrderDetailModal({ orderId, onClose, onChanged }) {
  const { t } = useI18n();
  const { user } = useAuth();
  const { data: order, loading, error, reload } = useApi(orderId ? `/orders/${orderId}/` : '', [orderId], { skip: !orderId });
  const { data: menuData } = useApi('/menu/items/?page_size=100&is_available=true', [], { skip: !orderId });
  const [busy, setBusy] = useState('');
  const [reasonAction, setReasonAction] = useState(null);
  const [reason, setReason] = useState('');
  const [pay, setPay] = useState({ amount: '', method: 'CASH', note: '' });
  const [editing, setEditing] = useState(false);
  const [editLines, setEditLines] = useState([]);
  const [newLine, setNewLine] = useState({ menu_item: '', quantity: 1, comment: '' });
  const canPay = ['SUPER_ADMIN', 'OWNER', 'MANAGER', 'CASHIER'].includes(user?.role) || user?.is_superuser;
  const menuItems = (menuData?.results || []).filter((item) => item.is_available);

  const refreshAll = () => {
    reload(true);
    onChanged?.();
  };

  const runAction = async (action, actionReason = '') => {
    setBusy(action);
    try {
      await api.post(`/orders/${order.id}/transition/`, { action, reason: actionReason });
      toast.success(t('common.saved'));
      setReasonAction(null);
      setReason('');
      refreshAll();
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setBusy('');
    }
  };

  const collectPayment = async () => {
    const amount = Number(pay.amount);
    if (!amount || amount <= 0) {
      toast.error(t('admin.amount'));
      return;
    }
    setBusy('pay');
    try {
      await api.post('/payments/', { order: order.id, amount: pay.amount, method: pay.method, note: pay.note });
      toast.success(t('admin.paymentSuccess'));
      setPay({ amount: '', method: 'CASH', note: '' });
      refreshAll();
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setBusy('');
    }
  };

  const openEdit = () => {
    setEditLines(order.items.map((item) => ({ menu_item: item.menu_item, name: item.name, quantity: item.quantity, comment: item.comment || '' })));
    setEditing(true);
  };

  const saveItems = async () => {
    if (editLines.length === 0) {
      toast.error(t('admin.noItems'));
      return;
    }
    setBusy('items');
    try {
      await api.put(`/orders/${order.id}/items/`, {
        items: editLines.filter((line) => line.menu_item).map(({ menu_item, quantity, comment }) => ({ menu_item, quantity: Number(quantity), comment })),
      });
      toast.success(t('common.saved'));
      setEditing(false);
      refreshAll();
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setBusy('');
    }
  };

  const showReceipt = async () => {
    try {
      const res = await api.get(`/orders/${order.id}/receipt/`);
      printReceipt(res.data);
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  const currency = 'UZS';

  return (
    <>
      <Modal open={Boolean(orderId)} onClose={onClose} title={`${t('admin.orderDetails')}${order ? ` #${order.id}` : ''}`} size="lg">
        {loading && !order ? (
          <div className="space-y-3">{[0, 1, 2].map((key) => <Skeleton key={key} className="h-12 w-full" />)}</div>
        ) : error ? (
          <ErrorState message={error} onRetry={reload} />
        ) : order ? (
          <div className="space-y-5">
            <div className="flex flex-wrap items-center gap-2">
              <StatusBadge status={order.status} />
              <StatusBadge status={order.payment_status} />
              <span className="text-sm text-stone-500 dark:text-stone-400">
                {formatDate(order.created_at, true)} · {order.order_type_display}
                {order.table_number ? ` · №${order.table_number}` : ''}{order.waiter_name ? ` · ${order.waiter_name}` : ''}
              </span>
            </div>

            {(order.customer_name || order.customer_phone) && (
              <p className="text-sm text-stone-600 dark:text-stone-300">{order.customer_name} {order.customer_phone && `· ${order.customer_phone}`}</p>
            )}
            {order.comment && <p className="flex items-start gap-2 rounded-xl bg-stone-50 p-3 text-sm dark:bg-white/5"><Icon name="message" className="mt-0.5 h-4 w-4 shrink-0 text-stone-400" /> {order.comment}</p>}
            {order.status_reason && ['CANCELLED', 'REJECTED'].includes(order.status) && (
              <p className="rounded-xl bg-red-50 p-3 text-sm text-red-700 dark:bg-red-500/10 dark:text-red-300">{t('admin.reason')}: {order.status_reason}</p>
            )}

            {order.available_actions?.length > 0 && (
              <div className="flex flex-wrap gap-2">
                {order.available_actions.map((action) => (
                  <button
                    key={action}
                    type="button"
                    className={`${ACTION_STYLES[action] || 'btn-primary'} btn-sm`}
                    disabled={Boolean(busy)}
                    onClick={() => {
                      if (['cancel', 'reject'].includes(action)) {
                        setReason('');
                        setReasonAction(action);
                      } else {
                        runAction(action);
                      }
                    }}
                  >
                    {t(ACTION_LABELS[action])}
                  </button>
                ))}
              </div>
            )}

            <div>
              <div className="mb-2 flex items-center justify-between">
                <h3 className="font-display text-lg font-bold">{t('customer.items')}</h3>
                {order.can_edit_items && !editing && (
                  <button type="button" className="btn-outline btn-sm" onClick={openEdit}>{t('admin.editItems')}</button>
                )}
              </div>
              {editing ? (
                <div className="space-y-3 rounded-2xl border border-stone-200 p-4 dark:border-white/10">
                  {editLines.map((line, index) => (
                    <div key={index} className="flex flex-wrap items-center gap-2">
                      <span className="min-w-0 flex-1 truncate text-sm font-medium">{line.name}</span>
                      <input type="number" min="1" max="50" className="input w-20 py-1.5" value={line.quantity} onChange={(e) => setEditLines((current) => current.map((entry, i) => i === index ? { ...entry, quantity: e.target.value } : entry))} aria-label={t('common.quantity')} />
                      <button type="button" className="rounded-lg p-2 text-stone-400 hover:bg-red-50 hover:text-red-600" onClick={() => setEditLines((current) => current.filter((_, i) => i !== index))} aria-label={t('common.delete')}><Icon name="trash" className="h-4 w-4" /></button>
                    </div>
                  ))}
                  <div className="flex flex-wrap gap-2 border-t border-stone-200 pt-3 dark:border-white/10">
                    <Select className="input min-w-[180px] flex-1" value={newLine.menu_item} onChange={(e) => setNewLine((p) => ({ ...p, menu_item: e.target.value }))} aria-label={t('admin.selectItem')}>
                      <option value="">{t('admin.selectItem')}</option>
                      {menuItems.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
                    </Select>
                    <input type="number" min="1" max="50" className="input w-20" value={newLine.quantity} onChange={(e) => setNewLine((p) => ({ ...p, quantity: e.target.value }))} aria-label={t('common.quantity')} />
                    <button
                      type="button"
                      className="btn-outline btn-sm"
                      onClick={() => {
                        const item = menuItems.find((entry) => String(entry.id) === String(newLine.menu_item));
                        if (!item) return;
                        setEditLines((current) => [...current, { menu_item: item.id, name: item.name, quantity: Math.max(1, Number(newLine.quantity) || 1), comment: '' }]);
                        setNewLine({ menu_item: '', quantity: 1, comment: '' });
                      }}
                    >
                      + {t('common.add')}
                    </button>
                  </div>
                  <div className="flex justify-end gap-2">
                    <button type="button" className="btn-outline btn-sm" onClick={() => setEditing(false)}>{t('common.cancel')}</button>
                    <button type="button" className="btn-primary btn-sm" onClick={saveItems} disabled={busy === 'items'}>
                      {busy === 'items' && <Spinner className="h-4 w-4" />}
                      {t('admin.saveItems')}
                    </button>
                  </div>
                </div>
              ) : (
                <ul className="divide-y divide-stone-100 dark:divide-white/5">
                  {order.items.map((item) => (
                    <li key={item.id} className="flex items-start justify-between gap-4 py-2.5 text-sm">
                      <span>
                        <span className="font-semibold">{item.quantity}×</span> {item.name}
                        {item.comment && <em className="block text-xs text-stone-500 dark:text-stone-400">“{item.comment}”</em>}
                      </span>
                      <span className="font-semibold">{formatMoney(item.line_total, currency)}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>

            <div className="rounded-2xl bg-stone-50 p-4 text-sm dark:bg-white/5">
              <div className="flex justify-between py-1"><span>{t('customer.subtotalLabel')}</span><span>{formatMoney(order.subtotal, currency)}</span></div>
              {Number(order.service_fee) > 0 && <div className="flex justify-between py-1"><span>{t('customer.serviceFee')}</span><span>{formatMoney(order.service_fee, currency)}</span></div>}
              <div className="flex justify-between border-t border-stone-200 py-2 font-bold dark:border-white/10"><span>{t('common.total')}</span><span className="font-display text-lg">{formatMoney(order.total_amount, currency)}</span></div>
              <div className="flex justify-between py-1 text-emerald-700 dark:text-emerald-300"><span>{t('customer.paid')}</span><span>{formatMoney(order.paid_amount, currency)}</span></div>
              <div className="flex justify-between py-1 text-amber-700 dark:text-amber-300"><span>{t('customer.remaining')}</span><span>{formatMoney(order.remaining_amount, currency)}</span></div>
            </div>

            {canPay && !['CANCELLED', 'REJECTED', 'PAID'].includes(order.status) && order.payment_status !== 'PAID' && (
              <div className="rounded-2xl border border-stone-200 p-4 dark:border-white/10">
                <h3 className="mb-3 font-display text-lg font-bold">{t('admin.collectPayment')}</h3>
                <div className="grid gap-3 sm:grid-cols-4">
                  <input type="number" min="0" step="0.01" className="input" placeholder={t('admin.amount')} value={pay.amount || order.remaining_amount} onChange={(e) => setPay((p) => ({ ...p, amount: e.target.value }))} aria-label={t('admin.amount')} />
                  <Select className="input" value={pay.method} onChange={(e) => setPay((p) => ({ ...p, method: e.target.value }))} aria-label={t('admin.method')}>
                    <option value="CASH">{t('admin.cash')}</option>
                    <option value="CARD">{t('admin.card')}</option>
                  </Select>
                  <input className="input" placeholder={`${t('common.comment')}`} value={pay.note} onChange={(e) => setPay((p) => ({ ...p, note: e.target.value }))} aria-label={t('common.comment')} />
                  <button type="button" className="btn-accent" onClick={collectPayment} disabled={busy === 'pay'}>
                    {busy === 'pay' && <Spinner className="h-4 w-4" />}
                    {t('admin.collectPayment')}
                  </button>
                </div>
              </div>
            )}

            {order.status_history?.length > 0 && (
              <div>
                <h3 className="mb-2 font-display text-lg font-bold">{t('admin.orderHistory')}</h3>
                <ul className="space-y-2 text-sm">
                  {order.status_history.map((entry) => (
                    <li key={entry.id} className="flex flex-wrap items-center gap-2 text-stone-600 dark:text-stone-300">
                      <span className="font-semibold">{t(`status.${entry.to_status}`)}</span>
                      <span className="text-xs text-stone-400">{formatDate(entry.created_at, true)}{entry.changed_by_name ? ` · ${entry.changed_by_name}` : ''}</span>
                      {entry.note && <span className="flex w-full items-start gap-1 text-xs text-stone-500 dark:text-stone-400"><Icon name="cornerDownRight" className="mt-0.5 h-3 w-3 shrink-0" /> {entry.note}</span>}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            <div className="flex flex-wrap justify-end gap-2 border-t border-stone-200 pt-4 dark:border-white/10">
              <button type="button" className="btn-outline btn-sm" onClick={showReceipt}><Icon name="printer" className="h-4 w-4" /> {t('common.print')}</button>
              <button type="button" className="btn-primary btn-sm" onClick={onClose}>{t('common.close')}</button>
            </div>
          </div>
        ) : null}
      </Modal>

      <Modal
        open={Boolean(reasonAction)}
        onClose={() => setReasonAction(null)}
        title={t(ACTION_LABELS[reasonAction] || 'common.confirm')}
        size="sm"
        footer={
          <>
            <button type="button" className="btn-outline" onClick={() => setReasonAction(null)}>{t('common.cancel')}</button>
            <button
              type="button"
              className="btn-danger"
              disabled={Boolean(busy)}
              onClick={() => runAction(reasonAction, reason)}
            >
              {busy && <Spinner className="h-4 w-4" />}
              {t('common.confirm')}
            </button>
          </>
        }
      >
        <Field label={t('admin.reason')} htmlFor="action-reason">
          <textarea id="action-reason" rows={3} className="input" value={reason} onChange={(e) => setReason(e.target.value)} placeholder={t('common.optional')} />
        </Field>
      </Modal>
    </>
  );
}

export default function OrdersPage() {
  const { t, lang } = useI18n();
  const [status, setStatus] = useState('');
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState(null);
  const [newOpen, setNewOpen] = useState(false);

  const query = useMemo(() => {
    const params = new URLSearchParams({ page: String(page), page_size: '10', ordering: '-created_at' });
    if (status) params.set('status', status);
    if (search.trim()) params.set('search', search.trim());
    return params.toString();
  }, [status, search, page]);

  const { data, loading, error, reload } = useApi(`/orders/?${query}`, [query]);
  const orders = data?.results || [];

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-3xl font-extrabold">{t('nav.orders')}</h1>
          <p className="mt-1 text-sm text-stone-500 dark:text-stone-400">{data?.count ?? 0} {t('admin.totalOrders')}</p>
        </div>
        <button type="button" className="btn-primary" onClick={() => setNewOpen(true)}>+ {t('admin.newOrder')}</button>
      </div>

      <div className="card p-4">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-center">
          <div className="relative flex-1">
            <span className="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 text-stone-400">
              <Icon name="search" className="h-[18px] w-[18px]" />
            </span>
            <input
              type="search"
              className="input pl-10"
              placeholder={t('admin.searchOrders')}
              value={search}
              onChange={(e) => { setSearch(e.target.value); setPage(1); }}
              aria-label={t('common.search')}
            />
          </div>
          <div className="flex gap-1.5 overflow-x-auto pb-1">
            {STATUS_TABS.map((tab) => (
              <button
                key={tab || 'all'}
                type="button"
                onClick={() => { setStatus(tab); setPage(1); }}
                className={`whitespace-nowrap rounded-xl px-3 py-2 text-xs font-semibold transition ${
                  status === tab ? 'bg-accent-700 text-white' : 'bg-stone-100 text-stone-600 hover:bg-stone-200 dark:bg-white/5 dark:text-stone-300'
                }`}
              >
                {tab ? t(`status.${tab}`) : t('common.all')}
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="card overflow-hidden">
        {loading && !data ? (
          <TableSkeleton rows={6} />
        ) : error ? (
          <ErrorState message={error} onRetry={reload} />
        ) : orders.length === 0 ? (
          <EmptyState icon="receipt" title={t('common.empty')} text={t('admin.searchOrders')} />
        ) : (
          <div className={`table-wrap ${loading ? 'opacity-60' : ''}`}>
            <table className="data-table">
              <thead>
                <tr>
                  <th>#</th><th>{t('common.time')}</th><th>{t('customer.orderType')}</th><th>{t('customer.contactName')}</th>
                  <th>{t('customer.items')}</th><th className="text-right">{t('common.total')}</th><th>{t('common.status')}</th><th className="text-right">{t('common.actions')}</th>
                </tr>
              </thead>
              <tbody>
                {orders.map((order) => (
                  <tr key={order.id} className="cursor-pointer" onClick={() => setSelected(order.id)}>
                    <td className="font-semibold">#{order.id}</td>
                    <td className="whitespace-nowrap text-xs text-stone-500 dark:text-stone-400">{formatDate(order.created_at)}<br />{formatTime(order.created_at?.slice(11, 16))}</td>
                    <td>{t(`customer.${order.order_type === 'DINE_IN' ? 'dineIn' : order.order_type === 'PREORDER' ? 'preorder' : 'takeaway'}`)}{order.table_number ? ` · №${order.table_number}` : ''}</td>
                    <td>{order.customer_name || '—'}<span className="block text-xs text-stone-400">{order.customer_phone}</span></td>
                    <td className="max-w-[220px] truncate text-xs text-stone-500 dark:text-stone-400">{order.items.map((item) => `${item.quantity}× ${item.name}`).join(', ')}</td>
                    <td className="text-right font-semibold">{formatMoney(order.total_amount, lang === 'ru' ? 'UZS' : 'UZS')}</td>
                    <td><div className="flex flex-col gap-1"><StatusBadge status={order.status} /><StatusBadge status={order.payment_status} /></div></td>
                    <td className="text-right">
                      <button type="button" className="btn-outline btn-sm" onClick={(e) => { e.stopPropagation(); setSelected(order.id); }}>{t('common.details')}</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <Pagination page={data?.page || 1} pages={data?.pages || 1} onChange={setPage} />
      </div>

      <OrderDetailModal orderId={selected} onClose={() => setSelected(null)} onChanged={reload} />
      <NewOrderModal open={newOpen} onClose={() => setNewOpen(false)} onCreated={() => { setPage(1); reload(); }} />
    </div>
  );
}
