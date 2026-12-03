import assert from 'node:assert/strict'
import test from 'node:test'
import {
  CART_STORAGE_KEY,
  addToCart,
  changeQuantity,
  formatPrice,
  getItemSubtotal,
  getTotalPrice,
  getTotalQuantity,
  loadCart,
  removeFromCart,
  saveCart,
  toOrderItems,
} from '../src/utils/cart.js'

function createMemoryStorage() {
  const store = new Map()
  return {
    getItem: (key) => (store.has(key) ? store.get(key) : null),
    setItem: (key, value) => store.set(key, String(value)),
    removeItem: (key) => store.delete(key),
  }
}

const book = { id: 1, title: 'Sach A', author: 'TG', price: 50000, stock: 3 }

test('addToCart: them moi tra ve status added', () => {
  const r = addToCart([], book)
  assert.equal(r.status, 'added')
  assert.equal(r.cart.length, 1)
  assert.equal(r.cart[0].quantity, 1)
})

test('addToCart: them lai cung sach tra ve increased', () => {
  const first = addToCart([], book)
  const r = addToCart(first.cart, book)
  assert.equal(r.status, 'increased')
  assert.equal(r.cart[0].quantity, 2)
})

test('addToCart: dat ton kho tra ve max_reached va khong tang', () => {
  let cart = []
  for (let i = 0; i < 3; i++) cart = addToCart(cart, book).cart
  const r = addToCart(cart, book)
  assert.equal(r.status, 'max_reached')
  assert.equal(r.cart[0].quantity, 3)
})

test('addToCart: het hang tra ve out_of_stock', () => {
  const r = addToCart([], { ...book, stock: 0 })
  assert.equal(r.status, 'out_of_stock')
  assert.equal(r.cart.length, 0)
})

test('addToCart: du lieu khong hop le tra ve invalid', () => {
  assert.equal(addToCart([], { id: 'x', price: 1 }).status, 'invalid')
  assert.equal(addToCart([], { id: 1, price: -5 }).status, 'invalid')
})

test('changeQuantity: khong nho hon 1 va khong vuot ton kho', () => {
  const cart = [{ book_id: 1, title: 'A', author: '', price: 10, stock: 3, quantity: 1 }]
  assert.equal(changeQuantity(cart, 1, -1)[0].quantity, 1)
  assert.equal(changeQuantity(cart, 1, 1)[0].quantity, 2)
  const full = [{ ...cart[0], quantity: 3 }]
  assert.equal(changeQuantity(full, 1, 1)[0].quantity, 3)
})

test('removeFromCart: xoa dung dong', () => {
  const cart = [
    { book_id: 1, title: 'A', author: '', price: 10, stock: null, quantity: 1 },
    { book_id: 2, title: 'B', author: '', price: 20, stock: null, quantity: 1 },
  ]
  const r = removeFromCart(cart, 1)
  assert.equal(r.length, 1)
  assert.equal(r[0].book_id, 2)
})

test('tong tien, tong so luong, thanh tien', () => {
  const cart = [
    { book_id: 1, title: 'A', author: '', price: 55000, stock: null, quantity: 2 },
    { book_id: 2, title: 'B', author: '', price: 79000, stock: null, quantity: 1 },
  ]
  assert.equal(getItemSubtotal(cart[0]), 110000)
  assert.equal(getTotalQuantity(cart), 3)
  assert.equal(getTotalPrice(cart), 189000)
  assert.equal(getTotalPrice([]), 0)
})

test('formatPrice: dinh dang tien Viet', () => {
  assert.match(formatPrice(55000), /^55[.,\s\u00a0]000đ$/)
})

test('toOrderItems: chi co book_id va quantity', () => {
  const cart = [{ book_id: 1, title: 'A', author: '', price: 10, stock: 5, quantity: 2 }]
  assert.deepEqual(toOrderItems(cart), [{ book_id: 1, quantity: 2 }])
})

test('loadCart: du lieu hong tra ve gio rong', () => {
  globalThis.localStorage = createMemoryStorage()
  localStorage.setItem(CART_STORAGE_KEY, 'day-khong-phai-json')
  assert.deepEqual(loadCart(), [])
  localStorage.setItem(CART_STORAGE_KEY, '{"a":1}')
  assert.deepEqual(loadCart(), [])
})

test('loadCart: bo dong loi, dong trung va gioi han quantity theo stock', () => {
  globalThis.localStorage = createMemoryStorage()
  const data = [
    { book_id: 1, title: 'A', author: 'x', price: 10, stock: 2, quantity: 9 },
    { book_id: 1, title: 'A', author: 'x', price: 10, stock: 2, quantity: 1 },
    { book_id: 2, title: '', author: 'x', price: 10, stock: 2, quantity: 1 },
    { book_id: 3, title: 'C', author: 'x', price: 10, stock: 0, quantity: 1 },
  ]
  localStorage.setItem(CART_STORAGE_KEY, JSON.stringify(data))
  const cart = loadCart()
  assert.equal(cart.length, 1)
  assert.equal(cart[0].quantity, 2)
})

test('saveCart: gio rong thi xoa key', () => {
  globalThis.localStorage = createMemoryStorage()
  saveCart([{ book_id: 1, title: 'A', author: '', price: 10, stock: null, quantity: 1 }])
  assert.ok(localStorage.getItem(CART_STORAGE_KEY))
  saveCart([])
  assert.equal(localStorage.getItem(CART_STORAGE_KEY), null)
})
