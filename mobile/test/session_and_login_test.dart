import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:reweave_seller/screens/login_screen.dart';
import 'package:reweave_seller/session.dart';

import 'helpers.dart';

Finder field(String label) => find.widgetWithText(TextFormField, label);
Finder get loginButton => find.widgetWithText(FilledButton, 'Log in');

void main() {
  group('Session', () {
    test('restores a saved seller token', () async {
      final api = apiWith((req) async => jsonResponse(userJson()));
      final store = MemoryTokenStore('jwt-saved');
      final session = Session(api: api, store: store);
      await session.restore();
      expect(session.state, SessionState.signedIn);
      expect(session.user!.name, 'AT Garments');
    });

    test('a saved buyer token is dropped with an explanation', () async {
      final api = apiWith((req) async => jsonResponse(userJson(role: 'buyer')));
      final store = MemoryTokenStore('jwt-buyer');
      final session = Session(api: api, store: store);
      await session.restore();
      expect(session.state, SessionState.signedOut);
      expect(session.notice, Session.sellersOnly);
      expect(store.token, isNull);
    });

    test('a 401 anywhere ends the session', () async {
      final api = apiWith(
        (req) async => req.url.path == '/api/auth/me'
            ? jsonResponse(userJson())
            : jsonResponse({'detail': 'expired'}, 401),
      );
      final session = Session(api: api, store: MemoryTokenStore('jwt'));
      await session.restore();
      await expectLater(api.myListings(), throwsA(anything));
      await Future<void>.delayed(Duration.zero);
      expect(session.state, SessionState.signedOut);
      expect(session.notice, 'Your session ended. Please log in again.');
    });
  });

  group('LoginScreen', () {
    testWidgets('validates before calling the server', (tester) async {
      var calls = 0;
      final api = apiWith((_) async {
        calls++;
        return jsonResponse({});
      });
      await tester.pumpWidget(harness(api: api, child: const LoginScreen()));
      await tester.tap(loginButton);
      await tester.pump();
      expect(find.text('Email is required.'), findsOneWidget);
      expect(find.text('Password is required.'), findsOneWidget);

      await tester.enterText(field('Email address'), 'not-an-email');
      await tester.enterText(field('Password'), '123');
      await tester.tap(loginButton);
      await tester.pump();
      expect(find.text('That does not look like an email.'), findsOneWidget);
      expect(find.text('At least 6 characters.'), findsOneWidget);
      expect(calls, 0);
    });

    testWidgets('shows the server message on a wrong password', (tester) async {
      final api = apiWith(
        (_) async => jsonResponse({'detail': 'Wrong email or password.'}, 401),
      );
      await tester.pumpWidget(harness(api: api, child: const LoginScreen()));
      await tester.enterText(field('Email address'), 'factory@reweave.in');
      await tester.enterText(field('Password'), 'wrong-one');
      await tester.tap(loginButton);
      await tester.pumpAndSettle();
      expect(find.text('Wrong email or password.'), findsOneWidget);
    });

    testWidgets('buyers are turned away and nothing is stored', (tester) async {
      final api = apiWith(
        (_) async =>
            jsonResponse({'token': 'jwt-b', 'user': userJson(role: 'buyer')}),
      );
      final store = MemoryTokenStore();
      final session = Session(api: api, store: store);
      await tester.pumpWidget(
        harness(api: api, session: session, child: const LoginScreen()),
      );
      await tester.tap(find.text('Use the demo factory account'));
      await tester.tap(loginButton);
      await tester.pumpAndSettle();
      expect(find.text(Session.sellersOnly), findsOneWidget);
      expect(session.state, isNot(SessionState.signedIn));
      expect(store.token, isNull);
    });

    testWidgets('a seller logs in and the token is kept', (tester) async {
      late Map<String, dynamic> sent;
      final api = apiWith((req) async {
        sent = jsonDecode(req.body) as Map<String, dynamic>;
        return jsonResponse({'token': 'jwt-1', 'user': userJson()});
      });
      final store = MemoryTokenStore();
      final session = Session(api: api, store: store);
      await tester.pumpWidget(
        harness(api: api, session: session, child: const LoginScreen()),
      );
      await tester.enterText(field('Email address'), '  factory@reweave.in ');
      await tester.enterText(field('Password'), '123456');
      await tester.tap(loginButton);
      await tester.pumpAndSettle();

      expect(sent, {
        'email': 'factory@reweave.in',
        'password': '123456',
      }); // trimmed
      expect(session.state, SessionState.signedIn);
      expect(store.token, 'jwt-1');
      expect(api.token, 'jwt-1');
    });
  });
}
