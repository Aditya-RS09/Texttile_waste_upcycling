// End-to-end against a REAL running backend (skipped unless LIVE_API is set):
//
//   cd backend && DATABASE_URL=sqlite:///./dev.db .venv/bin/uvicorn app.main:app --port 8000
//   cd mobile  && LIVE_API=http://127.0.0.1:8000 flutter test test/live_api_test.dart
//
// It drives the app's own ApiClient through the seller's whole job:
// log in -> upload a photo -> AI/rule-based draft -> publish -> see it in My listings,
// then (as a buyer, with plain HTTP) buy + pay for that lot, and finally the seller
// opens the order, sees the buyer's phone and marks it picked up.
@Tags(['live'])
library;

import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:reweave_seller/api/api_client.dart';

import 'helpers.dart';

void main() {
  final base = Platform.environment['LIVE_API'];

  test('seller journey against the live API', () async {
    final stopwatch = Stopwatch()..start();
    final api = ApiClient(baseUrl: base!);

    // 1. log in as the demo factory
    final login = await api.login('factory@reweave.in', '123456');
    api.token = login.token;
    expect(login.user.isSeller, isTrue);

    // 2-4. post a lot: upload -> describe -> publish (with the signed draft token)
    final photo = await api.uploadPhoto(tinyPng, 'scrap.png');
    final draft = await api.describe(photoUrl: photo.photoUrl, weightKg: 9.5, fibre: 'Denim', colour: 'Indigo');
    expect(draft.title, isNotEmpty);
    final lot = await api.publish({
      ...draft.raw,
      'photoUrl': photo.photoUrl,
      'swatch': photo.swatch,
      'aiDraftToken': draft.draftToken,
      'status': 'live',
    });
    stopwatch.stop();
    // ignore: avoid_print
    print('posted ${lot.code} "${lot.title}" (${draft.source} draft) in ${stopwatch.elapsedMilliseconds} ms of API time');
    expect((await api.myListings()).map((l) => l.id), contains(lot.id));

    // 5. a buyer buys and pays for it (the buyer side lives on the website; plain HTTP here)
    final buyer = await api.login('buyer@reweave.in', '123456');
    final buyerHeaders = {'Authorization': 'Bearer ${buyer.token}', 'Content-Type': 'application/json'};
    final placed = await http.post(Uri.parse('$base/api/orders'), headers: buyerHeaders,
        body: jsonEncode({'listingId': lot.id}));
    expect(placed.statusCode, 201, reason: placed.body);
    final orderId = (jsonDecode(placed.body)['order'] as Map)['id'] as int;
    final paid = await http.post(Uri.parse('$base/api/payments/simulate'), headers: buyerHeaders,
        body: jsonEncode({'orderId': orderId}));
    expect(paid.statusCode, 200, reason: paid.body);

    // 6. the seller sees the order, the buyer's phone, and marks it picked up
    final mine = await api.myOrders();
    expect(mine.map((o) => o.id), contains(orderId));
    final detail = await api.order(orderId);
    expect(detail.canMarkPickedUp, isTrue);
    expect(detail.buyerPhone, isNotNull); // revealed after payment
    final picked = await api.markPickedUp(orderId);
    expect(picked.status, 'picked_up');
    expect(picked.canMarkPickedUp, isFalse);
    // ignore: avoid_print
    print('${picked.code}: ${picked.events.map((e) => e.status).join(' -> ')} · buyer phone ${detail.buyerPhone}');
  }, skip: base == null ? 'set LIVE_API=http://127.0.0.1:8000 to run against a live backend' : false);
}
