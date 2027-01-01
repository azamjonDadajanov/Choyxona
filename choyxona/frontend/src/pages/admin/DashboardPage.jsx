import { Link } from 'react-router-dom';
import Chart from 'react-apexcharts';
import useApi from '../../hooks/useApi';
import { useI18n } from '../../contexts/I18nContext';
import { useTheme } from '../../contexts/ThemeContext';
import { ErrorState, Skeleton, StatCard, StatusBadge } from '../../components/ui';
import { formatDate, formatMoney, formatTime } from '../../lib/format';
import Icon from '../../components/Icon';
import { chartColors } from '../../theme/palette';

export default function DashboardPage() {
  const { t } = useI18n();
  const { theme } = useTheme();
  const { data, loading, error, reload } = useApi('/reports/dashboard/');

  if (loading && !data) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-9 w-64" />
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {[0, 1, 2, 3].map((key) => <Skeleton key={key} className="h-28 w-full rounded-2xl" />)}
        </div>
        <div className="grid gap-6 lg:grid-cols-3">
          <Skeleton className="h-80 w-full rounded-2xl lg:col-span-2" />
          <Skeleton className="h-80 w-full rounded-2xl" />
        </div>
      </div>
    );
  }
  if (error || !data) return <div className="card"><ErrorState message={error} onRetry={reload} /></div>;

  const currency = data.currency || 'UZS';
  const dark = theme === 'dark';
  const colors = dark ? chartColors.dark : chartColors.light;
  const series = data.revenue_series || [];
  const areaOptions = {
    chart: { type: 'area', toolbar: { show: false }, background: 'transparent', fontFamily: 'Inter, sans-serif' },
    colors: [colors.revenue],
    dataLabels: { enabled: false },
    stroke: { curve: 'smooth', width: 2.5 },
    fill: { type: 'gradient', gradient: { opacityFrom: 0.35, opacityTo: 0.02 } },
    grid: { borderColor: colors.grid, strokeDashArray: 4 },
    xaxis: {
      categories: series.map((point) => point.date.slice(5)),
      labels: { style: { colors: colors.axis, fontSize: '11px' } },
    },
    yaxis: { labels: { formatter: (value) => (value >= 1000 ? `${Math.round(value / 1000)}k` : value), style: { colors: colors.axis, fontSize: '11px' } } },
    tooltip: { y: { formatter: (value) => formatMoney(value, currency) } },
  };
  const areaSeries = [{ name: t('admin.todayRevenue'), data: series.map((point) => Number(point.revenue || 0)) }];

  const statusKeys = Object.keys(data.orders_by_status || {});
  const donutOptions = {
    chart: { type: 'donut', fontFamily: 'Inter, sans-serif' },
    labels: statusKeys.map((key) => t(`status.${key}`)),
    colors: chartColors.light.statusSeries,
    legend: { position: 'bottom', labels: { colors: colors.legend } },
    dataLabels: { enabled: false },
    stroke: { width: 0 },
  };
  const donutSeries = statusKeys.map((key) => data.orders_by_status[key]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-3xl font-extrabold">{t('admin.dashboardTitle')}</h1>
        <p className="mt-1 text-sm text-stone-500 dark:text-stone-400">{formatDate(new Date().toISOString())}</p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label={t('admin.todayRevenue')} value={formatMoney(data.today.revenue.net, currency)} hint={`${t('admin.monthly')}: ${formatMoney(data.month.revenue, currency)}`} icon="coins" tone="accent" />
        <StatCard label={t('admin.todayOrders')} value={data.today.orders.total} hint={`${data.new_orders} ${t('status.NEW')}`} icon="receipt" tone="info" />
        <StatCard label={t('admin.activeOrders')} value={data.active_orders} hint={`${data.tables.occupied}/${data.tables.total} ${t('nav.tables')}`} icon="flame" tone="accent" />
        <StatCard label={t('admin.todayReservations')} value={data.today.reservations.total} hint={`${data.pending_reservations} ${t('status.PENDING')}`} icon="calendar" tone="accent" />
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="card min-w-0 p-5 lg:col-span-2">
          <h2 className="font-display text-lg font-bold">{t('admin.revenueChart')}</h2>
          <div className="mt-2">
            <Chart options={areaOptions} series={areaSeries} type="area" height={280} width="100%" />
          </div>
        </div>
        <div className="card min-w-0 p-5">
          <h2 className="font-display text-lg font-bold">{t('admin.ordersByStatus')}</h2>
          {donutSeries.length ? (
            <Chart options={donutOptions} series={donutSeries} type="donut" height={280} width="100%" />
          ) : (
            <p className="mt-8 text-center text-sm text-stone-500 dark:text-stone-400">{t('common.noData')}</p>
          )}
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="card min-w-0 p-5 lg:col-span-2">
          <div className="flex items-center justify-between">
            <h2 className="font-display text-lg font-bold">{t('admin.recentOrders')}</h2>
            <Link to="/admin/orders" className="inline-flex items-center gap-1 text-sm font-semibold text-accent-700 hover:underline dark:text-accent-300">{t('common.details')} <Icon name="arrowRight" className="h-4 w-4" /></Link>
          </div>
          <div className="table-wrap mt-3">
            <table className="data-table min-w-0">
              <thead><tr><th>#</th><th>{t('common.status')}</th><th>{t('customer.orderType')}</th><th>{t('customer.contactName')}</th><th className="text-right">{t('common.total')}</th></tr></thead>
              <tbody>
                {(data.recent_orders || []).map((order) => (
                  <tr key={order.id}>
                    <td className="font-semibold">#{order.id}</td>
                    <td><StatusBadge status={order.status} /></td>
                    <td>{t(`customer.${order.order_type === 'DINE_IN' ? 'dineIn' : order.order_type === 'PREORDER' ? 'preorder' : 'takeaway'}`)}{order.table ? ` · №${order.table}` : ''}</td>
                    <td>{order.customer_name || '—'}</td>
                    <td className="text-right font-semibold">{formatMoney(order.total_amount, currency)}</td>
                  </tr>
                ))}
                {(data.recent_orders || []).length === 0 && <tr><td colSpan={5} className="text-center text-stone-500">{t('common.noData')}</td></tr>}
              </tbody>
            </table>
          </div>
        </div>

        <div className="min-w-0 space-y-6">
          <div className="card p-5">
            <div className="flex items-center justify-between">
              <h2 className="font-display text-lg font-bold">{t('admin.lowStock')}</h2>
              <span className={`badge ${data.low_stock_count ? 'bg-red-100 text-red-700 dark:bg-red-500/15 dark:text-red-300' : 'bg-emerald-100 text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-300'}`}>{data.low_stock_count}</span>
            </div>
            <ul className="mt-3 space-y-2 text-sm">
              {(data.low_stock_items || []).map((item) => (
                <li key={item.id} className="flex items-center justify-between rounded-xl bg-red-50 px-3 py-2 dark:bg-red-500/10">
                  <span className="font-medium">{item.name}</span>
                  <span className="text-xs text-red-700 dark:text-red-300">{Number(item.available).toFixed(2)} / {Number(item.min_stock).toFixed(0)} {item.unit}</span>
                </li>
              ))}
              {data.low_stock_items?.length === 0 && <li className="text-stone-500 dark:text-stone-400">{t('common.noData')}</li>}
            </ul>
          </div>
          <div className="card p-5">
            <h2 className="font-display text-lg font-bold">{t('admin.topItems')}</h2>
            <ol className="mt-3 space-y-3">
              {(data.top_items || []).map((item, index) => (
                <li key={`${item.menu_item}-${item.name}`} className="flex items-center gap-3 text-sm">
                  <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-accent-100 text-xs font-bold text-accent-800 dark:bg-accent-500/20 dark:text-accent-300">{index + 1}</span>
                  <span className="min-w-0 flex-1 truncate font-medium">{item.name}</span>
                  <span className="text-stone-500 dark:text-stone-400">{item.quantity}×</span>
                </li>
              ))}
              {(data.top_items || []).length === 0 && <li className="text-sm text-stone-500 dark:text-stone-400">{t('common.noData')}</li>}
            </ol>
          </div>
        </div>
      </div>

      <div className="card p-5">
        <div className="flex items-center justify-between">
          <h2 className="font-display text-lg font-bold">{t('admin.upcomingReservations')}</h2>
          <Link to="/admin/reservations" className="inline-flex items-center gap-1 text-sm font-semibold text-accent-700 hover:underline dark:text-accent-300">{t('common.details')} <Icon name="arrowRight" className="h-4 w-4" /></Link>
        </div>
        <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {(data.upcoming_reservations || []).map((reservation) => (
            <div key={reservation.id} className="rounded-xl border border-stone-200 p-4 dark:border-white/10">
              <div className="flex items-center justify-between gap-2">
                <p className="font-semibold">{reservation.customer_name}</p>
                <StatusBadge status={reservation.status} />
              </div>
              <p className="mt-1 text-sm text-stone-500 dark:text-stone-400">{formatDate(reservation.date)} · {formatTime(reservation.start_time)}–{formatTime(reservation.end_time)}</p>
              <p className="mt-1 flex items-center gap-1 text-xs text-stone-500 dark:text-stone-400">
                №{reservation.table} · {reservation.guests} <Icon name="users" className="h-3.5 w-3.5" />
              </p>
            </div>
          ))}
          {(data.upcoming_reservations || []).length === 0 && <p className="text-sm text-stone-500 dark:text-stone-400">{t('common.noData')}</p>}
        </div>
      </div>
    </div>
  );
}
