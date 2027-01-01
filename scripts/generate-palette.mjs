// Generates the Choyxona color ramps in OKLCH and emits hex.
// Run: npm run palette
import { converter, inGamut, formatHex } from 'culori'

const toRgb = converter('rgb')
const inSrgb = inGamut('rgb')

const STEPS = [50, 100, 200, 300, 400, 500, 600, 700, 800, 900, 950]
// Perceived lightness per step: finer at the light end, wider mid-ramp.
const LIGHTNESS = [0.98, 0.945, 0.905, 0.86, 0.77, 0.68, 0.59, 0.5, 0.43, 0.37, 0.28]
// Vividness as a share of each hue's own sRGB maximum, peaking mid-ramp.
const CHROMA_FACTOR = [0.08, 0.16, 0.3, 0.48, 0.72, 0.92, 1.0, 0.9, 0.72, 0.55, 0.38]

function maxChroma(L, H) {
  let lo = 0
  let hi = 0.4
  for (let i = 0; i < 30; i++) {
    const mid = (lo + hi) / 2
    if (inSrgb({ mode: 'oklch', l: L, c: mid, h: H })) lo = mid
    else hi = mid
  }
  return lo
}

function ramp(hue, maxFactor, fixedChroma) {
  return STEPS.map((step, i) => {
    const L = LIGHTNESS[i]
    const c = fixedChroma ?? maxChroma(L, hue) * CHROMA_FACTOR[i] * maxFactor
    const hex = formatHex(toRgb({ mode: 'oklch', l: L, c, h: hue }))
    return { step, hex, L, C: c, H: hue }
  })
}

// Accent: warm tea amber. Danger: red, Success: green. All > 15 deg apart in hue.
const RAMPS = {
  neutral: ramp(70, 0.12, null),
  accent: ramp(72, 0.95, null),
  danger: ramp(27, 0.95, null),
  success: ramp(152, 0.85, null),
}

for (const [name, steps] of Object.entries(RAMPS)) {
  for (const s of steps) console.log(`--${name}-${s.step}: ${s.hex};`)
  console.log('')
}
