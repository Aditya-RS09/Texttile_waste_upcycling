// Plain data classes for the JSON the FastAPI backend returns (camelCase,
// same shapes the React app uses). Only the fields this app shows are parsed.

double _num(Object? v) => v == null ? 0 : (v as num).toDouble();

class User {
  User({
    required this.id,
    required this.name,
    required this.email,
    required this.role,
    required this.city,
    required this.verified,
    required this.profileScore,
  });

  final int id;
  final String name;
  final String email;
  final String role; // seller | buyer | admin
  final String city;
  final bool verified;
  final int profileScore;

  bool get isSeller => role == 'seller';

  factory User.fromJson(Map<String, dynamic> j) => User(
    id: j['id'] as int,
    name: j['name'] as String,
    email: j['email'] as String,
    role: j['role'] as String,
    city: j['city'] as String? ?? '',
    verified: j['verified'] as bool? ?? false,
    profileScore: j['profileScore'] as int? ?? 0,
  );
}

class Listing {
  Listing({
    required this.id,
    required this.code,
    required this.title,
    required this.status,
    required this.pricePerKg,
    required this.weightKg,
    required this.totalPrice,
    this.thumbUrl,
    this.swatch,
    this.fibre = '',
  });

  final int id;
  final String code; // "L-1041"
  final String title;
  final String status; // draft | live | reserved | sold | withdrawn
  final double pricePerKg;
  final double weightKg;
  final double totalPrice;
  final String? thumbUrl;
  final String? swatch; // "#A8C4E0", shown when there's no photo
  final String fibre;

  factory Listing.fromJson(Map<String, dynamic> j) => Listing(
    id: j['id'] as int,
    code: j['code'] as String,
    title: j['title'] as String,
    status: j['status'] as String,
    pricePerKg: _num(j['pricePerKg']),
    weightKg: _num(j['weightKg']),
    totalPrice: _num(j['totalPrice']),
    thumbUrl: j['thumbUrl'] as String?,
    swatch: j['swatch'] as String?,
    fibre: j['fibre'] as String? ?? '',
  );
}

class UploadedPhoto {
  UploadedPhoto({
    required this.photoUrl,
    required this.thumbUrl,
    required this.swatch,
  });

  final String photoUrl;
  final String thumbUrl;
  final String swatch;

  factory UploadedPhoto.fromJson(Map<String, dynamic> j) => UploadedPhoto(
    photoUrl: j['photoUrl'] as String,
    thumbUrl: j['thumbUrl'] as String,
    swatch: j['swatch'] as String,
  );
}

/// The AI (or rule-based) draft from /api/ai/describe. Kept as the raw map too,
/// because publishing sends the (edited) draft straight back to /api/listings.
class ListingDraft {
  ListingDraft(this.raw);

  final Map<String, dynamic> raw;

  String get title => raw['title'] as String? ?? '';
  String get description => raw['description'] as String? ?? '';
  String get qualityGrade => raw['qualityGrade'] as String? ?? 'B';
  double get pricePerKg => _num(raw['pricePerKg']);
  List<double> get priceRange => [
    for (final v in (raw['priceRange'] as List? ?? const [])) _num(v),
  ];
  List<String> get tags => [
    for (final t in (raw['tags'] as List? ?? const [])) t as String,
  ];
  String get source =>
      raw['source'] as String? ?? 'fallback'; // "ai" | "fallback"
  String? get notice => raw['notice'] as String?;
  String get draftToken => raw['draftToken'] as String? ?? '';
}

class OrderEvent {
  OrderEvent({required this.status, required this.note, required this.at});

  final String status;
  final String? note;
  final DateTime at;

  factory OrderEvent.fromJson(Map<String, dynamic> j) => OrderEvent(
    status: j['status'] as String,
    note: j['note'] as String?,
    at: DateTime.parse(j['at'] as String).toLocal(),
  );
}

class Order {
  Order({
    required this.id,
    required this.code,
    required this.listingTitle,
    required this.status,
    required this.payment,
    required this.amount,
    required this.payout,
    required this.weightKg,
    required this.buyerName,
    required this.buyerCity,
    required this.placedOn,
    this.buyerPhone,
    this.allowedActions = const [],
    this.events = const [],
    this.thumbUrl,
    this.swatch,
  });

  final int id;
  final String code; // "ORD-2291"
  final String listingTitle;
  final String status;
  final String payment;
  final double amount;
  final double payout;
  final double weightKg;
  final String buyerName;
  final String buyerCity;
  final String? buyerPhone; // only sent once the order is paid (contact reveal)
  final String placedOn;
  final List<String>
  allowedActions; // what *this* seller may do now, e.g. ["picked_up"]
  final List<OrderEvent> events; // only on the detail endpoint
  final String? thumbUrl;
  final String? swatch;

  bool get canMarkPickedUp => allowedActions.contains('picked_up');

  factory Order.fromJson(Map<String, dynamic> j) {
    final buyer = j['buyer'] as Map<String, dynamic>;
    return Order(
      id: j['id'] as int,
      code: j['code'] as String,
      listingTitle: j['listingTitle'] as String,
      status: j['status'] as String,
      payment: j['payment'] as String,
      amount: _num(j['amount']),
      payout: _num(j['payout']),
      weightKg: _num(j['weightKg']),
      buyerName: buyer['name'] as String,
      buyerCity: buyer['city'] as String? ?? '',
      buyerPhone: buyer['phone'] as String?,
      placedOn: j['placedOn'] as String,
      allowedActions: [
        for (final a in (j['allowedActions'] as List? ?? const [])) a as String,
      ],
      events: [
        for (final e in (j['events'] as List? ?? const []))
          OrderEvent.fromJson(e as Map<String, dynamic>),
      ],
      thumbUrl: j['thumbUrl'] as String?,
      swatch: j['swatch'] as String?,
    );
  }
}
