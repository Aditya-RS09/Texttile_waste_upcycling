/* ==========================================================================
   dashboard.js  —  NUMBERS SHOWN ON THE TWO DASHBOARDS
   --------------------------------------------------------------------------
   Everything here is fake data for the frontend demo. When the FastAPI
   backend is ready these become the response of:

       GET /api/seller/summary
       GET /api/buyer/summary

   The field names are already what those endpoints should return, so the
   pages will not need to change.
   ========================================================================== */

/* ---------- SELLER (the garment unit that uploads scrap) ---------- */
export const SELLER_SUMMARY = {
  wasteSavedKg: 486,          // kg diverted from landfill by this unit
  earnedRupees: 92450,        // total money received
  liveListings: 7,
  aiKeptPercent: 91,          // AI descriptions kept without editing

  pendingPayout: 8233,        // money on the way from Razorpay
  ordersToPack: 2,
  avgPricePerKg: 196,
  profileScore: 78,           // how complete the unit's profile is
}

/* last 6 months of fabric posted, in kg */
export const SELLER_CHART = [
  { label: 'Apr', value: 42 },
  { label: 'May', value: 58 },
  { label: 'Jun', value: 71 },
  { label: 'Jul', value: 64 },
  { label: 'Aug', value: 96 },
  { label: 'Sep', value: 118 },
]

/* ---------- BUYER (bag makers, toy makers, artisans) ---------- */
export const BUYER_SUMMARY = {
  fabricBoughtKg: 164,
  spentRupees: 31840,
  activeOrders: 3,
  savedLots: 12,

  avgSavingPercent: 62,       // vs buying new fabric
  co2SavedKg: 1240,           // rough estimate shown on the impact tile
  deliveredThisMonth: 4,
  matchAccuracy: 88,
}

/* what this buyer has bought each month, in kg */
export const BUYER_CHART = [
  { label: 'Apr', value: 12 },
  { label: 'May', value: 19 },
  { label: 'Jun', value: 26 },
  { label: 'Jul', value: 31 },
  { label: 'Aug', value: 28 },
  { label: 'Sep', value: 48 },
]

/* ---------- The small activity feed on the seller dashboard ---------- */
export const SELLER_ACTIVITY = [
  { icon: '💰', text: 'Payment received for ORD-2291', meta: 'Denim selvedge · ₹5,280', time: '2h ago', tone: 'ok' },
  { icon: '🚚', text: 'ORD-2287 picked up by delivery partner', meta: 'Cotton jersey trims', time: '5h ago', tone: '' },
  { icon: '🤖', text: 'AI description generated for L-1041', meta: 'Kept without editing', time: '1d ago', tone: '' },
  { icon: '👁', text: 'Silk borders listing crossed 400 views', meta: '96 buyers saved it', time: '2d ago', tone: '' },
  { icon: '⚠', text: 'ORD-2266 still awaiting payment', meta: 'Buyer: Rasa Jewels', time: '2d ago', tone: 'warn' },
]

/* ---------- The small activity feed on the buyer dashboard ---------- */
export const BUYER_ACTIVITY = [
  { icon: '📦', text: 'ORD-2280 is out for delivery', meta: 'Canvas panels · 31 kg', time: '3h ago', tone: '' },
  { icon: '✨', text: '4 new lots match "cotton canvas"', meta: 'From 2 units near Bengaluru', time: '6h ago', tone: 'ok' },
  { icon: '💳', text: 'Payment of ₹3,386 confirmed', meta: 'Razorpay · Netbanking', time: '1d ago', tone: 'ok' },
  { icon: '♡', text: 'Terracotta linen ends saved to your list', meta: '₹410/kg · Varanasi', time: '2d ago', tone: '' },
  { icon: '⭐', text: 'Gupta Garments restocked cotton poplin', meta: 'A unit you buy from often', time: '3d ago', tone: '' },
]
