// Test plumbing: the real ApiClient on top of package:http's MockClient, so
// screens, session and client code all run for real against stubbed JSON.

import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:reweave_seller/api/api_client.dart';
import 'package:reweave_seller/app_scope.dart';
import 'package:reweave_seller/photo_picker.dart';
import 'package:reweave_seller/session.dart';
import 'package:reweave_seller/theme.dart';

// a valid 1x1 PNG, so Image.memory can decode it in widget tests
final tinyPng = base64Decode(
  'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==',
);

http.Response jsonResponse(Object? body, [int status = 200]) =>
    http.Response.bytes(
      utf8.encode(jsonEncode(body)),
      status,
      headers: {'content-type': 'application/json; charset=utf-8'},
    );

ApiClient apiWith(
  Future<http.Response> Function(http.Request request) handler,
) => ApiClient(baseUrl: 'http://api.test', httpClient: MockClient(handler));

class FakePicker implements PhotoPicker {
  FakePicker(this.photo);
  final PickedPhoto? photo;
  final sources = <ImageSource>[];

  @override
  Future<PickedPhoto?> pick(ImageSource source) async {
    sources.add(source);
    return photo;
  }
}

Widget harness({
  required ApiClient api,
  required Widget child,
  Session? session,
  PhotoPicker? picker,
}) => AppScope(
  api: api,
  session: session ?? Session(api: api, store: MemoryTokenStore()),
  picker: picker ?? FakePicker(null),
  child: MaterialApp(theme: reweaveTheme(), home: child),
);

Map<String, dynamic> userJson({String role = 'seller'}) => {
  'id': 1,
  'name': role == 'seller' ? 'AT Garments' : 'Kalaa Bags',
  'email': role == 'seller' ? 'factory@reweave.in' : 'buyer@reweave.in',
  'role': role,
  'city': 'Tiruppur',
  'verified': true,
  'profileScore': 88,
};

/// Makes the test screen tall enough that every form field is built and visible.
void useTallScreen(WidgetTester tester) {
  tester.view.physicalSize = const Size(1080, 4000);
  tester.view.devicePixelRatio = 1.0;
  addTearDown(tester.view.reset);
}
