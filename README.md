# Choyxona

Menu website for a teahouse. Guests add dishes to a cart and send an order. The order goes to the admin in Telegram through a bot.

## Run locally

```bash
npm install
npm run dev        # http://localhost:3000
```

For local orders, copy `.env.example` to `.env` and put the bot token in `TELEGRAM_BOT_TOKEN`.

## Test

```bash
npm test           # ramp properties and contrast pairs from styles.css
```

## Colors

The color system follows the `better-colors` skill (`.agents/skills/better-colors`).

- Primitives (`--neutral-*`, `--accent-*`, `--danger-*`, `--success-*`) are hex values generated in OKLCH by `npm run palette`.
- Semantic tokens (`--color-*`) point at primitives. Components use only semantic tokens.
- `npm test` checks ramps (sRGB gamut, lightness steps, hue) and measures every text pair against WCAG 2 AA.

## Deploy to Vercel

1. Import the repository in Vercel. `vercel.json` sets the function runtime for `api/order.js`.
2. In Project Settings → Environment Variables, add:
   - `TELEGRAM_BOT_TOKEN` — token from @BotFather.
   - `TELEGRAM_ADMIN_ID` — Telegram chat id of the admin (default `8314497926`).
3. Deploy. The site is static; `/api/order` is the serverless function.
