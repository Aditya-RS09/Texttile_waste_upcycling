// Reweave seller app (PRJ_53, Phase 11): a thin, seller-only companion to the website.
//   Login -> My listings / My orders, and "Post scrap": photo -> AI draft -> publish.
// Same FastAPI backend and the same account as the web app.
//
// Run:   flutter run --dart-define=API_BASE_URL=http://10.0.2.2:8000   (Android emulator -> your Mac)
//        flutter run -d chrome --dart-define=API_BASE_URL=http://localhost:8000

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/semantics.dart';

import 'api/api_client.dart';
import 'app_scope.dart';
import 'photo_picker.dart';
import 'screens/home_screen.dart';
import 'screens/login_screen.dart';
import 'session.dart';
import 'theme.dart';

const apiBaseUrl = String.fromEnvironment(
  'API_BASE_URL',
  defaultValue: 'http://localhost:8000',
);

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  // On the web, keep Flutter's accessibility tree switched on so screen readers
  // (and browser test tools) can see every button and field.
  if (kIsWeb) SemanticsBinding.instance.ensureSemantics();

  final api = ApiClient(baseUrl: apiBaseUrl);
  final session = Session(api: api, store: SecureTokenStore())..restore();
  runApp(
    ReweaveSellerApp(api: api, session: session, picker: DevicePhotoPicker()),
  );
}

class ReweaveSellerApp extends StatefulWidget {
  const ReweaveSellerApp({
    super.key,
    required this.api,
    required this.session,
    required this.picker,
  });

  final ApiClient api;
  final Session session;
  final PhotoPicker picker;

  @override
  State<ReweaveSellerApp> createState() => _ReweaveSellerAppState();
}

class _ReweaveSellerAppState extends State<ReweaveSellerApp> {
  final _navigator = GlobalKey<NavigatorState>();

  @override
  void initState() {
    super.initState();
    widget.session.addListener(_onSessionChange);
  }

  @override
  void dispose() {
    widget.session.removeListener(_onSessionChange);
    super.dispose();
  }

  // If the session ends while a pushed screen is open (e.g. a 401 on Post scrap),
  // close everything so the user lands on Login, not on a half-dead screen.
  void _onSessionChange() {
    if (widget.session.state == SessionState.signedOut) {
      _navigator.currentState?.popUntil((route) => route.isFirst);
    }
  }

  @override
  Widget build(BuildContext context) {
    return AppScope(
      api: widget.api,
      session: widget.session,
      picker: widget.picker,
      child: MaterialApp(
        title: 'Reweave · Seller',
        navigatorKey: _navigator,
        debugShowCheckedModeBanner: false,
        theme: reweaveTheme(),
        home: ListenableBuilder(
          listenable: widget.session,
          builder: (context, _) => switch (widget.session.state) {
            SessionState.restoring => const _Splash(),
            SessionState.signedOut => const LoginScreen(),
            SessionState.signedIn => const HomeScreen(),
          },
        ),
      ),
    );
  }
}

class _Splash extends StatelessWidget {
  const _Splash();

  @override
  Widget build(BuildContext context) => Scaffold(
    backgroundColor: Brand.ink,
    body: Center(
      child: Semantics(
        label: 'Checking your session',
        child: const CircularProgressIndicator(color: Colors.white),
      ),
    ),
  );
}
