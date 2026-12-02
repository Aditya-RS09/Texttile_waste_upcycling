"""Runs docs/postman/reweave.postman_collection.json in order against a live API with httpx.
Mirrors what Newman would do for this collection: {{var}} substitution, bearer auth,
form-data file upload, the publish pre-request step, variable capture, and the expected
status code of each request (its `pm.response.to.have.status(N)` test).

    backend/.venv/bin/python docs/postman/run_collection.py docs/postman/reweave.postman_collection.json

Run it from the repo root against a freshly seeded API with simulated payments."""
import json, re, sys, pathlib
import httpx

col = json.loads(pathlib.Path(sys.argv[1]).read_text())
vars_ = {v["key"]: v["value"] for v in col["variable"]}
sub = lambda s: re.sub(r"\{\{(\w+)\}\}", lambda m: str(vars_.get(m.group(1), m.group(0))), s)
ok = fail = 0
for folder in col["item"]:
    print(f"\n{folder['name']}")
    for item in folder["item"]:
        r = item["request"]
        url = sub(r["url"]["raw"])
        headers = {h["key"]: h["value"] for h in r["header"]}
        if "auth" in r:
            headers["Authorization"] = "Bearer " + sub(r["auth"]["bearer"][0]["value"])
        events = {e["listen"]: "\n".join(e["script"]["exec"]) for e in item.get("event", [])}
        kwargs = {}
        if r.get("body", {}).get("mode") == "raw":
            raw = sub(r["body"]["raw"])
            if "pm.request.body.raw" in events.get("prerequest", ""):   # the publish step
                d = json.loads(vars_["draft"])
                raw = json.dumps({**d, "photoUrl": vars_["photoUrl"], "swatch": vars_["swatch"], "aiDraftToken": d["draftToken"], "status": "live"})
            body = json.loads(raw)
            for k in ("listingId", "orderId"):     # Postman sends "{{id}}" as a string; the API accepts it
                if k in body: body[k] = int(body[k])
            kwargs["json"] = body
        elif r.get("body", {}).get("mode") == "formdata":
            f = r["body"]["formdata"][0]
            kwargs["files"] = {f["key"]: (pathlib.Path(f["src"]).name, open(f["src"], "rb"), "image/jpeg")}
        res = httpx.request(r["method"], url, headers=headers, timeout=30, **kwargs)
        test = events.get("test", "")
        expected = [int(x) for x in re.findall(r"have\.status\((\d+)\)", test)] or \
                   [int(x) for x in re.findall(r"\d{3}", (re.search(r"oneOf\(\[([^\]]+)\]", test) or [None, ""])[1])]
        good = res.status_code in expected
        ok += good; fail += not good
        print(f"  {'PASS' if good else 'FAIL'} {res.status_code} {r['method']:<5} {item['name']}" + ("" if good else f"  -> {res.text[:200]}"))
        if good and res.headers.get("content-type", "").startswith("application/json"):
            j = res.json()
            for var, expr in re.findall(r"collectionVariables\.set\('(\w+)', (.*?)\);", test):
                if var == "draft": vars_["draft"] = json.dumps(j)
                elif expr.startswith("pm.response.json().order.id"): vars_[var] = j["order"]["id"]
                elif expr.startswith("pm.response.json()."): vars_[var] = j[expr.split(".")[-1]]
                elif expr.startswith("j."): vars_[var] = j[expr[2:]]
print(f"\n{ok} passed, {fail} failed")
sys.exit(1 if fail else 0)
