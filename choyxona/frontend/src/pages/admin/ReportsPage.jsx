import { useMemo, useState } from 'react';
import Chart from 'react-apexcharts';
import toast from 'react-hot-toast';
import api, { getErrorMessage } from '../../api/client';
import { useI18n } from '../../contexts/I18nContext';
import { useTheme } from '../../contexts/ThemeContext';
import useApi from '../../hooks/useApi';
import { EmptyState, ErrorState, Skeleton, StatCard, StatusBadge } from '../../components/ui';
import { formatMoney, formatNumber, todayISO } from '../../lib/format';
import Icon from '../../components/Icon';
import { chartColors } from '../../theme/palette';

export default function ReportsPage() {
  const { t } = useI18n();
  const { theme } = useTheme();
  const [period, setPeriod] = useState('weekly');
  const [dateFrom, setDateFrom] = useState(todayISO(-6));
  const [dateTo, setDateTo] = useState(todayISO(0));
  const [exporting, setExporting] = useState('');

  const query = useMemo(() => {
    if (period === 'custom') {
      const params = new URLSearchParams();
      if (dateFrom) params.set('date_from', dateFrom);
      if (dateTo) params.set('date_to', dateTo);
      return params.toString();
    }
    return `period=${period}`;
  }, [period, dateFrom, dateTo]);

  const { data, loading, error, reload } = useApi(`/reports/summary/?${query}`, [query]);
  const dark = theme === 'dark';
  const colors = dark ? chartColors.dark : chartColors.light;
  const currency = data?.currency || 'UZS';
  const series = data?.revenue_series || [];

  const chartOptions = {
    chart: { type: 'bar', toolbar: { show: false }, fontFamily: 'Inter, sans-serif', background: 'transparent' },
    colors: [colors.revenue, colors.expenses],
    plotOptions: { bar: { columnWidth: '50%', borderRadius: 5 } },
    dataLabels: { enabled: false },
    grid: { borderColor: colors.grid, strokeDashArray: 4 },
    xaxis: { categories: series.map((point) => point.date.slice(5)), labels: { style: { colors: colors.axis, fontSize: '11px' } } },
    yaxis: { labels: { formatter: (value) => (value >= 1000 ? `${Math.round(value / 1000)}k` : value), style: { colors: colors.axis, fontSize: '11px' } } },
    legend: { labels: { colors: colors.legend } },
    tooltip: { y: { formatter: (value) => formatMoney(value, currency) } },
  };
  const chartSeries = [
    { name: t('admin.netRevenue'), data: series.map((point) => Number(point.revenue || 0)) },
    { name: t('admin.expensesTotal'), data: series.map((point) => Number(point.expenses || 0)) },
  ];

  const exportReport = async (report) => {
    setExporting(report);
    try {
      const res = await api.get(`/reports/export/?report=${report}&${query}`, { responseType: 'blob' });
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const link = document.createElement('a');
      link.href = url;
      link.download = `choyxona-${report}.xlsx`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setExporting('');
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-3xl font-extrabold">{t('admin.reportsTitle')}</h1>
          <p className="mt-1 text-sm text-stone-500 dark:text-stone-400">{data?.period?.date_from} — {data?.period?.date_to}</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button type="button" className="btn-outline" onClick={() => exportReport('summary')} disabled={Boolean(exporting)}>
            {exporting === 'summary' ? '…' : <Icon name="download" className="h-4 w-4" />} {t('common.export')}
          </button>
          <button type="button" className="btn-outline" onClick={() => exportReport('orders')} disabled={Boolean(exporting)}>
            {exporting === 'orders' ? '…' : <Icon name="download" className="h-4 w-4" />} {t('nav.orders')}
          </button>
        </div>
      </div>

      <div className="card flex flex-col gap-3 p-4 lg:flex-row lg:items-center">
        <div className="flex flex-wrap gap-1.5">
          {['daily', 'weekly', 'monthly', 'custom'].map((key) => (
            <button key={key} type="button" onClick={() => setPeriod(key)} className={`rounded-xl px-3.5 py-2 text-sm font-semibold transition ${period === key ? 'bg-accent-700 text-white' : 'bg-stone-100 text-stone-600 hover:bg-stone-200 dark:bg-white/5 dark:text-stone-300'}`}>
              {t(`admin.${key}`)}
            </button>
          ))}
        </div>
        {period === 'custom' && (
          <div className="flex flex-wrap items-center gap-2">
            <input type="date" className="input w-auto" value={dateFrom} onChange={(e) => setDateFrom(e.target.value)} aria-label={t('common.from')} />
            <span className="text-stone-400">—</span>
            <input type="date" className="input w-auto" value={dateTo} onChange={(e) => setDateTo(e.target.value)} aria-label={t('common.to')} />
          </div>
        )}
      </div>

      {loading && !data ? (
        <div className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">{[0, 1, 2, 3].map((key) => <Skeleton key={key} className="h-28 w-full rounded-2xl" />)}</div>
          <Skeleton className="h-80 w-full rounded-2xl" />
        </div>
      ) : error ? (
        <div className="card"><ErrorState message={error} onRetry={reload} /></div>
      ) : data ? (
        <>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <StatCard label={t('admin.netRevenue')} value={formatMoney(data.revenue.net, currency)} hint={`${t('admin.grossRevenue')}: ${formatMoney(data.revenue.gross, currency)}`} icon="coins" tone="accent" />
            <StatCard label={t('admin.expensesTotal')} value={formatMoney(data.expenses.total, currency)} hint={`${t('admin.refundsTotal')}: ${formatMoney(data.revenue.refunds, currency)}`} icon="wallet" tone="danger" />
            <StatCard label={t('admin.estimatedProfit')} value={formatMoney(data.estimated_profit, currency)} hint={`${t('admin.recipeCost')}: ${formatMoney(data.estimated_cogs, currency)}`} icon="trendingUp" tone="accent" />
            <StatCard label={t('admin.avgCheck')} value={formatMoney(data.orders.average_check, currency)} hint={`${data.orders.completed} / ${data.orders.total} ${t('admin.completedOrders')}`} icon="receipt" tone="info" />
          </div>

          <div className="grid gap-6 lg:grid-cols-3">
            <div className="card min-w-0 p-5 lg:col-span-2">
              <h2 className="font-display text-lg font-bold">{t('admin.revenueChart')}</h2>
              {series.length ? (
                <Chart options={chartOptions} series={chartSeries} type="bar" height={280} width="100%" />
              ) : (
                <p className="mt-10 text-center text-sm text-stone-500">{t('common.noData')}</p>
              )}
            </div>
            <div className="card p-5">
              <h2 className="font-display text-lg font-bold">{t('admin.ordersByStatus')}</h2>
              <ul className="mt-4 space-y-3">
                {Object.entries(data.orders.by_status || {}).map(([key, count]) => (
                  <li key={key} className="flex items-center justify-between text-sm">
                    <StatusBadge status={key} />
                    <span className="font-bold">{count}</span>
                  </li>
                ))}
                {Object.keys(data.orders.by_status || {}).length === 0 && <li className="text-sm text-stone-500">{t('common.noData')}</li>}
              </ul>
              <h3 className="mt-6 font-display text-lg font-bold">{t('admin.paymentMethods')}</h3>
              <ul className="mt-3 space-y-2 text-sm">
                {(data.payment_methods || []).map((row) => (
                  <li key={row.method} className="flex justify-between"><span>{t(`status.${row.method}`)}</span><span className="font-semibold">{formatMoney(row.total, currency)}</span></li>
                ))}
                {(data.payment_methods || []).length === 0 && <li className="text-stone-500">{t('common.noData')}</li>}
              </ul>
            </div>
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <div className="card overflow-hidden">
              <h2 className="p-5 pb-3 font-display text-lg font-bold">{t('admin.topItems')}</h2>
              {data.top_items.length === 0 ? (
                <EmptyState icon="soup" title={t('common.noData')} />
              ) : (
                <div className="table-wrap">
                  <table className="data-table min-w-0">
                    <thead><tr><th>#</th><th>{t('common.name')}</th><th className="text-right">{t('common.quantity')}</th><th className="text-right">{t('common.total')}</th></tr></thead>
                    <tbody>
                      {data.top_items.map((item, index) => (
                        <tr key={`${item.menu_item}-${item.name}`}>
                          <td>{index + 1}</td><td className="font-medium">{item.name}</td>
                          <td className="text-right">{item.quantity}</td>
                          <td className="text-right font-semibold">{formatMoney(item.revenue, currency)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
            <div className="card overflow-hidden">
              <h2 className="p-5 pb-3 font-display text-lg font-bold">{t('admin.stockConsumption')}</h2>
              {data.stock_consumption.length === 0 ? (
                <EmptyState icon="package" title={t('common.noData')} />
              ) : (
                <div className="table-wrap">
                  <table className="data-table min-w-0">
                    <thead><tr><th>{t('admin.ingredients')}</th><th>{t('common.status')}</th><th className="text-right">{t('common.quantity')}</th><th className="text-right">{t('admin.amount')}</th></tr></thead>
                    <tbody>
                      {data.stock_consumption.map((row, index) => (
                        <tr key={index}>
                          <td className="font-medium">{row.ingredient}</td>
                          <td className="text-xs">{t(`movement.${row.movement_type}`)}</td>
                          <td className="text-right">{formatNumber(row.quantity, 3)} {row.unit}</td>
                          <td className="text-right font-semibold">{formatMoney(row.cost, currency)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>

          <div className="card grid gap-4 p-5 sm:grid-cols-3">
            <div><p className="text-xs uppercase tracking-wide text-stone-500">{t('admin.totalReservations')}</p><p className="mt-1 font-display text-2xl font-bold">{data.reservations.total}</p></div>
            <div><p className="text-xs uppercase tracking-wide text-stone-500">{t('admin.ordersCount')}</p><p className="mt-1 font-display text-2xl font-bold">{data.orders.total}</p></div>
            <div><p className="text-xs uppercase tracking-wide text-stone-500">{t('customer.reviews')}</p><p className="mt-1 flex items-center gap-1.5 font-display text-2xl font-bold">{data.reviews.count} · {Number(data.reviews.average).toFixed(1)} <Icon name="star" className="h-5 w-5 fill-amber-400 text-amber-400" /></p></div>
          </div>
        </>
      ) : null}
    </div>
  );
}
