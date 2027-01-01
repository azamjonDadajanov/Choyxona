// Verifies the color system in styles.css: ramp properties and rendered contrast pairs.
// Run: npm test
import { readFile } from 'node:fs/promises'
import { converter, inGamut, wcagContrast } from 'culori'

const css = await readFile(new URL('../styles.css', import.meta.url), 'utf8')
const toOklch = converter('oklch')
const inSrgb = inGamut('rgb')

const primitives = {}
const semantics = {}
for (const [, name, value] of css.matchAll(/--([\w-]+):\s*([^;]+);/g)) {
  const v = value.trim()
  if (/^#[0-9a-f]{6}$/i.test(v)) primitives[name] = v
  else if (v.startsWith('var(--')) semantics[name] = v.slice(6, -1)
}

let failed = 0

// 1. Ramps: in sRGB, steady lightness, stable hue, fine light end.
for (const family of ['neutral', 'accent', 'danger', 'success']) {
  const steps = Object.keys(primitives)
    .filter((k) => k.startsWith(`${family}-`))
    .map((k) => ({ step: Number(k.split('-')[1]), hex: primitives[k] }))
    .sort((a, b) => a.step - b.step)
  const lch = steps.map((s) => ({ ...s, ...toOklch(s.hex) }))
  const refHue = lch.find((s) => s.step === 500).h
  const problems = []
  for (let i = 0; i < lch.length; i++) {
    if (!inSrgb(lch[i])) problems.push(`${lch[i].hex} is outside sRGB`)
    if (i > 0) {
      const dL = lch[i - 1].l - lch[i].l
      if (dL < 0.03) problems.push(`steps ${lch[i - 1].step}/${lch[i].step} too close (dL ${dL.toFixed(3)})`)
      if (lch[i - 1].step <= 200 && dL > 0.07) problems.push(`light end steps ${lch[i - 1].step}/${lch[i].step} too far (dL ${dL.toFixed(3)})`)
    }
    // Steps near gray (C < 0.02) carry no readable hue in 8-bit hex, so skip them.
    if (lch[i].c >= 0.02) {
      const hueDiff = Math.abs(((lch[i].h - refHue + 540) % 360) - 180)
      if (hueDiff > 8) problems.push(`${lch[i].hex} hue drifts ${hueDiff.toFixed(1)}°`)
    }
  }
  console.log(`ramp ${family}: ${steps.length} steps, ${problems.length ? 'FAIL ' + problems.join('; ') : 'ok'}`)
  if (problems.length) failed++
}

// 2. Status hues at least 15° from the accent hue.
const hueOf = (family) => toOklch(primitives[`${family}-500`]).h
const hueDistance = (a, b) => Math.abs(((a - b + 540) % 360) - 180)
for (const status of ['danger', 'success']) {
  const d = hueDistance(hueOf(status), hueOf('accent'))
  console.log(`hue distance accent↔${status}: ${d.toFixed(1)}° ${d >= 15 ? 'ok' : 'FAIL'}`)
  if (d < 15) failed++
}

// 3. Contrast of declared token pairs (WCAG 2 AA).
const resolve = (token) => {
  let name = token
  while (semantics[name]) name = semantics[name]
  return primitives[name]
}

const pairs = [
  ['text-primary on bg-page', 'color-text-primary', 'color-bg-page', 4.5],
  ['text-primary on bg-surface', 'color-text-primary', 'color-bg-surface', 4.5],
  ['text-secondary on bg-surface', 'color-text-secondary', 'color-bg-surface', 4.5],
  ['text-on-accent on accent-solid', 'color-text-on-accent', 'color-accent-solid', 4.5],
  ['text-on-accent on accent-solid-hover', 'color-text-on-accent', 'color-accent-solid-hover', 4.5],
  ['accent-text on bg-surface', 'color-accent-text', 'color-bg-surface', 4.5],
  ['accent-text on accent-subtle', 'color-accent-text', 'color-accent-subtle', 4.5],
  ['success-text on bg-surface', 'color-success-text', 'color-bg-surface', 4.5],
  ['success-text on success-subtle', 'color-success-text', 'color-success-subtle', 4.5],
  ['text-on-accent on success-solid', 'color-text-on-accent', 'color-success-solid', 4.5],
  ['danger-text on bg-surface', 'color-danger-text', 'color-bg-surface', 4.5],
  ['danger-text on danger-subtle', 'color-danger-text', 'color-danger-subtle', 4.5],
  ['text-on-accent on danger-solid', 'color-text-on-accent', 'color-danger-solid', 4.5],
  ['border-strong on bg-surface (input edge)', 'color-border-strong', 'color-bg-surface', 3],
  ['border-focus on bg-surface (focus ring)', 'color-border-focus', 'color-bg-surface', 3],
  ['accent-solid on bg-page (button edge)', 'color-accent-solid', 'color-bg-page', 3],
]

for (const [label, fg, bg, min] of pairs) {
  const fgHex = resolve(fg)
  const bgHex = resolve(bg)
  if (!fgHex || !bgHex) {
    console.log(`FAIL ${label}: missing token`)
    failed++
    continue
  }
  const ratio = wcagContrast(fgHex, bgHex)
  const ok = ratio >= min
  console.log(`${ok ? 'ok  ' : 'FAIL'} ${label}: ${ratio.toFixed(2)}:1 (min ${min})`)
  if (!ok) failed++
}

if (failed) {
  console.error(`\n${failed} color check(s) failed.`)
  process.exit(1)
}
console.log('\nAll color checks passed.')
