/**
 * Choyxona color primitives.
 *
 * Every ramp is generated in OKLCH with one constant hue and a steady
 * lightness scale, then converted to sRGB hex (the project's notation).
 * Lightness rises evenly; the vividness peaks on the solid-fill steps.
 *
 *   accent    hue 165°  interactive, selected, primary actions (tea green)
 *   stone     hue  75°  warm neutral: backgrounds, borders, body text
 *   red       hue  27°  danger, errors, destructive actions
 *   amber     hue  75°  warning, pending, in-progress
 *   emerald   hue 140°  success, completed, paid (28° from accent)
 *   blue      hue 255°  info, new items
 *
 * Role mapping (Tailwind steps):
 *   50/100 subtle bg · 200 border/selected bg · 300 border/focus ring
 *   600 solid fill · 700 solid fill hover / low-contrast text
 *   900 high-contrast text · 950 dark page background
 */

export const palette = {
  accent: {
    50: '#f2f9f5',
    100: '#dbf4e8',
    200: '#a2f0cd',
    300: '#74deb3',
    400: '#47bb90',
    500: '#239770',
    600: '#007b58',
    700: '#006144',
    800: '#114935',
    900: '#153327',
    950: '#0d1a15',
  },
  stone: {
    50: '#f9f8f7',
    100: '#f1f0ee',
    200: '#e2e1df',
    300: '#cfcbc6',
    400: '#a29e98',
    500: '#746f69',
    600: '#57534e',
    700: '#413e39',
    800: '#2e2b27',
    900: '#1c1a18',
    950: '#0b0a08',
  },
  red: {
    50: '#f9f6f6',
    100: '#f4eae9',
    200: '#f0d5d2',
    300: '#eeb6af',
    400: '#f17b70',
    500: '#eb282a',
    600: '#c40014',
    700: '#9c000d',
    800: '#741413',
    900: '#4f1714',
    950: '#270f0c',
  },
  amber: {
    50: '#f9f6f3',
    100: '#f4ebe1',
    200: '#efd9ba',
    300: '#edbc77',
    400: '#d0973f',
    500: '#aa761e',
    600: '#8b5d00',
    700: '#6e4800',
    800: '#53390e',
    900: '#392912',
    950: '#1d160c',
  },
  emerald: {
    50: '#f3f9f2',
    100: '#dff4da',
    200: '#b1f1a2',
    300: '#81e16b',
    400: '#59be40',
    500: '#3a9a1f',
    600: '#237c00',
    700: '#1a6200',
    800: '#1b4b0e',
    900: '#193412',
    950: '#0f1b0c',
  },
  blue: {
    50: '#f5f7f9',
    100: '#e8edf4',
    200: '#d0deef',
    300: '#acc8ed',
    400: '#6ca6ef',
    500: '#1f80ec',
    600: '#0065c5',
    700: '#004f9d',
    800: '#0e3e74',
    900: '#132d4e',
    950: '#0c1826',
  },
};

/**
 * Chart tokens. ApexCharts cannot read Tailwind utilities, so the chart
 * configs import the same primitives through these named roles.
 */
export const chartColors = {
  light: {
    grid: palette.stone[200],
    axis: palette.stone[600],
    legend: palette.stone[700],
    revenue: palette.accent[600],
    expenses: palette.amber[600],
    statusSeries: [
      palette.blue[500],
      palette.accent[500],
      palette.amber[500],
      palette.emerald[500],
      palette.red[500],
      palette.stone[400],
    ],
  },
  dark: {
    grid: 'rgba(255,255,255,.08)',
    axis: palette.stone[400],
    legend: palette.stone[200],
    revenue: palette.accent[400],
    expenses: palette.amber[400],
  },
};
