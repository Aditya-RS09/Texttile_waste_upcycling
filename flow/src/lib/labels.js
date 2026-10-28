/* ==========================================================================
   labels.js  —  STATUS VALUES FROM THE API -> WORDS + BADGE COLOUR
   --------------------------------------------------------------------------
   The enum values are the API's (backend/app/models/enums.py). Every badge
   pairs the colour with a word, so status never relies on colour alone.
   ========================================================================== */

export const ORDER_STATUS = {
  placed:     { text: 'Awaiting payment', tone: 'warn' },
  paid:       { text: 'Paid',             tone: 'ok'   },
  picked_up:  { text: 'Picked up',        tone: ''     },
  in_transit: { text: 'In transit',       tone: ''     },
  delivered:  { text: 'Delivered',        tone: 'ok'   },
  cancelled:  { text: 'Cancelled',        tone: 'bad'  },
  refunded:   { text: 'Refunded',         tone: 'bad'  },
}

export const PAYMENT_STATUS = {
  pending:  { text: 'Pending',  tone: 'warn' },
  paid:     { text: 'Paid',     tone: 'ok'   },
  failed:   { text: 'Failed',   tone: 'bad'  },
  refunded: { text: 'Refunded', tone: 'bad'  },
}

export const PAYOUT_STATUS = {
  pending: { text: 'Not yet withdrawn', tone: 'warn' },
  settled: { text: 'Withdrawn',         tone: 'ok'   },
}

export const LISTING_STATUS = {
  draft:     { text: 'Draft',     tone: ''     },
  live:      { text: 'Live',      tone: 'ok'   },
  reserved:  { text: 'Reserved',  tone: 'warn' },
  sold:      { text: 'Sold',      tone: 'dark' },
  withdrawn: { text: 'Withdrawn', tone: 'bad'  },
}

// what the buttons say for each order move (PATCH /orders/{id}/status)
export const ORDER_ACTION = {
  cancelled:  { label: 'Cancel order',   confirm: 'Cancel this order? The lot goes back on sale.', variant: 'light' },
  picked_up:  { label: 'Mark picked up', confirm: 'Confirm the delivery partner has collected this lot?', variant: 'primary' },
  in_transit: { label: 'Mark in transit', confirm: 'Mark this order as on its way to the buyer?', variant: 'primary' },
  delivered:  { label: 'Mark delivered', confirm: 'Mark as delivered? This records the impact and releases the payout.', variant: 'primary' },
  refunded:   { label: 'Refund buyer',   confirm: 'Refund the full amount to the buyer? This cannot be undone.', variant: 'dark' },
}

// one lookup that never crashes on an unknown value
export function label(map, value) {
  return map[value] ?? { text: String(value ?? '').replace(/_/g, ' '), tone: '' }
}

// the fibres the pricing rules know (backend/app/services/pricing.py); "Other" is priced generically
export const FIBRES = ['Cotton', 'Cotton jersey', 'Denim', 'Poly-cotton', 'Linen', 'Silk blend', 'Nylon', 'Polyester', 'Other']
export const WEIGHT_CLASSES = ['Light', 'Medium', 'Heavy']
export const GRADES = ['A', 'B', 'C']
export const GRADE_HINT = { A: 'uniform, no defects', B: 'clean, usable', C: 'mixed or marked' }
