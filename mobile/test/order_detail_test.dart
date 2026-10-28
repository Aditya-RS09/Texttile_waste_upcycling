import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:reweave_seller/screens/order_detail_screen.dart';

import 'helpers.dart';

Map<String, dynamic> orderJson({
  required String status,
  List<String> actions = const [],
  String? phone,
}) => {
  'id': 7,
  'code': 'ORD-2292',
  'listingTitle': 'Cotton poplin off-cuts',
  'status': status,
  'payment': 'paid',
  'amount': 2437.5,
  'payout': 2315.62,
  'weightKg': 12.5,
  'buyer': {'id': 5, 'name': 'Kalaa Bags', 'city': 'Bengaluru', 'phone': phone},
  'placedOn': '2026-10-28',
  'allowedActions': actions,
  'events': [
    {'status': 'placed', 'note': 'Order placed', 'at': '2026-10-28T09:00:00Z'},
    {
      'status': 'paid',
      'note': 'Payment received (UPI)',
      'at': '2026-10-28T09:05:00Z',
    },
    if (status == 'picked_up')
      {
        'status': 'picked_up',
        'note': 'Picked up from the factory',
        'at': '2026-10-28T11:00:00Z',
      },
  ],
};

void main() {
  testWidgets('seller marks a paid order picked up', (tester) async {
    useTallScreen(tester);
    String? patchBody;
    final api = apiWith((req) async {
      if (req.method == 'PATCH') {
        patchBody = req.body;
        return jsonResponse(
          orderJson(status: 'picked_up', phone: '+91 99000 77881'),
        );
      }
      return jsonResponse(
        orderJson(
          status: 'paid',
          actions: ['picked_up'],
          phone: '+91 99000 77881',
        ),
      );
    });
    await tester.pumpWidget(
      harness(api: api, child: const OrderDetailScreen(orderId: 7)),
    );
    await tester.pumpAndSettle();

    expect(find.text('ORD-2292'), findsOneWidget);
    expect(find.text('₹2,315.62'), findsOneWidget); // payout, Indian format
    expect(
      find.text('+91 99000 77881'),
      findsOneWidget,
    ); // revealed after payment
    expect(find.text('Payment received (UPI)'), findsOneWidget);

    await tester.tap(find.text('Mark picked up'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Yes, picked up'));
    await tester.pumpAndSettle();

    expect(jsonDecode(patchBody!), {'status': 'picked_up'});
    expect(find.text('Mark picked up'), findsNothing); // no longer allowed
    expect(
      find.text('Marked picked up. The buyer has been told.'),
      findsOneWidget,
    );
    expect(find.text('Picked up from the factory'), findsOneWidget);
  });

  testWidgets('no button and no phone before the buyer pays', (tester) async {
    final api = apiWith((_) async => jsonResponse(orderJson(status: 'placed')));
    await tester.pumpWidget(
      harness(api: api, child: const OrderDetailScreen(orderId: 7)),
    );
    await tester.pumpAndSettle();
    expect(find.text('Mark picked up'), findsNothing);
    expect(
      find.text('Contact details appear once the buyer has paid.'),
      findsOneWidget,
    );
  });

  testWidgets('cancelling the confirmation changes nothing', (tester) async {
    useTallScreen(tester);
    var patches = 0;
    final api = apiWith((req) async {
      if (req.method == 'PATCH') patches++;
      return jsonResponse(orderJson(status: 'paid', actions: ['picked_up']));
    });
    await tester.pumpWidget(
      harness(api: api, child: const OrderDetailScreen(orderId: 7)),
    );
    await tester.pumpAndSettle();
    await tester.tap(find.text('Mark picked up'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Not yet'));
    await tester.pumpAndSettle();
    expect(patches, 0);
    expect(find.text('Mark picked up'), findsOneWidget);
  });
}
