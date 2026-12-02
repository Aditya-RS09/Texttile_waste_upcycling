"""Writes docs/postman/reweave.postman_collection.json (Postman v2.1).

    python3 docs/postman/make_collection.py docs/postman/reweave.postman_collection.json
"""
import json, pathlib, sys

out = pathlib.Path(sys.argv[1])

def req(name, method, path, token=None, body=None, tests=(), form=None, desc=None, query=None):
    r = {"method": method, "header": [], "url": {"raw": "{{baseUrl}}/api" + path, "host": ["{{baseUrl}}"],
         "path": ["api"] + [p for p in path.split("?")[0].split("/") if p]}}
    if query:
        r["url"]["query"] = [{"key": k, "value": v} for k, v in query]
        r["url"]["raw"] += "?" + "&".join(f"{k}={v}" for k, v in query)
    if token:
        r["auth"] = {"type": "bearer", "bearer": [{"key": "token", "value": "{{" + token + "}}", "type": "string"}]}
    if body is not None:
        r["header"].append({"key": "Content-Type", "value": "application/json"})
        r["body"] = {"mode": "raw", "raw": json.dumps(body, indent=2), "options": {"raw": {"language": "json"}}}
    if form:
        r["body"] = {"mode": "formdata", "formdata": form}
    if desc:
        r["description"] = desc
    item = {"name": name, "request": r}
    if tests:
        item["event"] = [{"listen": "test", "script": {"type": "text/javascript", "exec": list(tests)}}]
    return item

def status(code):
    return f"pm.test('status {code}', () => pm.response.to.have.status({code}));"

def login(name, email, var):
    return req(name, "POST", "/auth/login", body={"email": email, "password": "123456"}, tests=[
        status(200), f"pm.collectionVariables.set('{var}', pm.response.json().token);"])

collection = {
    "info": {
        "name": "Reweave (PRJ_53) API",
        "description": "The whole Reweave journey against a running API, in order: log in -> post a lot from a photo "
                       "-> buy it -> a TAMPERED payment signature is rejected and the order stays unpaid -> pay -> "
                       "pick up, transit, deliver -> impact + dashboards.\n\nRun it against a freshly seeded API with "
                       "simulated payments (no Razorpay keys):\n  python -m scripts.seed --reset\n\nThe upload step reads "
                       "docs/postman/sample-scrap.jpg; in Postman pick any JPG if the path doesn't resolve. "
                       "Newman: npx newman run docs/postman/reweave.postman_collection.json --working-dir .",
        "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
    },
    "variable": [{"key": "baseUrl", "value": "http://localhost:8000"}]
               + [{"key": k, "value": ""} for k in ("sellerToken", "buyerToken", "secondBuyerToken", "adminToken", "photoUrl", "swatch",
                                                      "draftToken", "draft", "listingId", "orderId")],
    "item": [
        {"name": "0 · Health and public numbers", "item": [
            req("Health", "GET", "/health", tests=[status(200), "pm.test('db ok', () => pm.expect(pm.response.json().db).to.eql('ok'));"]),
            req("Public stats (login page)", "GET", "/public/stats", tests=[status(200), "pm.test('has live listings', () => pm.expect(pm.response.json().liveListings).to.be.a('number'));"]),
        ]},
        {"name": "1 · Log in (all demo accounts use 123456)", "item": [
            login("Seller login", "factory@reweave.in", "sellerToken"),
            login("Buyer login", "buyer@reweave.in", "buyerToken"),
            login("Second buyer login", "tinythreads@reweave.in", "secondBuyerToken"),
            login("Admin login", "admin@reweave.in", "adminToken"),
            req("Wrong password is refused", "POST", "/auth/login", body={"email": "factory@reweave.in", "password": "nope123"}, tests=[status(401)]),
            req("Me (seller)", "GET", "/auth/me", token="sellerToken", tests=[status(200), "pm.test('is a seller', () => pm.expect(pm.response.json().role).to.eql('seller'));"]),
        ]},
        {"name": "2 · Seller posts a lot (one photo -> AI draft -> publish)", "item": [
            req("Upload photo", "POST", "/uploads/photo", token="sellerToken",
                form=[{"key": "file", "type": "file", "src": "docs/postman/sample-scrap.jpg"}],
                tests=[status(201), "const j = pm.response.json(); pm.collectionVariables.set('photoUrl', j.photoUrl); pm.collectionVariables.set('swatch', j.swatch);"]),
            req("AI draft (or the rule-based one without a key)", "POST", "/ai/describe", token="sellerToken",
                body={"photoUrl": "{{photoUrl}}", "weightKg": 9.5, "fibre": "Denim", "colour": "indigo"},
                tests=[status(200), "const d = pm.response.json(); pm.test('priced draft', () => pm.expect(d.pricePerKg).to.be.above(0));",
                       "pm.collectionVariables.set('draft', JSON.stringify(d));"]),
            {**req("Publish the lot", "POST", "/listings", token="sellerToken", body="{{publishBody}}",
                   tests=[status(201), "pm.collectionVariables.set('listingId', pm.response.json().id);",
                          "pm.test('live', () => pm.expect(pm.response.json().status).to.eql('live'));"]),
             "event": [
                 {"listen": "prerequest", "script": {"type": "text/javascript", "exec": [
                     "// the edited draft + the photo + the signed draft token (records whether the AI text was kept)",
                     "const d = JSON.parse(pm.collectionVariables.get('draft'));",
                     "const body = { ...d, photoUrl: pm.collectionVariables.get('photoUrl'), swatch: pm.collectionVariables.get('swatch'), aiDraftToken: d.draftToken, status: 'live' };",
                     "pm.request.body.raw = JSON.stringify(body);"]}},
                 {"listen": "test", "script": {"type": "text/javascript", "exec": [
                     status(201), "pm.collectionVariables.set('listingId', pm.response.json().id);",
                     "pm.test('live', () => pm.expect(pm.response.json().status).to.eql('live'));"]}},
             ]},
            req("My listings", "GET", "/listings/mine", token="sellerToken", tests=[status(200)]),
        ]},
        {"name": "3 · Buyer finds and buys it", "item": [
            req("Browse (denim, cheapest first)", "GET", "/listings", token="buyerToken", query=[("q", "denim"), ("sort", "price_asc")], tests=[status(200)]),
            req("Matched for me", "GET", "/listings/matched", token="buyerToken", tests=[status(200)]),
            req("Place order (reserves the lot for 15 min)", "POST", "/orders", token="buyerToken", body={"listingId": "{{listingId}}"},
                tests=[status(201), "pm.collectionVariables.set('orderId', pm.response.json().order.id);",
                       "pm.test('amount computed by the server', () => pm.expect(pm.response.json().amountPaise).to.be.above(0));"]),
            req("Another buyer can't take a held lot (409)", "POST", "/orders", token="secondBuyerToken", body={"listingId": "{{listingId}}"}, tests=[status(409)],
                desc="No double-selling: the lot is reserved for the first buyer for 15 minutes."),
            req("TAMPERED payment signature is rejected (400)", "POST", "/payments/verify", token="buyerToken",
                body={"razorpay_order_id": "order_fake", "razorpay_payment_id": "pay_fake", "razorpay_signature": "0" * 64}, tests=[status(400)],
                desc="PPT KPI '0 false PAID incl. tampered callback'. With Razorpay keys the signature check answers 400; in simulated mode verify is refused outright."),
            req("…and the order is still unpaid", "GET", "/orders/{{orderId}}", token="buyerToken",
                tests=[status(200), "pm.test('still placed', () => pm.expect(pm.response.json().status).to.eql('placed'));"]),
            req("Pay (simulated mode)", "POST", "/payments/simulate", token="buyerToken", body={"orderId": "{{orderId}}", "outcome": "success"},
                tests=[status(200), "pm.test('paid', () => pm.expect(pm.response.json().payment).to.eql('paid'));"]),
        ]},
        {"name": "4 · Fulfilment (seller -> simulated delivery partner)", "item": [
            req("Seller: picked up", "PATCH", "/orders/{{orderId}}/status", token="sellerToken", body={"status": "picked_up"}, tests=[status(200)]),
            req("Nobody can skip ahead to delivered (409)", "PATCH", "/orders/{{orderId}}/status", token="buyerToken", body={"status": "delivered"}, tests=[status(409)],
                desc="The state machine only allows picked_up -> in_transit -> delivered (services/order_rules.py)."),
            req("Admin: in transit", "PATCH", "/orders/{{orderId}}/status", token="adminToken", body={"status": "in_transit"}, tests=[status(200)]),
            req("Admin: delivered (writes the impact record)", "PATCH", "/orders/{{orderId}}/status", token="adminToken", body={"status": "delivered"},
                tests=[status(200), "pm.test('timeline ends delivered', () => pm.expect(pm.response.json().events.slice(-1)[0].status).to.eql('delivered'));"]),
        ]},
        {"name": "5 · Money, impact and dashboards", "item": [
            req("Seller summary", "GET", "/seller/summary", token="sellerToken", tests=[status(200), "pm.test('withdrawable > 0', () => pm.expect(pm.response.json().withdrawablePayout).to.be.above(0));"]),
            req("Seller withdraw (simulated settlement)", "POST", "/seller/withdraw", token="sellerToken", tests=[status(200)]),
            req("Seller CSV report", "GET", "/seller/report.csv", token="sellerToken", tests=[status(200), "pm.test('csv', () => pm.expect(pm.response.headers.get('Content-Type')).to.include('text/csv'));"]),
            req("Impact (seller)", "GET", "/impact", token="sellerToken", tests=[status(200), "pm.test('has records', () => pm.expect(pm.response.json().deliveredOrders).to.be.above(0));"]),
            req("Buyer summary", "GET", "/buyer/summary", token="buyerToken", tests=[status(200)]),
            req("Notifications (buyer)", "GET", "/notifications", token="buyerToken", tests=[status(200)]),
            req("Admin: units to verify", "GET", "/admin/units", token="adminToken", tests=[status(200)]),
        ]},
    ],
}
out.write_text(json.dumps(collection, indent=2, ensure_ascii=False) + "\n")
print("wrote", out)
