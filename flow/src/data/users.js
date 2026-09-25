

export const DEMO_ACCOUNTS = [
  {
    id: 'u1',
    name: 'AT Garments',
    contactPerson: 'Ramesh Gupta',
    email: 'factory@reweave.in',
    password: '123456',
    role: 'seller',
    city: 'Tiruppur, Tamil Nadu',
    phone: '+91 98400 11223',
    businessType: 'Knitwear unit · 40 machines',
    gst: '33AACCG1234F1Z5',
    joinedOn: '2026-01-14',
    verified: true,
  },
  {
    id: 'u2',
    name: 'Kalaa Bags',
    contactPerson: 'Meera Nair',
    email: 'buyer@reweave.in',
    password: '123456',
    role: 'buyer',
    city: 'Bengaluru, Karnataka',
    phone: '+91 99000 77881',
    businessType: 'Tote bag maker',
    interests: ['cotton', 'canvas', 'denim', 'medium weight'],
    joinedOn: '2026-02-02',
    verified: true,
  },
]

/* Shown on the login page so you (and your examiner) can get in fast. */
export const DEMO_HINTS = [
  { label: 'Garment factory', email: 'factory@reweave.in', password: '123456' },
  { label: 'Buyer', email: 'buyer@reweave.in', password: '123456' },
]
