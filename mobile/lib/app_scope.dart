// Hands the API client, session and photo picker to every screen without
// a state-management package: AppScope.of(context).api, etc.
// Tests build the same tree with a mocked http client and a fake picker.

import 'package:flutter/widgets.dart';

import 'api/api_client.dart';
import 'photo_picker.dart';
import 'session.dart';

class AppScope extends InheritedWidget {
  const AppScope({
    super.key,
    required this.api,
    required this.session,
    required this.picker,
    required super.child,
  });

  final ApiClient api;
  final Session session;
  final PhotoPicker picker;

  static AppScope of(BuildContext context) {
    final scope = context.dependOnInheritedWidgetOfExactType<AppScope>();
    assert(scope != null, 'AppScope missing above this widget');
    return scope!;
  }

  @override
  bool updateShouldNotify(AppScope oldWidget) =>
      api != oldWidget.api ||
      session != oldWidget.session ||
      picker != oldWidget.picker;
}
