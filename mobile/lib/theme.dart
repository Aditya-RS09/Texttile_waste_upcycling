// Reweave look on mobile: the same tokens as flow/src/styles/global.css
// (ink / paper / crimson + status colours), so web and app feel like one product.

import 'package:flutter/material.dart';

class Brand {
  static const ink = Color(0xFF17120F); // dark surfaces (login, app bar)
  static const ink2 = Color(0xFF221B17);
  static const paper = Color(0xFFF4F0EA); // page background
  static const red = Color(0xFFC0362B); // the one accent: primary actions
  static const redDark = Color(0xFF8E241C);
  static const text = Color(0xFF1B1512);
  static const muted = Color(0xFF7A716A);
  static const line = Color(0xFFE2DAD0);
  static const ok = Color(0xFF2F7D5C);
  static const okSoft = Color(0xFFE4F1EA);
  static const warn = Color(0xFFA97417);
  static const warnSoft = Color(0xFFFBF0DA);
  static const bad = Color(0xFFC0362B);
  static const badSoft = Color(0xFFFBEAE8);
}

ThemeData reweaveTheme() {
  final scheme = ColorScheme.fromSeed(
    seedColor: Brand.red,
    primary: Brand.red,
    onPrimary: Colors.white,
    surface: Colors.white,
    error: Brand.bad,
  );
  return ThemeData(
    colorScheme: scheme,
    scaffoldBackgroundColor: Brand.paper,
    appBarTheme: const AppBarTheme(
      backgroundColor: Brand.ink,
      foregroundColor: Colors.white,
      centerTitle: false,
      titleTextStyle: TextStyle(
        fontWeight: FontWeight.w800,
        fontSize: 20,
        letterSpacing: 0.5,
        color: Colors.white,
      ),
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(
        backgroundColor: Brand.red,
        foregroundColor: Colors.white,
        minimumSize: const Size(48, 52), // >= 48 px touch target
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(999)),
        textStyle: const TextStyle(fontWeight: FontWeight.w700, fontSize: 15),
      ),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        minimumSize: const Size(48, 48),
        foregroundColor: Brand.text,
        side: const BorderSide(color: Brand.line),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(999)),
      ),
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: Colors.white,
      border: OutlineInputBorder(
        borderRadius: BorderRadius.circular(10),
        borderSide: const BorderSide(color: Brand.line),
      ),
      enabledBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(10),
        borderSide: const BorderSide(color: Brand.line),
      ),
    ),
    cardTheme: CardThemeData(
      color: Colors.white,
      elevation: 0,
      margin: EdgeInsets.zero,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(14),
        side: const BorderSide(color: Brand.line),
      ),
    ),
    useMaterial3: true,
  );
}

/// ₹ with Indian digit grouping, like the web app: 243750 paise -> "₹2,437.50", 528000 -> "₹5,280".
String formatRupees(num rupees) {
  final paise = (rupees * 100).round();
  final whole = paise ~/ 100;
  final frac = paise % 100;
  var digits = whole.abs().toString();
  if (digits.length > 3) {
    var head = digits.substring(0, digits.length - 3);
    final tail = digits.substring(digits.length - 3);
    final groups = <String>[];
    while (head.length > 2) {
      groups.insert(0, head.substring(head.length - 2));
      head = head.substring(0, head.length - 2);
    }
    digits = [if (head.isNotEmpty) head, ...groups, tail].join(',');
  }
  return '${whole < 0 ? '-' : ''}₹$digits${frac == 0 ? '' : '.${frac.toString().padLeft(2, '0')}'}';
}

/// 12.5 -> "12.5", 22.0 -> "22"
String formatKg(num kg) =>
    kg == kg.roundToDouble() ? kg.toInt().toString() : kg.toString();

/// Status labels + colours, matching STATUS_LABELS in flow/src/data/orders.js and ListingCard tones.
({String text, Color fg, Color bg}) statusStyle(String status) {
  switch (status) {
    case 'live':
      return (text: 'Live', fg: Brand.ok, bg: Brand.okSoft);
    case 'reserved':
      return (text: 'Reserved', fg: Brand.warn, bg: Brand.warnSoft);
    case 'sold':
      return (text: 'Sold', fg: Colors.white, bg: Brand.ink);
    case 'draft':
      return (text: 'Draft', fg: Brand.muted, bg: Brand.paper);
    case 'withdrawn':
      return (text: 'Withdrawn', fg: Brand.muted, bg: Brand.paper);
    case 'placed':
      return (text: 'Awaiting payment', fg: Brand.warn, bg: Brand.warnSoft);
    case 'paid':
      return (text: 'Paid · to pack', fg: Brand.ok, bg: Brand.okSoft);
    case 'picked_up':
      return (text: 'Picked up', fg: Brand.text, bg: Brand.paper);
    case 'in_transit':
      return (text: 'In transit', fg: Brand.text, bg: Brand.paper);
    case 'delivered':
      return (text: 'Delivered', fg: Brand.ok, bg: Brand.okSoft);
    case 'cancelled':
      return (text: 'Cancelled', fg: Brand.bad, bg: Brand.badSoft);
    case 'refunded':
      return (text: 'Refunded', fg: Brand.bad, bg: Brand.badSoft);
    default:
      return (text: status, fg: Brand.text, bg: Brand.paper);
  }
}
