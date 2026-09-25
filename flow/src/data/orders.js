/* ==========================================================================
   orders.js  —  FAKE ORDERS  (Modules 4 & 5: Orders + Payments)
   --------------------------------------------------------------------------
   One object = one purchase. The SAME order appears on both dashboards:
     - the factory sees it under "Orders received"
     - the buyer sees it under "My orders"

   status flow:  placed -> paid -> picked_up -> in_transit -> delivered
                 (or 'cancelled' / 'refunded')
   payment:      Razorpay test mode — 'paid' | 'pending' | 'failed' | 'refunded'
   ========================================================================== */

export const ORDERS = [
  {
    id: 'ORD-2291',
    listingId: 'L-1038',
    listingTitle: 'Denim selvedge strips',
    swatch: '#3B4E77',
    weightKg: 22.0,
    pricePerKg: 240,
    amount: 5280,
    platformFee: 264,
    payout: 5016,
    buyer: { name: 'Kalaa Bags', city: 'Bengaluru' },
    factory: { name: 'Gupta Garments', city: 'Tiruppur' },
    status: 'delivered',
    payment: 'paid',
    method: 'UPI',
    razorpayId: 'pay_Qk8xR2mNvT41Za',
    placedOn: '2026-08-26',
    deliveredOn: '2026-08-30',
  },
  {
    id: 'ORD-2287',
    listingId: 'L-1035',
    listingTitle: 'Cotton jersey trims',
    swatch: '#D9A5B3',
    weightKg: 8.4,
    pricePerKg: 160,
    amount: 1344,
    platformFee: 67,
    payout: 1277,
    buyer: { name: 'Tiny Threads Toys', city: 'Pune' },
    factory: { name: 'Gupta Garments', city: 'Tiruppur' },
    status: 'in_transit',
    payment: 'paid',
    method: 'Card',
    razorpayId: 'pay_QjR4LpWq09Bd7X',
    placedOn: '2026-08-29',
    deliveredOn: null,
  },
  {
    id: 'ORD-2280',
    listingId: 'L-1029',
    listingTitle: 'Canvas panel rejects',
    swatch: '#E8DCC8',
    weightKg: 31.0,
    pricePerKg: 210,
    amount: 6510,
    platformFee: 326,
    payout: 6184,
    buyer: { name: 'Kalaa Bags', city: 'Bengaluru' },
    factory: { name: 'Shakti Textiles', city: 'Ludhiana' },
    status: 'picked_up',
    payment: 'paid',
    method: 'UPI',
    razorpayId: 'pay_QhM2Yn7cVs30Kq',
    placedOn: '2026-08-30',
    deliveredOn: null,
  },
  {
    id: 'ORD-2274',
    listingId: 'L-1012',
    listingTitle: 'Mustard twill off-cuts',
    swatch: '#D4A72C',
    weightKg: 18.3,
    pricePerKg: 185,
    amount: 3386,
    platformFee: 169,
    payout: 3217,
    buyer: { name: 'Kalaa Bags', city: 'Bengaluru' },
    factory: { name: 'Nova Apparels', city: 'Surat' },
    status: 'paid',
    payment: 'paid',
    method: 'Netbanking',
    razorpayId: 'pay_QgF9Bt1zXe62Lm',
    placedOn: '2026-09-01',
    deliveredOn: null,
  },
  {
    id: 'ORD-2266',
    listingId: 'L-1024',
    listingTitle: 'Silk blend saree borders',
    swatch: '#8B2E3C',
    weightKg: 4.2,
    pricePerKg: 620,
    amount: 2604,
    platformFee: 130,
    payout: 2474,
    buyer: { name: 'Rasa Jewels', city: 'Jaipur' },
    factory: { name: 'Anand Silks', city: 'Varanasi' },
    status: 'placed',
    payment: 'pending',
    method: '—',
    razorpayId: null,
    placedOn: '2026-09-02',
    deliveredOn: null,
  },
  {
    id: 'ORD-2259',
    listingId: 'L-1003',
    listingTitle: 'Terracotta linen ends',
    swatch: '#C97B5A',
    weightKg: 9.9,
    pricePerKg: 410,
    amount: 4059,
    platformFee: 203,
    payout: 3856,
    buyer: { name: 'Kalaa Bags', city: 'Bengaluru' },
    factory: { name: 'Anand Silks', city: 'Varanasi' },
    status: 'delivered',
    payment: 'paid',
    method: 'UPI',
    razorpayId: 'pay_QeD7Ha4jRp58Wv',
    placedOn: '2026-08-12',
    deliveredOn: '2026-08-17',
  },
]

/* Turns 'in_transit' into something a human can read, plus the badge colour. */
export const STATUS_LABELS = {
  placed:    { text: 'Awaiting payment', tone: 'warn' },
  paid:      { text: 'Paid',             tone: 'ok'   },
  picked_up: { text: 'Picked up',        tone: ''     },
  in_transit:{ text: 'In transit',       tone: ''     },
  delivered: { text: 'Delivered',        tone: 'ok'   },
  cancelled: { text: 'Cancelled',        tone: 'bad'  },
  refunded:  { text: 'Refunded',         tone: 'bad'  },
}

export const PAYMENT_LABELS = {
  paid:     { text: 'Paid',     tone: 'ok'   },
  pending:  { text: 'Pending',  tone: 'warn' },
  failed:   { text: 'Failed',   tone: 'bad'  },
  refunded: { text: 'Refunded', tone: 'bad'  },
}

// orders where I am the seller
export function ordersForFactory(factoryName) {
  return ORDERS.filter((o) => o.factory.name === factoryName)
}

// orders where I am the buyer
export function ordersForBuyer(buyerName) {
  return ORDERS.filter((o) => o.buyer.name === buyerName)
}
