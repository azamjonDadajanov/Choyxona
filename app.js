const MENU = [
  { id: 'osh', name: 'Osh', desc: "Qo'y go'shti, guruch, sabzi va ziravorlar.", price: 45000 },
  { id: 'lagmon', name: 'Lagmon', desc: "Qo'lda cho'zilgan ugra, sabzavot va mol go'shti.", price: 38000 },
  { id: 'shashlik', name: 'Shashlik', desc: "Ko'mirda pishirilgan mol go'shti, piyoz bilan.", price: 25000 },
  { id: 'somsa', name: 'Somsa', desc: "Tandirda pishirilgan, go'sht va kartoshka.", price: 15000 },
  { id: 'manti', name: 'Manti', desc: "Bug'da pishirilgan, qaymoq va sous bilan.", price: 30000 },
  { id: 'shurpa', name: "Sho'rva", desc: "Qo'y go'shtidan tayyorlangan to'liq sho'rva.", price: 35000 },
  { id: 'choy', name: "Ko'k choy", desc: "Choynak ko'k choy, limon bilan.", price: 8000 },
  { id: 'non', name: 'Non', desc: "Tandir non, issiq.", price: 4000 },
]

const cart = new Map()

const menuEl = document.querySelector('#menu')
const listEl = document.querySelector('#cart-list')
const emptyEl = document.querySelector('#cart-empty')
const totalEl = document.querySelector('#cart-total')
const formEl = document.querySelector('#order-form')
const submitEl = document.querySelector('#submit')
const statusEl = document.querySelector('#status')

const fmt = (n) => `${n.toLocaleString('ru-RU')} so'm`

function renderMenu() {
  menuEl.innerHTML = ''
  for (const dish of MENU) {
    const card = document.createElement('article')
    card.className = 'dish'

    const name = document.createElement('h3')
    name.className = 'dish__name'
    name.textContent = dish.name

    const desc = document.createElement('p')
    desc.className = 'dish__desc'
    desc.textContent = dish.desc

    const footer = document.createElement('div')
    footer.className = 'dish__footer'

    const price = document.createElement('span')
    price.className = 'price'
    price.textContent = fmt(dish.price)

    const btn = document.createElement('button')
    btn.className = 'btn'
    btn.type = 'button'
    btn.textContent = "Qo'shish"
    btn.addEventListener('click', () => addToCart(dish.id))

    footer.append(price, btn)
    card.append(name, desc, footer)
    menuEl.append(card)
  }
}

function addToCart(id) {
  cart.set(id, (cart.get(id) || 0) + 1)
  renderCart()
}

function changeQty(id, delta) {
  const next = (cart.get(id) || 0) + delta
  if (next <= 0) cart.delete(id)
  else cart.set(id, next)
  renderCart()
}

function cartTotal() {
  let total = 0
  for (const [id, qty] of cart) {
    const dish = MENU.find((d) => d.id === id)
    total += dish.price * qty
  }
  return total
}

function renderCart() {
  listEl.innerHTML = ''
  for (const [id, qty] of cart) {
    const dish = MENU.find((d) => d.id === id)
    const li = document.createElement('li')
    li.className = 'cart__row'

    const label = document.createElement('span')
    label.textContent = dish.name

    const qtyBox = document.createElement('span')
    qtyBox.className = 'cart__qty'

    const minus = document.createElement('button')
    minus.type = 'button'
    minus.textContent = '−'
    minus.setAttribute('aria-label', `${dish.name} sonini kamaytirish`)
    minus.addEventListener('click', () => changeQty(id, -1))

    const count = document.createElement('span')
    count.textContent = String(qty)

    const plus = document.createElement('button')
    plus.type = 'button'
    plus.textContent = '+'
    plus.setAttribute('aria-label', `${dish.name} sonini oshirish`)
    plus.addEventListener('click', () => changeQty(id, 1))

    qtyBox.append(minus, count, plus)

    const sum = document.createElement('span')
    sum.className = 'price'
    sum.textContent = fmt(dish.price * qty)

    li.append(label, qtyBox, sum)
    listEl.append(li)
  }

  emptyEl.hidden = cart.size > 0
  totalEl.textContent = fmt(cartTotal())
  submitEl.disabled = cart.size === 0
}

function showStatus(type, text) {
  statusEl.hidden = false
  statusEl.className = `status status--${type}`
  statusEl.textContent = text
}

formEl.addEventListener('submit', async (event) => {
  event.preventDefault()
  if (cart.size === 0) return

  const name = formEl.name.value.trim()
  const phone = formEl.phone.value.trim()
  const note = formEl.note.value.trim()

  if (name.length < 2) return showStatus('error', 'Ismingizni kiriting.')
  if (!/^[+\d][\d\s()-]{6,}$/.test(phone)) {
    return showStatus('error', "Telefon raqamni to'g'ri kiriting.")
  }

  const items = [...cart].map(([id, qty]) => {
    const dish = MENU.find((d) => d.id === id)
    return { name: dish.name, qty, price: dish.price }
  })

  submitEl.disabled = true
  try {
    const res = await fetch('/api/order', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name, phone, note, items }),
    })
    const data = await res.json().catch(() => ({}))
    if (!res.ok) throw new Error(data.error || 'Server xatosi')

    cart.clear()
    renderCart()
    formEl.reset()
    showStatus('success', "Buyurtmangiz qabul qilindi. Tez orada siz bilan bog'lanamiz.")
  } catch (err) {
    showStatus('error', err.message || "Yuborishda xatolik. Qayta urinib ko'ring.")
    submitEl.disabled = cart.size === 0
  }
})

renderMenu()
renderCart()
