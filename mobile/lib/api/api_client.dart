// The only class that knows the backend's URLs. Screens call these methods and
// show ApiException.message when something goes wrong.
//
// - Every call sends "Authorization: Bearer <token>" once logged in (same JWT as the web app).
// - A 401 on anything but login calls [onUnauthorized] -> Session logs out.
// - The http.Client is injectable so tests can use package:http/testing.dart's MockClient.

import 'dart:async';
import 'dart:convert';
import 'dart:typed_data';

import 'package:http/http.dart' as http;
import 'package:http_parser/http_parser.dart';

import 'models.dart';

class ApiException implements Exception {
  ApiException(this.message, {this.status});

  final String message;
  final int? status; // null = never reached the server

  @override
  String toString() => message;
}

class ApiClient {
  ApiClient({required String baseUrl, http.Client? httpClient})
    : baseUrl = baseUrl.endsWith('/')
          ? baseUrl.substring(0, baseUrl.length - 1)
          : baseUrl,
      _http = httpClient ?? http.Client();

  final String baseUrl;
  final http.Client _http;
  String? token;
  void Function()? onUnauthorized;

  static const _timeout = Duration(
    seconds: 30,
  ); // the AI draft can take a few seconds

  /// Photo paths come back as "/uploads/abc.jpg"; they live on the API host.
  String? mediaUrl(String? path) {
    if (path == null || path.isEmpty) return null;
    return path.startsWith('http') ? path : '$baseUrl$path';
  }

  Map<String, String> get _headers => {
    'Accept': 'application/json',
    if (token != null) 'Authorization': 'Bearer $token',
  };

  Future<dynamic> _send(
    String method,
    String path, {
    Object? body,
    Map<String, String>? query,
  }) async {
    final uri = Uri.parse('$baseUrl/api$path').replace(queryParameters: query);
    final request = http.Request(method, uri)..headers.addAll(_headers);
    if (body != null) {
      request.headers['Content-Type'] = 'application/json';
      request.body = jsonEncode(body);
    }
    return _handle(() => _http.send(request), isLogin: path == '/auth/login');
  }

  Future<dynamic> _handle(
    Future<http.StreamedResponse> Function() call, {
    bool isLogin = false,
  }) async {
    final http.Response response;
    try {
      response = await http.Response.fromStream(await call().timeout(_timeout));
    } on TimeoutException {
      throw ApiException(
        'The server took too long to answer. Please try again.',
      );
    } catch (_) {
      throw ApiException(
        "Can't reach the server. Check your connection and try again.",
      );
    }

    final text = utf8.decode(response.bodyBytes);
    final json = text.isEmpty ? null : jsonDecode(text);
    if (response.statusCode >= 400) {
      if (response.statusCode == 401 && !isLogin) onUnauthorized?.call();
      throw ApiException(
        _detail(json) ?? 'Something went wrong (${response.statusCode}).',
        status: response.statusCode,
      );
    }
    return json;
  }

  /// FastAPI errors: {"detail": "message"} or {"detail": [{"loc": [..., "field"], "msg": "..."}]}.
  static String? _detail(Object? json) {
    if (json is! Map) return null;
    final detail = json['detail'];
    if (detail is String) return detail;
    if (detail is List && detail.isNotEmpty) {
      return detail
          .map((d) {
            final loc = (d is Map ? d['loc'] : null) as List?;
            final field = loc != null && loc.isNotEmpty ? loc.last : null;
            final msg = (d is Map ? d['msg'] : d).toString().replaceFirst(
              'Value error, ',
              '',
            );
            return field is String && field != 'body' ? '$field: $msg' : msg;
          })
          .join(' ');
    }
    return null;
  }

  // ------------------------------------------------------------------ auth

  Future<({String token, User user})> login(
    String email,
    String password,
  ) async {
    final j = await _send(
      'POST',
      '/auth/login',
      body: {'email': email, 'password': password},
    ) as Map<String, dynamic>;
    return (
      token: j['token'] as String,
      user: User.fromJson(j['user'] as Map<String, dynamic>),
    );
  }

  Future<User> me() async =>
      User.fromJson(await _send('GET', '/auth/me') as Map<String, dynamic>);

  // ------------------------------------------------------------------ listings

  Future<List<Listing>> myListings() async {
    final j = await _send(
      'GET',
      '/listings/mine',
      query: {'pageSize': '48'},
    ) as Map<String, dynamic>;
    return [
      for (final item in j['items'] as List)
        Listing.fromJson(item as Map<String, dynamic>),
    ];
  }

  /// Step 1 of posting: multipart upload, field "file".
  Future<UploadedPhoto> uploadPhoto(Uint8List bytes, String filename) async {
    final request =
        http.MultipartRequest('POST', Uri.parse('$baseUrl/api/uploads/photo'))
          ..headers.addAll(_headers)
          ..files.add(
            http.MultipartFile.fromBytes(
              'file',
              bytes,
              filename: filename,
              contentType: MediaType('image', _subtype(filename)),
            ),
          );
    final j = await _handle(() => _http.send(request)) as Map<String, dynamic>;
    return UploadedPhoto.fromJson(j);
  }

  static String _subtype(String filename) {
    final ext = filename.split('.').last.toLowerCase();
    return switch (ext) {
      'png' => 'png',
      'webp' => 'webp',
      _ => 'jpeg',
    };
  }

  /// Step 2: photo + weight/fibre/colour -> priced draft (AI, or rule-based without a key).
  Future<ListingDraft> describe({
    required String photoUrl,
    required double weightKg,
    required String fibre,
    String? colour,
  }) async {
    final j = await _send(
      'POST',
      '/ai/describe',
      body: {
        'photoUrl': photoUrl,
        'weightKg': weightKg,
        'fibre': fibre,
        if (colour != null && colour.isNotEmpty) 'colour': colour,
      },
    ) as Map<String, dynamic>;
    return ListingDraft(j);
  }

  /// Step 3: publish the (edited) draft. `aiDraftToken` lets the server record whether
  /// the AI's text was kept as-is (the PPT's "AI descriptions kept" figure).
  Future<Listing> publish(Map<String, dynamic> body) async => Listing.fromJson(
    await _send('POST', '/listings', body: body) as Map<String, dynamic>,
  );

  // ------------------------------------------------------------------ orders

  Future<List<Order>> myOrders() async {
    final j = await _send(
      'GET',
      '/orders',
      query: {'pageSize': '50'},
    ) as Map<String, dynamic>;
    return [
      for (final item in j['items'] as List)
        Order.fromJson(item as Map<String, dynamic>),
    ];
  }

  Future<Order> order(int id) async =>
      Order.fromJson(await _send('GET', '/orders/$id') as Map<String, dynamic>);

  Future<Order> markPickedUp(int id) async => Order.fromJson(
    await _send('PATCH', '/orders/$id/status', body: {'status': 'picked_up'})
        as Map<String, dynamic>,
  );
}
