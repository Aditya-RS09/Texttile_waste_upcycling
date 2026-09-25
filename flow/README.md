# Reweave — Frontend

**Textile Waste Upcycling Network for Small Garment Units** · Project ID `PRJ_53`
React.js frontend only. No backend, no database — all data is fake and lives in `src/data/`.

---

## Run it

```bash
cd reweave
npm install
npm run dev
```

Open **http://localhost:3000**

### Log in with

| Role | Email | Password |
|---|---|---|
| Garment unit (seller) | `factory@reweave.in` | `123456` |
| Buyer | `buyer@reweave.in` | `123456` |

Both are listed as click-to-fill chips at the bottom of the login form, so you never have to type them during a demo.

---

## What is built

Four screens, matching the four things you asked for:

| URL | Screen | Who sees it |
|---|---|---|
| `/login` | Login | everyone |
| `/signup` | Sign up (2 steps) | everyone |
| `/seller` | **Seller dashboard** — the unit that uploads scrap | `role: 'seller'` |
| `/buyer` | **Buyer dashboard** — bag/toy makers who purchase | `role: 'buyer'` |

A seller cannot open `/buyer` and a buyer cannot open `/seller` — `ProtectedRoute.jsx` bounces you back to your own dashboard.

---

## File-by-file

```
reweave/
├── index.html              loads the fonts + the empty <div id="root">
├── vite.config.js          dev server settings (port 3000)
├── package.json            dependencies + the npm scripts
│
└── src/
    ├── main.jsx            ENTRY POINT. Wraps the app in BrowserRouter + AuthProvider
    ├── App.jsx             THE ROUTE MAP. Which URL shows which page
    │
    ├── styles/
    │   └── global.css      ALL the styling, in 9 numbered sections
    │
    ├── context/
    │   └── AuthContext.jsx WHO IS LOGGED IN — login(), signup(), logout()
    │
    ├── data/               ← everything fake lives here. Delete when the API is ready
    │   ├── users.js        the 2 demo accounts
    │   ├── listings.js     10 fabric lots (the shape the AI module returns)
    │   ├── orders.js       6 orders + their status/payment labels
    │   └── dashboard.js    the KPI numbers, chart data, activity feeds
    │
    ├── components/         ← small reusable pieces, used by BOTH dashboards
    │   ├── GlassButton.jsx     ★ the Apple "liquid glass" button
    │   ├── DashboardLayout.jsx the sidebar + topbar frame
    │   ├── ProtectedRoute.jsx  the login/role guard
    │   ├── StatCard.jsx        one KPI tile
    │   ├── ListingCard.jsx     one fabric lot as a card
    │   ├── BarChart.jsx        a chart made of plain divs (no library)
    │   └── Badge.jsx           a small coloured pill
    │
    └── pages/
        ├── Login.jsx
        ├── Signup.jsx
        ├── SellerDashboard.jsx
        └── BuyerDashboard.jsx
```

**Read them in this order the first time:** `main.jsx` → `App.jsx` → `AuthContext.jsx` → `Login.jsx` → `DashboardLayout.jsx` → `SellerDashboard.jsx`.

---

## The Liquid Glass buttons

Apple's "Liquid Glass" is four layers stacked. All four are in `global.css` section 5, and each is one line of the `box-shadow` / `background`:

1. **Blur** — `backdrop-filter: blur(16px) saturate(180%)` blurs whatever is behind the button.
2. **Body** — a white top-to-bottom gradient = the thickness of the glass.
3. **Specular** — `inset 0 1px 0 rgba(255,255,255,.55)`, a bright 1px line on the *top* edge. This single line is what actually sells the effect.
4. **Lift** — a soft outer shadow so the glass floats.

The **liquid** part is in `GlassButton.jsx`: on `mousemove` it writes the cursor position into two CSS variables `--gx` / `--gy`, and `.glass::after` paints a soft highlight at that spot. So the shine follows your cursor.

```jsx
<GlassButton variant="primary" size="lg" block>Log in</GlassButton>
<GlassButton variant="light" size="sm">Export</GlassButton>
<GlassButton variant="clear">Cancel</GlassButton>
<GlassButton variant="dark">Withdraw</GlassButton>
```

> **Glass only looks like glass when something colourful is behind it.** That is why the auth screens and the dashboard hero cards use `.mesh` — a dark panel with three big blurred colour blobs drifting slowly behind everything.

---

## Design system (global.css)

| | |
|---|---|
| Background (dark) | `--ink #17120F` |
| Background (app) | `--paper #F4F0EA` |
| Accent | `--red #C0362B` → `--red-dark #8E241C` |
| Headings | Archivo 700/800, tight `-0.03em` tracking |
| Body | Inter |
| Signature detail | `.eyebrow` — a 34px red dash + tracked uppercase micro-label |

Change a value in section 1 (`:root`) and the whole app changes.

---

## Connecting the FastAPI backend later

Only **two files** need to change. Nothing else in the app knows the data is fake.

**1. `src/context/AuthContext.jsx`** — replace the bodies of `login()` and `signup()`:

```js
// before
const found = DEMO_ACCOUNTS.find(a => a.email === email)

// after
const { data } = await axios.post('/api/auth/login', { email, password })
persist(data.user)   // and store data.token
```

**2. The dashboards** — swap the `import` from `../data/...` for a `useEffect` fetch:

```js
const [summary, setSummary] = useState(null)
useEffect(() => {
  axios.get('/api/seller/summary').then(r => setSummary(r.data))
}, [])
```

The field names in `src/data/dashboard.js` are already what those endpoints should return.

For real photos, in `ListingCard.jsx` replace the coloured `swatch` div with:

```jsx
<img src={listing.photoUrl} alt={listing.title} className="listing-thumb" />
```

---

## Notes

- Sidebar items marked **soon** (Post scrap, My listings, Orders, Earnings, Impact, Browse fabric, Saved lots, Payments) are intentionally not built — this build covers the four screens that were asked for. They are shown greyed out so the navigation still reads as a complete product.
- Login state is kept in `localStorage` under the key `reweave_user`. Clear it in DevTools → Application → Local Storage to log out manually.
- Responsive: the sidebar collapses to icons under 1000px, and everything stacks to one column under 660px.
