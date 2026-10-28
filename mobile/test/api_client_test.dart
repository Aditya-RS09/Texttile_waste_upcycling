import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:reweave_seller/api/api_client.dart';
import 'package:reweave_seller/theme.dart';

import 'helpers.dart';

void main() {
  test('sends the bearer token and parses login', () async {
    late http.Request seen;
    final api = apiWith((req) async {
      seen = req;
      return jsonResponse({'token': 'jwt-1', 'user': userJson()});
    });
    final result = await api.login('factory@reweave.in', '123456');
    expect(result.token, 'jwt-1');
    expect(result.user.isSeller, isTrue);
    expect(jsonDecode(seen.body), {
      'email': 'factory@reweave.in',
      'password': '123456',
    });

    api.token = 'jwt-1';
    await api
        .login('a@b.in', 'x')
        .catchError((_) => (token: '', user: result.user));
    expect(seen.headers['Authorization'], 'Bearer jwt-1');
  });

  test('turns FastAPI errors into one readable message', () async {
    final plain = apiWith(
      (_) async => jsonResponse({'detail': 'Wrong email or password.'}, 401),
    );
    expect(
      () => plain.login('a@b.in', 'x'),
      throwsA(
        isA<ApiException>().having(
          (e) => e.message,
          'message',
          'Wrong email or password.',
        ),
      ),
    );

    final validation = apiWith(
      (_) async => jsonResponse({
        'detail': [
          {
            'loc': ['body', 'weightKg'],
            'msg': 'Input should be greater than 0',
          },
        ],
      }, 422),
    );
    expect(
      () => validation.describe(
        photoUrl: '/uploads/x.jpg',
        weightKg: 0,
        fibre: 'Cotton',
      ),
      throwsA(
        isA<ApiException>().having(
          (e) => e.message,
          'message',
          'weightKg: Input should be greater than 0',
        ),
      ),
    );
  });

  test('network failures get a friendly message', () async {
    final api = apiWith(
      (_) async => throw http.ClientException('connection refused'),
    );
    expect(
      () => api.me(),
      throwsA(isA<ApiException>().having((e) => e.status, 'status', null)),
    );
  });

  test('401 logs out on normal calls but not on a wrong password', () async {
    var logouts = 0;
    final api = apiWith(
      (_) async => jsonResponse({'detail': 'Session expired or invalid.'}, 401),
    )..onUnauthorized = () => logouts++;
    await expectLater(api.login('a@b.in', 'x'), throwsA(isA<ApiException>()));
    expect(logouts, 0);
    await expectLater(api.myOrders(), throwsA(isA<ApiException>()));
    expect(logouts, 1);
  });

  test('uploads the photo as multipart field "file"', () async {
    late http.Request seen;
    final api = apiWith((req) async {
      seen = req;
      return jsonResponse({
        'photoUrl': '/uploads/a.jpg',
        'thumbUrl': '/uploads/a_thumb.jpg',
        'swatch': '#A8C4E0',
      }, 201);
    });
    final photo = await api.uploadPhoto(tinyPng, 'scrap.png');
    expect(photo.photoUrl, '/uploads/a.jpg');
    expect(seen.url.path, '/api/uploads/photo');
    expect(seen.headers['content-type'], startsWith('multipart/form-data'));
    expect(
      latin1.decode(seen.bodyBytes),
      contains('name="file"; filename="scrap.png"'),
    );
    expect(latin1.decode(seen.bodyBytes), contains('content-type: image/png'));
  });

  test('photo paths are served from the API host', () {
    final api = ApiClient(baseUrl: 'http://10.0.2.2:8000/');
    expect(
      api.mediaUrl('/uploads/a_thumb.jpg'),
      'http://10.0.2.2:8000/uploads/a_thumb.jpg',
    );
    expect(
      api.mediaUrl('https://cdn.example.com/a.jpg'),
      'https://cdn.example.com/a.jpg',
    );
    expect(api.mediaUrl(null), isNull);
  });

  test('rupees use Indian grouping, like the website', () {
    expect(formatRupees(2437.5), '₹2,437.50');
    expect(formatRupees(5280), '₹5,280');
    expect(formatRupees(100000), '₹1,00,000');
    expect(formatRupees(123456789), '₹12,34,56,789');
    expect(formatKg(12.5), '12.5');
    expect(formatKg(22.0), '22');
  });
}
