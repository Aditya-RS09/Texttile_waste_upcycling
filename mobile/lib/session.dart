// Who is logged in. One ChangeNotifier for the whole app; main.dart rebuilds
// the root (Login vs Home) whenever it changes.
//
//   app start  -> restore(): read token -> GET /auth/me -> signedIn (or signedOut)
//   Login      -> login():   POST /auth/login -> sellers only -> save token
//   any 401    -> ApiClient.onUnauthorized -> expire() -> back to Login with a notice

import 'package:flutter/foundation.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

import 'api/api_client.dart';
import 'api/models.dart';

enum SessionState { restoring, signedOut, signedIn }

/// Where the JWT lives. Real app: the platform keystore; tests: memory.
abstract class TokenStore {
  Future<String?> read();
  Future<void> write(String token);
  Future<void> delete();
}

class SecureTokenStore implements TokenStore {
  static const _key = 'reweave_token';
  final _storage = const FlutterSecureStorage();

  @override
  Future<String?> read() => _storage.read(key: _key);
  @override
  Future<void> write(String token) => _storage.write(key: _key, value: token);
  @override
  Future<void> delete() => _storage.delete(key: _key);
}

class MemoryTokenStore implements TokenStore {
  MemoryTokenStore([this.token]);
  String? token;
  @override
  Future<String?> read() async => token;
  @override
  Future<void> write(String t) async => token = t;
  @override
  Future<void> delete() async => token = null;
}

class Session extends ChangeNotifier {
  Session({required this.api, required this.store}) {
    api.onUnauthorized = expire;
  }

  static const sellersOnly =
      'This app is for garment units. Buyers and admins use the Reweave website.';

  final ApiClient api;
  final TokenStore store;

  SessionState state = SessionState.restoring;
  User? user;
  String? notice; // shown on the login screen, e.g. "Your session ended"

  Future<void> restore() async {
    final token = await store.read();
    if (token == null) return _set(SessionState.signedOut);
    api.token = token;
    try {
      final me = await api.me();
      if (!me.isSeller) {
        await logout(notice: sellersOnly);
        return;
      }
      user = me;
      _set(SessionState.signedIn);
    } on ApiException catch (e) {
      // 401 already went through expire(); for "offline" keep the token and ask to retry
      if (e.status != 401) {
        notice = e.message;
        _set(SessionState.signedOut);
      }
    }
  }

  /// Throws ApiException (wrong password, offline, not a seller) for the login screen to show.
  Future<void> login(String email, String password) async {
    final result = await api.login(email.trim(), password);
    if (!result.user.isSeller) throw ApiException(sellersOnly);
    await store.write(result.token);
    api.token = result.token;
    user = result.user;
    notice = null;
    _set(SessionState.signedIn);
  }

  Future<void> logout({String? notice}) async {
    await store.delete();
    api.token = null;
    user = null;
    this.notice = notice;
    _set(SessionState.signedOut);
  }

  void expire() => logout(notice: 'Your session ended. Please log in again.');

  void _set(SessionState next) {
    state = next;
    notifyListeners();
  }
}
