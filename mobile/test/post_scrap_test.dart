// The core flow: photo -> upload -> describe -> edit -> publish, against stubbed API responses.

import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:reweave_seller/photo_picker.dart';
import 'package:reweave_seller/screens/post_scrap_screen.dart';

import 'helpers.dart';

const notice =
    'AI is switched off on this server, so we filled in a starter draft from your details. '
    'Check every field before publishing.';

Map<String, dynamic> draftJson() => {
  'title': 'Teal cotton off-cuts',
  'description': 'Teal cotton off-cuts, 12.5 kg in this lot. Suitable for tote bags and pouches.',
  'fibre': 'Cotton',
  'weave': null,
  'colour': 'Teal',
  'weightKg': 12.5,
  'weightClass': 'Medium',
  'gsm': null,
  'qualityGrade': 'B',
  'qualityNote': 'Not graded yet, please check',
  'tags': ['cotton', 'teal', 'medium'],
  'goodFor': ['tote bags', 'pouches'],
  'bestBuyers': ['bag makers'],
  'pricePerKg': 195.0,
  'priceRange': [180.0, 210.0],
  'source': 'fallback',
  'notice': notice,
  'priceAdjusted': false,
  'draftToken': 'tok-123',
};

void main() {
  testWidgets('photo -> AI draft -> edit -> publish sends the right request', (
    tester,
  ) async {
    useTallScreen(tester);
    final requests = <String, http.Request>{};
    final api = apiWith((req) async {
      requests[req.url.path] = req;
      switch (req.url.path) {
        case '/api/uploads/photo':
          return jsonResponse({
            'photoUrl': '/uploads/abc.jpg',
            'thumbUrl': '/uploads/abc_thumb.jpg',
            'swatch': '#2E8B8B',
          }, 201);
        case '/api/ai/describe':
          return jsonResponse(draftJson());
        case '/api/listings':
          return jsonResponse({
            'id': 1042,
            'code': 'L-1042',
            'title': 'x',
            'status': 'live',
            'pricePerKg': 200,
            'weightKg': 12.5,
            'totalPrice': 2500,
            'thumbUrl': '/uploads/abc_thumb.jpg',
            'swatch': '#2E8B8B',
          }, 201);
      }
      return jsonResponse({'detail': 'unexpected ${req.url.path}'}, 500);
    });
    final picker = FakePicker(PickedPhoto(tinyPng, 'scrap.png'));

    PostResult? result;
    await tester.pumpWidget(
      harness(
        api: api,
        picker: picker,
        child: Builder(
          builder: (ctx) => Center(
            child: ElevatedButton(
              onPressed: () async => result = await Navigator.of(ctx)
                  .push<PostResult>(
                    MaterialPageRoute(builder: (_) => const PostScrapScreen()),
                  ),
              child: const Text('open'),
            ),
          ),
        ),
      ),
    );
    await tester.tap(find.text('open'));
    await tester.pumpAndSettle();

    // generating without a photo explains what's missing
    await tester.tap(find.text('Generate listing'));
    await tester.pump();
    expect(find.text('Add a photo of the fabric first.'), findsOneWidget);

    await tester.tap(find.text('From gallery'));
    await tester.pumpAndSettle();
    expect(picker.sources, [ImageSource.gallery]);
    expect(find.text('Change photo'), findsOneWidget);

    await tester.enterText(
      find.widgetWithText(TextFormField, 'Weight of the lot'),
      '12.5',
    );
    await tester.enterText(
      find.widgetWithText(TextFormField, 'Colour (optional)'),
      'Teal',
    );
    await tester.tap(find.text('Generate listing'));
    await tester.pumpAndSettle();

    expect(jsonDecode(requests['/api/ai/describe']!.body), {
      'photoUrl': '/uploads/abc.jpg',
      'weightKg': 12.5,
      'fibre': 'Cotton',
      'colour': 'Teal',
    });
    expect(
      find.text(notice),
      findsOneWidget,
    ); // the seller is told it's a starter draft
    expect(find.text('3  CHECK YOUR STARTER DRAFT'), findsOneWidget);
    expect(find.text('Suggested ₹180–₹210 per kg'), findsOneWidget);
    expect(find.widgetWithText(TextFormField, 'Title'), findsOneWidget);
    expect(find.text('Teal cotton off-cuts'), findsOneWidget); // prefilled

    // edit the price only; title + description stay as drafted
    await tester.enterText(
      find.widgetWithText(TextFormField, 'Price per kg'),
      '200',
    );
    await tester.tap(find.text('Publish lot'));
    await tester.pumpAndSettle();

    final body =
        jsonDecode(requests['/api/listings']!.body) as Map<String, dynamic>;
    expect(body['aiDraftToken'], 'tok-123');
    expect(body['photoUrl'], '/uploads/abc.jpg');
    expect(body['swatch'], '#2E8B8B');
    expect(body['title'], 'Teal cotton off-cuts');
    expect(body['pricePerKg'], 200.0);
    expect(body['tags'], ['cotton', 'teal', 'medium']);
    expect(body['weightKg'], 12.5);
    expect(body['status'], 'live');
    expect(body['bestBuyers'], [
      'bag makers',
    ]); // the rest of the draft travels along

    expect(result, isNotNull);
    expect(result!.listing.code, 'L-1042');
  });

  testWidgets('server errors are shown and the seller can try again', (
    tester,
  ) async {
    useTallScreen(tester);
    final api = apiWith(
      (req) async => jsonResponse({
        'detail': 'Photo is too large. The limit is 5 MB.',
      }, 413),
    );
    await tester.pumpWidget(
      harness(
        api: api,
        picker: FakePicker(PickedPhoto(tinyPng, 'huge.png')),
        child: const PostScrapScreen(),
      ),
    );
    await tester.tap(find.text('Take photo'));
    await tester.pumpAndSettle();
    await tester.enterText(
      find.widgetWithText(TextFormField, 'Weight of the lot'),
      '5',
    );
    await tester.tap(find.text('Generate listing'));
    await tester.pumpAndSettle();
    expect(find.text('Photo is too large. The limit is 5 MB.'), findsOneWidget);
    expect(
      find.text('Generate listing'),
      findsOneWidget,
    ); // button is usable again
  });

  testWidgets('weight is validated before anything is uploaded', (
    tester,
  ) async {
    useTallScreen(tester);
    var calls = 0;
    final api = apiWith((_) async {
      calls++;
      return jsonResponse({});
    });
    await tester.pumpWidget(
      harness(
        api: api,
        picker: FakePicker(PickedPhoto(tinyPng, 'a.png')),
        child: const PostScrapScreen(),
      ),
    );
    await tester.tap(find.text('Take photo'));
    await tester.pumpAndSettle();
    await tester.enterText(
      find.widgetWithText(TextFormField, 'Weight of the lot'),
      'abc',
    );
    await tester.tap(find.text('Generate listing'));
    await tester.pump();
    expect(find.text('Enter the weight in kg, e.g. 12.5'), findsOneWidget);
    expect(calls, 0);
  });
}
