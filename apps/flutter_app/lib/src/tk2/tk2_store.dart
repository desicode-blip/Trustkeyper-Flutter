import 'dart:async';
import 'dart:convert';
import 'dart:math';

import 'package:flutter/foundation.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../features/broker/data/property_onboarding.dart';
import '../features/broker/data/broker_property_repository.dart';
import 'tk2_cloud.dart';
import 'tk2_deal.dart';
import 'tk2_link.dart';
import 'tk2_manage.dart';
import 'tk2_plan.dart';
import 'tk2_sync.dart';
import 'tk2_tenant.dart';
import 'tk2_widgets.dart';

// Local app state and offline cache. Tk2Sync owns Firebase I/O.

/// A property the broker shows to customers: the house facts plus rent,
/// photos and the visit fee.
class Tk2Listing {
  const Tk2Listing({
    required this.id,
    required this.property,
    this.rent = 0,
    this.deposit = 0,
    this.brokerage = 0,
    this.brokerageDays = 0,
    this.brokeragePayer = 'None',
    this.ownerBrokerage = 0,
    this.visitDays = 'all',
    this.visitFrom = 7,
    this.visitTo = 23,
    this.availableFrom = '',
    this.photos = const [],
    this.visitFee = 150,
    this.token = 0,
    this.createdAt = 0,
    this.sample = false,
    this.maintenance = 0,
    this.maintenanceIncluded = true,
    this.rentNegotiable = false,
    this.tenants = 'Anyone',
    this.pets = true,
    this.society = '',
    this.locality = '',
    this.door = '',
    this.ownerName = '',
    this.ownerPhone = '',
    this.keys = '',
    this.note = '',
    this.fromOwner = false,
    this.reviewed = false,
  });

  /// The house owner filled this in from the agent's link.
  final bool fromOwner;

  /// The agent went through the owner's details once ("Check and share").
  final bool reviewed;

  // Shown to customers.
  final String society;
  final String locality;

  // Broker only – never in the shared message or customer page.
  final String door;
  final String ownerName;
  final String ownerPhone;

  /// With me · With owner · With security · Lockbox
  final String keys;
  final String note;

  static const maxVisitFee = 500;
  static const keyChoices = ['With me', 'With owner', 'With security', 'Lockbox'];

  /// What customers see as the title: "2 BHK · Sri Sai Residency".
  String get publicTitle => [property.rooms, if (society.trim().isNotEmpty) society.trim() else if (locality.trim().isNotEmpty) locality.trim()].join(' · ');

  /// Share headline: "2 BHK for ₹25,000 in Sri Sai Residency" (society, else
  /// area; no rent yet = just the rooms and place).
  String get headline {
    final place = society.trim().isNotEmpty ? society.trim() : locality.trim();
    return [property.rooms, if (hasRent) 'for ${Tk2Store.money(rent)}', if (place.isNotEmpty) 'in $place'].join(' ');
  }

  /// "Madhapur, Hyderabad" style area line (no door number).
  String get area => locality.trim();

  /// Full address for the broker: door + saved address.
  /// The saved address usually holds the flat and society already, so each
  /// part shows once ("Flat 4, Sri Sai, Madhapur", never "Flat 4, Sri Sai, Flat 4, Sri Sai, …").
  String get fullAddress {
    final parts = <String>[];
    for (final part in [door, society, ...property.address.split(',')]) {
      final p = part.trim();
      if (p.isNotEmpty && !parts.any((x) => x.toLowerCase() == p.toLowerCase())) parts.add(p);
    }
    return parts.join(', ');
  }

  /// Same listing with a new flat/door number; the saved address follows it.
  Tk2Listing withDoor(String flat) {
    final f = flat.trim();
    if (f == door.trim()) return this;
    final p = property;
    final old = door.trim().isNotEmpty ? door.trim() : p.flat.trim();
    final rest = [
      for (final part in p.address.split(','))
        if (part.trim().isNotEmpty && (old.isEmpty || part.trim().toLowerCase() != old.toLowerCase())) part.trim(),
    ];
    return copyWith(
      door: f,
      property: BrokerProperty(
        id: p.id,
        name: p.name,
        address: [if (f.isNotEmpty) f, ...rest].join(', '),
        rooms: p.rooms,
        floor: p.floor,
        totalFloors: p.totalFloors,
        furnishing: p.furnishing,
        sizeSqFt: p.sizeSqFt,
        facing: p.facing,
        carParking: p.carParking,
        bikeParking: p.bikeParking,
        flat: f,
        society: p.society,
        area: p.area,
        city: p.city,
        inventory: p.inventory,
      ),
    );
  }

  String get brokerageText => brokerage == 0
      ? 'No brokerage'
      : brokerageDays == 15
      ? '15 days rent · ${Tk2Store.money(brokerage)}'
      : brokerageDays == 30
      ? '1 month rent · ${Tk2Store.money(brokerage)}'
      : Tk2Store.money(brokerage);

  String get feeText => visitFee == 0 ? 'Free' : Tk2Store.money(visitFee);

  /// Monthly maintenance; 0 with [maintenanceIncluded] = included in rent.
  final int maintenance;
  final bool maintenanceIncluded;

  /// Broker ticked "Rent is negotiable" (shown to customers).
  final bool rentNegotiable;

  /// Family · Bachelors · Anyone
  final String tenants;
  final bool pets;

  final String id;
  final BrokerProperty property;
  final int rent;
  final int deposit;

  /// Brokerage the broker charges the tenant, in ₹ (0 = no brokerage). Customers see it.
  final int brokerage;

  /// Brokerage as part of rent: 15 = half month, 30 = one month; 0 = fixed amount (or none).
  final int brokerageDays;

  /// Who pays the broker: Owner · Tenant · Both · None (same as the main app).
  final String brokeragePayer;

  /// Owner's part, in ₹. Private: never shown to customers. [brokerage] is the tenant's part.
  final int ownerBrokerage;

  /// Brokerage for these days of rent, in ₹ (rent × days ÷ 30).
  static int brokerageFor(int rent, int days) => (rent * days / 30).round();

  /// 15 or 30 when the tenant's brokerage is half or one month rent, else 0.
  static int daysFor(int rent, int amount) => rent > 0 && amount == rent
      ? 30
      : rent > 0 && amount == brokerageFor(rent, 15)
      ? 15
      : 0;

  /// Visit days: 'all', or the days picked as weekday numbers "1,3,5" (1 = Mon … 7 = Sun).
  /// Older saves 'weekdays' / 'weekends' still read correctly.
  final String visitDays;

  static const dayNames = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];

  static Set<int> visitDaySet(String saved) => switch (saved.trim()) {
    '' || 'all' => {1, 2, 3, 4, 5, 6, 7},
    'weekdays' => {1, 2, 3, 4, 5},
    'weekends' => {6, 7},
    final s => {for (final p in s.split(',')) ?int.tryParse(p.trim())}.where((d) => d >= 1 && d <= 7).toSet(),
  };

  /// Saved form: 'all' when every day is picked.
  static String visitDayText(Set<int> days) => days.length == 7 ? 'all' : (days.toList()..sort()).join(',');

  /// Tap a day card. "Every day" (0) picks or clears all; picking all 7 = Every day.
  static Set<int> toggleVisitDay(Set<int> now, int day) {
    if (day == 0) return now.length == 7 ? <int>{} : {1, 2, 3, 4, 5, 6, 7};
    final next = {...now};
    if (!next.remove(day)) next.add(day);
    return next;
  }

  bool dayOpen(DateTime d) => visitDaySet(visitDays).contains(d.weekday);

  /// Who can rent, ticked boxes. "Anyone" = all of them.
  static const tenantTypes = ['Family', 'Bachelor male', 'Bachelor female', 'Companies'];

  /// Ticked types from the saved text ('Anyone' or 'Family, Companies').
  static Set<String> tenantSet(String saved) {
    if (saved == 'Anyone' || saved.trim().isEmpty) return {...tenantTypes};
    final out = <String>{};
    for (final part in saved.split(',').map((e) => e.trim())) {
      if (part == 'Bachelors') {
        out.addAll(['Bachelor male', 'Bachelor female']);
      } else if (tenantTypes.contains(part)) {
        out.add(part);
      }
    }
    return out.isEmpty ? {...tenantTypes} : out;
  }

  /// Tick or untick one box. 'Anyone' ticks or unticks all.
  static Set<String> toggleTenant(Set<String> now, String box) {
    if (box == 'Anyone') return now.length == tenantTypes.length ? <String>{} : {...tenantTypes};
    final next = {...now};
    if (!next.remove(box)) next.add(box);
    return next;
  }

  /// What cards show: "Anyone can rent", or e.g. "Family, Bachelor" (male + female = Bachelor). No "only".
  static String tenantLabel(String saved) {
    if (saved == 'Anyone' || saved.trim().isEmpty) return 'Anyone can rent';
    final set = tenantSet(saved);
    if (set.length == tenantTypes.length) return 'Anyone can rent';
    final both = set.contains('Bachelor male') && set.contains('Bachelor female');
    return [
      for (final t in tenantTypes)
        if (set.contains(t) && !(both && t == 'Bachelor female')) both && t == 'Bachelor male' ? 'Bachelor' : t,
    ].join(', ');
  }

  String get tenantsLabel => tenantLabel(tenants);

  static String tenantText(Set<String> set) => set.length == tenantTypes.length
      ? 'Anyone'
      : [
          for (final t in tenantTypes)
            if (set.contains(t)) t,
        ].join(', ');

  /// Visit hours the broker/owner is fine with (24h clock, both included). Default 7 am – 11 pm.
  final int visitFrom;
  final int visitTo;

  /// Hours a customer can pick: every hour 7 am – 11 pm.
  static const visitHours = [7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23];

  /// A slot is open inside the broker's hours. Other bookings never close a slot.
  bool slotOpen(int hour) => hour >= visitFrom && hour <= visitTo;

  /// Customers book at least this long ahead.
  static const visitLead = Duration(hours: 1);

  /// Earliest time a customer can pick on [day] (any minute, e.g. 4:35 pm),
  /// or null when the day is closed. Window: visitFrom:00 – visitTo:00.
  DateTime? earliestVisit(DateTime day, DateTime now) {
    final d = DateTime(day.year, day.month, day.day);
    if (!dayOpen(d)) return null;
    var start = d.add(Duration(hours: visitFrom));
    final end = d.add(Duration(hours: visitTo));
    final soonest = now.add(visitLead);
    if (soonest.isAfter(start)) {
      // Round up to the next 5 minutes so the wheel starts on a tidy time.
      const step = 5 * 60 * 1000;
      start = DateTime.fromMillisecondsSinceEpoch(
        (soonest.millisecondsSinceEpoch + step - 1) ~/ step * step,
        isUtc: soonest.isUtc,
      );
    }
    return start.isAfter(end) ? null : start;
  }

  /// Latest time on [day] (visitTo:00).
  DateTime latestVisit(DateTime day) => DateTime(day.year, day.month, day.day, visitTo);

  /// A picked time is fine: inside the window and not too soon.
  bool visitTimeOk(DateTime at, DateTime now) {
    final first = earliestVisit(at, now);
    return first != null && !at.isBefore(first) && !at.isAfter(latestVisit(at));
  }

  /// yyyy-MM-dd, '' = now.
  final String availableFrom;

  /// Local file paths of photos picked on this phone.
  final List<String> photos;

  /// What a customer pays to book a visit (held until the visit happens).
  final int visitFee;

  /// Token the tenant pays to block the house. 0 = not set yet (the broker's default is used).
  final int token;
  final int createdAt;

  /// This property's token, or [fallback] (the broker's default) when not set.
  int tokenOr(int fallback) => token > 0 ? token : fallback;

  /// The built-in example shown until the broker adds their own.
  final bool sample;

  String get name => property.displayName;
  bool get hasRent => rent > 0;

  Tk2Listing copyWith({
    BrokerProperty? property,
    int? rent,
    int? deposit,
    int? brokerage,
    int? brokerageDays,
    String? brokeragePayer,
    int? ownerBrokerage,
    String? visitDays,
    int? visitFrom,
    int? visitTo,
    String? availableFrom,
    List<String>? photos,
    int? visitFee,
    int? token,
    int? maintenance,
    bool? maintenanceIncluded,
    bool? rentNegotiable,
    String? tenants,
    bool? pets,
    String? society,
    String? locality,
    String? door,
    String? ownerName,
    String? ownerPhone,
    String? keys,
    String? note,
    bool? fromOwner,
    bool? reviewed,
  }) => Tk2Listing(
    id: id,
    property: property ?? this.property,
    rent: rent ?? this.rent,
    deposit: deposit ?? this.deposit,
    brokerage: brokerage ?? this.brokerage,
    brokerageDays: brokerageDays ?? this.brokerageDays,
    brokeragePayer: brokeragePayer ?? this.brokeragePayer,
    ownerBrokerage: ownerBrokerage ?? this.ownerBrokerage,
    visitDays: visitDays ?? this.visitDays,
    visitFrom: visitFrom ?? this.visitFrom,
    visitTo: visitTo ?? this.visitTo,
    availableFrom: availableFrom ?? this.availableFrom,
    photos: photos ?? this.photos,
    visitFee: visitFee ?? this.visitFee,
    token: token ?? this.token,
    createdAt: createdAt,
    sample: sample,
    maintenance: maintenance ?? this.maintenance,
    maintenanceIncluded: maintenanceIncluded ?? this.maintenanceIncluded,
    rentNegotiable: rentNegotiable ?? this.rentNegotiable,
    tenants: tenants ?? this.tenants,
    pets: pets ?? this.pets,
    society: society ?? this.society,
    locality: locality ?? this.locality,
    door: door ?? this.door,
    ownerName: ownerName ?? this.ownerName,
    ownerPhone: ownerPhone ?? this.ownerPhone,
    keys: keys ?? this.keys,
    note: note ?? this.note,
    fromOwner: fromOwner ?? this.fromOwner,
    reviewed: reviewed ?? this.reviewed,
  );

  Map<String, Object?> toJson() => {
    'id': id,
    'property': property.toMap(),
    'rent': rent,
    'deposit': deposit,
    'brokerage': brokerage,
    'brokerageDays': brokerageDays,
    'brokeragePayer': brokeragePayer,
    'ownerBrokerage': ownerBrokerage,
    'visitDays': visitDays,
    'visitFrom': visitFrom,
    'visitTo': visitTo,
    'availableFrom': availableFrom,
    'photos': photos,
    'visitFee': visitFee,
    'token': token,
    'createdAt': createdAt,
    'maintenance': maintenance,
    'maintenanceIncluded': maintenanceIncluded,
    'rentNegotiable': rentNegotiable,
    'tenants': tenants,
    'pets': pets,
    'society': society,
    'locality': locality,
    'door': door,
    'ownerName': ownerName,
    'ownerPhone': ownerPhone,
    'keys': keys,
    'note': note,
    'fromOwner': fromOwner,
    'reviewed': reviewed,
  };

  factory Tk2Listing.fromJson(Map<String, dynamic> json) => Tk2Listing(
    id: json['id'] as String? ?? '',
    property: BrokerProperty.fromMap(json['id'] as String? ?? '', Map<String, dynamic>.from(json['property'] as Map? ?? const {})),
    rent: (json['rent'] as num?)?.toInt() ?? 0,
    deposit: (json['deposit'] as num?)?.toInt() ?? 0,
    brokerage: (json['brokerage'] as num?)?.toInt() ?? 0,
    brokerageDays: (json['brokerageDays'] as num?)?.toInt() ?? 0,
    brokeragePayer: json['brokeragePayer'] as String? ?? ((json['brokerage'] as num? ?? 0) > 0 ? 'Tenant' : 'None'),
    ownerBrokerage: (json['ownerBrokerage'] as num?)?.toInt() ?? 0,
    visitDays: json['visitDays'] as String? ?? 'all',
    visitFrom: (json['visitFrom'] as num?)?.toInt() ?? 7,
    visitTo: (json['visitTo'] as num?)?.toInt() ?? 23,
    availableFrom: json['availableFrom'] as String? ?? '',
    photos: [
      for (final p in (json['photos'] as List? ?? const []))
        if (p is String) p,
    ],
    visitFee: (json['visitFee'] as num?)?.toInt() ?? 150,
    token: (json['token'] as num?)?.toInt() ?? 0,
    createdAt: (json['createdAt'] as num?)?.toInt() ?? 0,
    maintenance: (json['maintenance'] as num?)?.toInt() ?? 0,
    maintenanceIncluded: json['maintenanceIncluded'] as bool? ?? true,
    rentNegotiable: json['rentNegotiable'] as bool? ?? false,
    tenants: json['tenants'] as String? ?? 'Anyone',
    pets: json['pets'] as bool? ?? true,
    society: json['society'] as String? ?? '',
    locality: json['locality'] as String? ?? '',
    door: json['door'] as String? ?? '',
    ownerName: json['ownerName'] as String? ?? '',
    ownerPhone: json['ownerPhone'] as String? ?? '',
    keys: json['keys'] as String? ?? '',
    note: json['note'] as String? ?? '',
    fromOwner: json['fromOwner'] == true,
    reviewed: json['reviewed'] == true,
  );

  /// Rent line for cards: "₹32,000 incl. maintenance" or "₹32,000 + ₹3,000 maintenance".
  String get rentLine {
    if (!hasRent) return 'Add rent';
    final r = Tk2Store.money(rent);
    final line = maintenanceIncluded || maintenance == 0 ? '$r incl. maintenance' : '$r + ${Tk2Store.money(maintenance)} maintenance';
    return rentNegotiable ? '$line · negotiable' : line;
  }

  /// Furnishing as people say it.
  String get furnishingText => switch (property.furnishing) {
    'Empty' || '' => 'Unfurnished',
    'Full' => 'Fully furnished',
    final f => '$f-furnished',
  };

  /// Who can rent and pets, e.g. "Family · No pets".
  String get rules => [tenantsLabel, pets ? 'Pets OK' : 'No pets'].join(' · ');

  /// The example everyone sees first.
  static final example = Tk2Listing(
    id: 'sample',
    sample: true,
    rent: 32000,
    deposit: 64000,
    visitFee: 150,
    maintenance: 3000,
    maintenanceIncluded: false,
    tenants: 'Family',
    pets: false,
    society: 'Sri Sai Residency',
    locality: 'Madhapur, Hyderabad',
    door: 'Flat 402, 4th floor',
    ownerName: 'Owner (example)',
    ownerPhone: '+91 90000 00000',
    keys: 'With security',
    note: 'Call the owner a day before visits.',
    property: BrokerProperty(
      id: 'sample',
      name: 'Flat 402, Madhapur',
      address: 'Sri Sai Residency, Madhapur, Hyderabad',
      rooms: '2 BHK',
      floor: 4,
      totalFloors: 7,
      furnishing: 'Semi',
      sizeSqFt: 1150,
      facing: 'East',
      carParking: 1,
      bikeParking: 1,
      inventory: const {'Fan': 4, 'Light': 8, 'AC': 2, 'Geyser': 2, 'Cupboard': 2, 'Bed': 0},
    ),
  );
}

/// booked → done (fee released to the broker)
/// Cancellation and no-show amounts follow the booking's saved policy.
abstract final class VisitStatus {
  static const booked = 'booked';
  static const done = 'done';
  static const cancelled = 'cancelled';
  static const noShow = 'noShow';

  /// Customer cancelled before the refund cutoff.
  static const customerCancelled = 'customerCancelled';

  /// Late tenant cancellation. New bookings split the fee equally.
  static const customerCancelledLate = 'customerCancelledLate';
}

class Tk2Visit {
  const Tk2Visit({
    required this.id,
    required this.listingId,
    required this.customerName,
    required this.customerPhone,
    required this.at,
    required this.fee,
    required this.code,
    this.status = VisitStatus.booked,
    this.createdAt = 0,
    this.gatePass = '',
    this.customerUid = '',
    this.listingTitle = '',
    this.changedAt = 0,
    this.paymentMode = 'demo',
    this.paymentStatus = 'simulated',
    this.refundStatus = 'not_required',
    this.refundIssue = '',
    this.refundAmountPaise = 0,
    this.brokerEntitlementPaise,
    this.commissionPaise,
    this.gatewayFeePaise,
    this.settlementStatus = '',
    this.allocationPolicy = '',
    this.brokerAbsence = '',
    this.penaltyAppliedPaise = 0,
    this.penaltyVisitOwed = false,
    this.penaltyVisit = false,
  });

  final String id;
  final String listingId;
  final String customerName;
  final String customerPhone;

  /// Visit time (ms).
  final int at;
  final int fee;

  /// 4 digits the customer shows at the visit. The broker types it to get paid.
  final String code;
  final String status;
  final int createdAt;

  /// Gate pass the broker uploaded (file path / URL). The backend sends it to
  /// the customer on WhatsApp. Empty = not added yet.
  final String gatePass;

  /// Backend: the customer's login, so a deal can be started for them.
  final String customerUid;
  final String listingTitle;

  /// When the status last changed (ms); 0 = never (still booked, or older data).
  final int changedAt;
  final String paymentMode;
  final String paymentStatus;
  final String refundStatus;
  final String refundIssue;

  String get pendingRefundMessage {
    final amount = Tk2Store.moneyPaise(refundAmountPaise);
    if (paymentMode == 'live') {
      return refundIssue.isEmpty ? 'Your $amount refund is pending. Check status before retrying.'
          : 'Your $amount refund needs support review. Do not pay again.';
    }
    return switch (refundIssue) {
      'provider_access_denied' => 'Razorpay blocked the $amount Test refund. We will check again automatically. Do not pay again.',
      'review' => 'Support needs to check the $amount Test refund. Do not pay again.',
      _ => 'Your $amount refund is pending. We will check again automatically.',
    };
  }

  final int refundAmountPaise;
  final int? brokerEntitlementPaise, gatewayFeePaise, commissionPaise;
  final String settlementStatus;
  final String allocationPolicy, brokerAbsence;
  final int penaltyAppliedPaise;
  final bool penaltyVisitOwed, penaltyVisit;

  bool get grossPolicy => allocationPolicy == 'gross_visit_v2' || paymentMode == 'demo';
  bool get underReview => brokerAbsence == 'reported';
  // A late capture after an abandoned checkout also gets a full refund.
  // It never creates a broker penalty.
  bool get automaticRefund => (paymentMode == 'test' || paymentMode == 'live') && grossPolicy &&
      status == VisitStatus.cancelled && !penaltyVisitOwed;
  int get regularSharePaise => fee * 95;
  String get adjustmentLabel {
    if (penaltyVisit) return 'Free visit · You earned ₹0. The tenant paid the normal fee.';
    if (penaltyAppliedPaise > 0) return '${Tk2Store.moneyPaise(penaltyAppliedPaise)} deducted for a previous cancellation.';
    if (penaltyVisitOwed) return 'This cancellation added one free visit. Check Plan for your current balance.';
    if (automaticRefund) return 'Checkout did not complete in time. No free visit was charged.';
    return '';
  }

  String get liveShareLabel {
    if (status == VisitStatus.cancelled) return refundStatus == 'processed' ? 'Refund processed' : 'Cancelled';
    if (brokerEntitlementPaise == null) return 'Share pending';
    final share = Tk2Store.moneyPaise(brokerEntitlementPaise!);
    if (brokerEntitlementPaise == 0) return 'Your share · ₹0';
    final state = settlementStatus.isEmpty ? 'pending' : settlementStatus.replaceAll('_', ' ');
    return 'Your share · $share · $state';
  }

  String get testAllocationLabel => penaltyVisit ? 'Free visit · ₹0 earnings' : settlementStatus == 'fee_pending' || brokerEntitlementPaise == null
      ? 'Test allocation pending'
      : 'Test allocation · ${Tk2Store.moneyPaise(brokerEntitlementPaise!)}';

  /// When the visit ended (done, cancelled…), for payments and notifications.
  int get endedAt => changedAt > 0 ? changedAt : (status == VisitStatus.done || status == VisitStatus.noShow ? at : createdAt);

  bool get upcoming => status == VisitStatus.booked;

  /// held · released · half (customer did not come) · refunded · kept (late cancel)
  String get feeStatus => paymentMode == 'pilot' ? 'pilot' : refundStatus == 'pending' ? 'refundPending' : refundStatus == 'failed' ? 'refundReview' : switch (status) {
    VisitStatus.done => 'released',
    VisitStatus.noShow => 'half',
    VisitStatus.customerCancelled when grossPolicy => 'half',
    VisitStatus.customerCancelledLate => grossPolicy ? 'half' : 'kept',
    VisitStatus.cancelled || VisitStatus.customerCancelled => 'refunded',
    _ => 'held',
  };

  int get brokerSharePaise => paymentMode != 'demo' ? brokerEntitlementPaise ?? 0 : switch (status) {
    VisitStatus.done => penaltyVisit ? 0 : regularSharePaise,
    VisitStatus.noShow || VisitStatus.customerCancelled => fee * 50,
    _ => 0,
  };

  int get customerRefundPaise => paymentMode != 'demo' ? refundAmountPaise : switch (status) {
    VisitStatus.cancelled => fee * 100,
    VisitStatus.customerCancelled || VisitStatus.noShow => fee * 10,
    _ => 0,
  };

  int get earlyRefundPaise => grossPolicy ? fee * 10 : fee * 98;
  bool inRefundWindow(DateTime now) => grossPolicy ||
      now.millisecondsSinceEpoch < createdAt + const Duration(minutes: 5).inMilliseconds;

  /// The visit code works from 24 hours before to 24 hours after the visit time.
  static const codeWindow = Duration(hours: 24);

  bool codeWorks(DateTime now) {
    final t = DateTime.fromMillisecondsSinceEpoch(at);
    return !now.isBefore(t.subtract(codeWindow)) && !now.isAfter(t.add(codeWindow));
  }

  Tk2Visit withStatus(String next, {DateTime? now}) => _copy(status: next, changedAt: (now ?? DateTime.now()).millisecondsSinceEpoch);

  Tk2Visit _copy({String? status, String? gatePass, String? code, int? changedAt,
    bool? penaltyVisit, bool? penaltyVisitOwed}) => Tk2Visit(
    id: id,
    listingId: listingId,
    customerName: customerName,
    customerPhone: customerPhone,
    at: at,
    fee: fee,
    code: code ?? this.code,
    status: status ?? this.status,
    createdAt: createdAt,
    gatePass: gatePass ?? this.gatePass,
    customerUid: customerUid,
    listingTitle: listingTitle,
    changedAt: changedAt ?? this.changedAt,
    paymentMode: paymentMode,
    paymentStatus: paymentStatus,
    refundStatus: refundStatus,
    refundIssue: refundIssue,
    refundAmountPaise: refundAmountPaise,
    brokerEntitlementPaise: brokerEntitlementPaise,
    commissionPaise: commissionPaise,
    gatewayFeePaise: gatewayFeePaise,
    settlementStatus: settlementStatus,
    allocationPolicy: allocationPolicy, brokerAbsence: brokerAbsence,
    penaltyAppliedPaise: penaltyAppliedPaise,
    penaltyVisitOwed: penaltyVisitOwed ?? this.penaltyVisitOwed, penaltyVisit: penaltyVisit ?? this.penaltyVisit,
  );

  Map<String, Object?> toJson() => {
    'id': id,
    'listingId': listingId,
    'customerName': customerName,
    'customerPhone': customerPhone,
    'at': at,
    'fee': fee,
    'code': code,
    'status': status,
    'createdAt': createdAt,
    'gatePass': gatePass,
    'customerUid': customerUid,
    if (listingTitle.isNotEmpty) 'listingTitle': listingTitle,
    'changedAt': changedAt,
    'paymentMode': paymentMode,
    'paymentStatus': paymentStatus,
    'refundStatus': refundStatus,
    if (refundIssue.isNotEmpty) 'refundIssue': refundIssue,
    'refundAmountPaise': refundAmountPaise,
    'brokerEntitlementPaise': brokerEntitlementPaise,
    'commissionPaise': commissionPaise,
    'gatewayFeePaise': gatewayFeePaise,
    'settlementStatus': settlementStatus,
    'allocationPolicy': allocationPolicy, 'brokerAbsence': brokerAbsence,
    'penaltyAppliedPaise': penaltyAppliedPaise,
    'penaltyVisitOwed': penaltyVisitOwed, 'penaltyVisit': penaltyVisit,
  };

  factory Tk2Visit.fromJson(Map<String, dynamic> json) => Tk2Visit(
    id: json['id'] as String? ?? '',
    listingId: json['listingId'] as String? ?? '',
    customerName: json['customerName'] as String? ?? '',
    customerPhone: json['customerPhone'] as String? ?? '',
    at: (json['at'] as num?)?.toInt() ?? 0,
    fee: (json['fee'] as num?)?.toInt() ?? 0,
    code: json['code'] as String? ?? '',
    status: json['status'] as String? ?? VisitStatus.booked,
    createdAt: (json['createdAt'] as num?)?.toInt() ?? 0,
    gatePass: json['gatePass'] as String? ?? '',
    customerUid: json['customerUid'] as String? ?? '',
    listingTitle: json['listingTitle'] as String? ?? '',
    changedAt: (json['changedAt'] as num?)?.toInt() ?? 0,
    paymentMode: json['paymentMode'] as String? ?? 'demo',
    paymentStatus: json['paymentStatus'] as String? ?? 'simulated',
    refundStatus: json['refundStatus'] as String? ?? 'not_required',
    refundIssue: json['refundIssue'] as String? ?? '',
    refundAmountPaise: (json['refundAmountPaise'] as num?)?.toInt() ?? 0,
    brokerEntitlementPaise: (json['brokerEntitlementPaise'] as num?)?.toInt(),
    commissionPaise: (json['commissionPaise'] as num?)?.toInt(),
    gatewayFeePaise: (json['gatewayFeePaise'] as num?)?.toInt(),
    settlementStatus: json['settlementStatus'] as String? ?? '',
    allocationPolicy: json['allocationPolicy'] as String? ?? '',
    brokerAbsence: json['brokerAbsence'] as String? ?? '',
    penaltyAppliedPaise: (json['penaltyAppliedPaise'] as num?)?.toInt() ?? 0,
    penaltyVisitOwed: json['penaltyVisitOwed'] == true, penaltyVisit: json['penaltyVisit'] == true,
  );
}

/// A property taken off the market (rented out, tie-up ended…). It is kept,
/// and the broker is reminded 10 months later to check if it is free again.
class Tk2Inactive {
  const Tk2Inactive({required this.reason, required this.since, required this.remindAt, this.note = '', this.rentStart});

  final String reason;
  final String note;

  /// When the broker turned it off (ms).
  final int since;

  /// Rent start date when it was rented out (ms); the 10 months count from here.
  final int? rentStart;

  /// When to remind the broker (ms).
  final int remindAt;

  static const reasons = [
    'Rented out by me',
    'Rented out by someone else',
    'Owner cancelled the tie-up',
    'Owner is using it',
    'Being sold or repaired',
    'Other reason',
  ];

  /// Set by the app when a tenant pays the token (not in the broker's list of reasons).
  static const blocked = 'Blocked with a token';

  static bool isRented(String reason) => reason.startsWith('Rented out');

  /// Same day, 10 months later (end of month when the day does not exist).
  static DateTime tenMonthsAfter(DateTime d) {
    final last = DateTime(d.year, d.month + 11, 0).day;
    return DateTime(d.year, d.month + 10, d.day > last ? last : d.day, d.hour, d.minute);
  }

  bool due(DateTime now) => !now.isBefore(DateTime.fromMillisecondsSinceEpoch(remindAt));

  Tk2Inactive remindLater(DateTime now) =>
      Tk2Inactive(reason: reason, note: note, since: since, rentStart: rentStart, remindAt: tenMonthsAfter(now).millisecondsSinceEpoch);

  Map<String, Object?> toJson() => {'reason': reason, 'note': note, 'since': since, 'rentStart': rentStart, 'remindAt': remindAt};

  factory Tk2Inactive.fromJson(Map<String, dynamic> j) => Tk2Inactive(
    reason: j['reason'] as String? ?? '',
    note: j['note'] as String? ?? '',
    since: (j['since'] as num?)?.toInt() ?? 0,
    rentStart: (j['rentStart'] as num?)?.toInt(),
    remindAt: (j['remindAt'] as num?)?.toInt() ?? 0,
  );
}

class Tk2Store extends ChangeNotifier {
  Tk2Store._([this._brokerUid]);
  final String? _brokerUid;
  factory Tk2Store.brokerSession(String uid) {
    if (uid.isEmpty) throw StateError('Agent session required.');
    return Tk2Store._(uid);
  }
  static final instance = Tk2Store._();

  /// For tests: a fresh store.
  @visibleForTesting
  factory Tk2Store.forTest() => Tk2Store._();

  String get _key => Tk2Cloud.localKey(_brokerUid == null ? 'tk2_store_v1' : 'tk2_store_v1.$_brokerUid');

  /// Backend sync (null in the demo build and in tests). Set by the app at start.
  Tk2Sync? sync;

  String brokerName = '';
  String brokerPhone = '';

  /// Token the broker usually asks for. Filled in for every new property
  /// (each property can change it). Set at sign-up and in Profile.
  int defaultToken = defaultTokenStart;

  /// The broker has chosen his usual token (with his first property, or in
  /// Profile). Until then the property form asks for it in full.
  bool tokenSet = false;
  static const defaultTokenStart = 15000;
  static const maxToken = 999999;

  /// People the broker has sent properties to (name, phone).
  final List<({String name, String phone, String email})> _contacts = [];
  final List<Tk2Listing> _listings = [];
  final List<Tk2Visit> _visits = [];
  final List<Tk2Tenant> _tenants = [];
  String recordOwner = '';
  final _pendingRecords = <String, int>{};
  int _revision = 0;
  Iterable<String> get pendingRecords => _pendingRecords.keys;
  int? recordRevision(String key) => _pendingRecords[key];

  Future<void> bindRecords(String uid, String phone, {bool emailLogin = false}) async {
    if (uid.isEmpty || (phone.isEmpty && !emailLogin) || (_brokerUid != null && uid != _brokerUid)) throw StateError('Phone login required');
    final digits = RegExp(r'[^0-9]');
    final matchingPhone = brokerPhone.replaceAll(digits, '') == phone.replaceAll(digits, '');
    if (recordOwner.isNotEmpty ? recordOwner != uid : !matchingPhone) {
      await forgetDevice();
    }
    recordOwner = uid;
    await _save();
  }

  void _changed(String kind, String id) {
    if (recordOwner.isNotEmpty) _pendingRecords['$kind/$id'] = ++_revision;
  }

  Future<void> acknowledgeRecord(String key, int? revision) async {
    if (_pendingRecords[key] != revision || revision == null) return;
    _pendingRecords.remove(key);
    await _save();
  }

  Map<String, Map<String, Object?>> recordRows(String kind) => switch (kind) {
    'tenants' => {for (final t in _tenants) t.id: t.toJson()},
    'managed' => {for (final m in _managed) m.id: m.toJson()},
    'tasks' => {for (final t in _planTasks) t.id: t.toJson()},
    _ => throw ArgumentError.value(kind),
  };

  void applyRecords(String kind, Map<String, Map<String, dynamic>?> rows) {
    void merge<T>(List<T> items, String Function(T) id, T Function(Map<String, dynamic>) parse) {
      final next = {for (final item in items) id(item): item};
      for (final entry in rows.entries) {
        if (_pendingRecords.containsKey('$kind/${entry.key}')) continue;
        final data = entry.value;
        if (data == null) {
          next.remove(entry.key);
        } else {
          if (data['id'] != entry.key) throw FormatException('Record ID mismatch');
          next[entry.key] = parse(data);
        }
      }
      items..clear()..addAll(next.values);
    }
    switch (kind) {
      case 'tenants': merge(_tenants, (t) => t.id, Tk2Tenant.fromJson);
      case 'managed': merge(_managed, (m) => m.id, Tk2Managed.fromJson);
      case 'tasks': merge(_planTasks, (t) => t.id, Tk2PlanTask.fromJson);
      default: throw ArgumentError.value(kind);
    }
    unawaited(_save());
  }
  bool _loaded = false;

  /// True right after the broker's first own property replaced the sample.
  bool sampleJustRemoved = false;

  bool get loaded => _loaded;
  bool get hasName => brokerName.trim().isNotEmpty;

  /// Own properties, newest first. Empty → the home shows the example.
  List<Tk2Listing> get listings => List.unmodifiable(_listings);
  List<Tk2Listing> get shown => _listings.isEmpty ? [Tk2Listing.example] : listings;
  List<Tk2Visit> get visits => List.unmodifiable(_visits);

  List<Tk2Visit> get upcoming => _visits.where((v) => v.upcoming).toList()..sort((a, b) => a.at.compareTo(b.at));
  List<Tk2Visit> get past => _visits.where((v) => !v.upcoming).toList()..sort((a, b) => b.at.compareTo(a.at));
  // Cloud test allocations and unverified pilot records are not bank receipts.
  int get heldTotal => _visits.where((v) => v.paymentMode == 'demo' && v.feeStatus == 'held').fold(0, (sum, v) => sum + v.fee);
  // The server applies penalties transactionally. Derive the preview from
  // the broker's synced history, including any consecutive cancellations.
  int get freeVisitsDue => max(0, _visits.where((v) => v.penaltyVisitOwed).length -
      _visits.where((v) => v.penaltyVisit).length);
  int get releasedTotalPaise => _visits.where((v) => v.paymentMode == 'demo').fold(0, (sum, v) => sum + v.brokerSharePaise);

  Tk2Listing? listing(String id) {
    for (final l in _listings) {
      if (l.id == id) return l;
    }
    return id == Tk2Listing.example.id ? Tk2Listing.example : null;
  }

  List<Tk2Visit> visitsFor(String listingId) => _visits.where((v) => v.listingId == listingId).toList()..sort((a, b) => b.at.compareTo(a.at));

  Future<void> load() async {
    if (_loaded) return;
    final prefs = await SharedPreferences.getInstance();
    language = prefs.getString(_languageKey) ?? '';
    final raw = prefs.getString(_key);
    if (raw != null) {
      try {
        final json = jsonDecode(raw) as Map<String, dynamic>;
        recordOwner = json['recordOwner'] as String? ?? '';
        for (final k in (json['pendingRecords'] as List? ?? const []).whereType<String>()) {
          if (RegExp(r'^(tenants|tasks|managed)/[A-Za-z0-9_-]{1,128}$').hasMatch(k)) {
            _pendingRecords[k] = ++_revision;
          }
        }
        brokerName = json['brokerName'] as String? ?? '';
        _contacts
          ..clear()
          ..addAll([
            for (final c in (json['contacts'] as List? ?? const []))
              if (c is Map) (name: c['name'] as String? ?? '', phone: c['phone'] as String? ?? '', email: c['email'] as String? ?? ''),
          ]);
        brokerPhone = json['brokerPhone'] as String? ?? '';
        defaultToken = (json['defaultToken'] as num?)?.toInt() ?? defaultTokenStart;
        // Older saves chose it at sign-up.
        tokenSet = json['tokenSet'] as bool? ?? brokerName.isNotEmpty;
        _inactive
          ..clear()
          ..addAll({
            for (final e in (json['inactive'] as Map? ?? const {}).entries)
              if (e.value is Map) e.key as String: Tk2Inactive.fromJson(Map<String, dynamic>.from(e.value as Map)),
          });
        account
          ..clear()
          ..addAll(Map<String, dynamic>.from(json['account'] as Map? ?? const {}));
        _listings
          ..clear()
          ..addAll([
            for (final l in (json['listings'] as List? ?? const []))
              if (l is Map) Tk2Listing.fromJson(Map<String, dynamic>.from(l)),
          ]);
        _deals
          ..clear()
          ..addAll([
            for (final d in (json['deals'] as List? ?? const []))
              if (d is Map) Tk2Deal.fromJson(Map<String, dynamic>.from(d)),
          ]);
        playbooks
          ..clear()
          ..addAll({for (final e in (json['playbooks'] as Map? ?? const {}).entries) e.key as String: List<dynamic>.from(e.value as List)});
        _visits
          ..clear()
          ..addAll([
            for (final v in (json['visits'] as List? ?? const []))
              if (v is Map) Tk2Visit.fromJson(Map<String, dynamic>.from(v)),
          ]);
        _tenants
          ..clear()
          ..addAll([
            for (final t in (json['tenants'] as List? ?? const []))
              if (t is Map) Tk2Tenant.fromJson(Map<String, dynamic>.from(t)),
          ]);
        _applyManagement(json);
        notesReadBefore = (json['notesReadBefore'] as num?)?.toInt() ?? 0;
        notesRead
          ..clear()
          ..addAll([for (final n in (json['notesRead'] as List? ?? const [])) '$n']);
        notesMuted
          ..clear()
          ..addAll([for (final n in (json['notesMuted'] as List? ?? const [])) '$n']);
      } catch (_) {
        // A broken save starts fresh rather than crashing the app.
      }
    }
    _loaded = true;
    notifyListeners();
  }

  Future<void> _save() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(
      _key,
      jsonEncode({
        'recordOwner': recordOwner,
        'pendingRecords': _pendingRecords.keys.toList(),
        'brokerName': brokerName,
        'contacts': [
          for (final c in _contacts) {'name': c.name, 'phone': c.phone, 'email': c.email},
        ],
        'brokerPhone': brokerPhone,
        'defaultToken': defaultToken,
        'tokenSet': tokenSet,
        'account': account,
        'inactive': {for (final e in _inactive.entries) e.key: e.value.toJson()},
        'listings': [for (final l in _listings) l.toJson()],
        'visits': [for (final v in _visits) v.toJson()],
        'deals': [for (final d in _deals) d.toJson()],
        'tenants': [for (final t in _tenants) t.toJson()],
        'playbooks': playbooks,
        ..._managementJson(),
        'notesReadBefore': notesReadBefore,
        'notesRead': notesRead.toList(),
        'notesMuted': notesMuted.toList(),
      }),
    );
    if (_pendingRecords.isNotEmpty) sync?.records?.flush();
    notifyListeners();
  }

  // ------------------------------------------------------------- management

  /// What the app reminds the broker about (Profile → Reminders).
  Tk2Reminders reminders = const Tk2Reminders();

  /// My Properties: houses the owner signed us to manage.
  final List<Tk2Managed> _managed = [];

  /// Managed houses, newest first.
  List<Tk2Managed> get managed => [..._managed]..sort((a, b) => b.createdAt.compareTo(a.createdAt));
  Tk2Managed? managedHouse(String id) => _managed.where((m) => m.id == id).firstOrNull;

  /// The managed house made from this property, if any.
  Tk2Managed? managedFor(String listingId) => listingId.isEmpty ? null : _managed.where((m) => m.listingId == listingId).firstOrNull;

  Map<String, Object?> _managementJson() => {
    'reminders': reminders.toJson(),
    'managed': [for (final m in _managed) m.toJson()],
    'planTasks': [for (final t in _planTasks) t.toJson()],
    'notify': notify.toJson(),
  };

  void _applyManagement(Map<String, dynamic> j) {
    reminders = j['reminders'] is Map ? Tk2Reminders.fromJson(Map<String, dynamic>.from(j['reminders'] as Map)) : const Tk2Reminders();
    _managed
      ..clear()
      ..addAll([
        for (final m in (j['managed'] as List? ?? const []))
          if (m is Map) Tk2Managed.fromJson(Map<String, dynamic>.from(m)),
      ]);
    _planTasks
      ..clear()
      ..addAll([
        for (final t in (j['planTasks'] as List? ?? const []))
          if (t is Map) Tk2PlanTask.fromJson(Map<String, dynamic>.from(t)),
      ]);
    notify = j['notify'] is Map ? Tk2Notify.fromJson(Map<String, dynamic>.from(j['notify'] as Map)) : const Tk2Notify();
  }

  // ------------------------------------------------------------------- plan

  /// Tasks the broker added himself (Plan tab).
  final List<Tk2PlanTask> _planTasks = [];
  List<Tk2PlanTask> get planTasks => List.unmodifiable(_planTasks);

  /// Profile → Notifications.
  Tk2Notify notify = const Tk2Notify();

  /// Adds a task (empty id) or saves changes to one.
  Future<Tk2PlanTask> savePlanTask(Tk2PlanTask t) async {
    final out = t.id.isEmpty
        ? Tk2PlanTask.fromJson({...t.toJson(), 'id': _id('pt'), 'createdAt': DateTime.now().millisecondsSinceEpoch})
        : t;
    final i = _planTasks.indexWhere((x) => x.id == out.id);
    if (i < 0) {
      _planTasks.add(out);
    } else {
      _planTasks[i] = out;
    }
    _changed('tasks', out.id);
    await _save();
    return out;
  }

  Future<void> removePlanTask(String id) {
    _planTasks.removeWhere((t) => t.id == id);
    _changed('tasks', id);
    return _save();
  }

  Future<void> saveNotify(Tk2Notify n) {
    notify = n;
    sync?.profile();
    return _save();
  }

  Future<void> saveReminders(Tk2Reminders r) {
    reminders = r;
    sync?.profile();
    return _save();
  }

  /// Adds a managed house (empty id) or saves changes to one.
  Future<Tk2Managed> saveManaged(Tk2Managed m, {DateTime? now}) async {
    final at = (now ?? DateTime.now()).millisecondsSinceEpoch;
    final Tk2Managed out;
    if (m.id.isEmpty) {
      final j = m.toJson()
        ..['id'] = _id('m')
        ..['createdAt'] = at;
      out = Tk2Managed.fromJson(j).addWork(Tk2Work(at: at, kind: 'start', text: 'Owner signed us as property manager.'));
      _managed.add(out);
    } else {
      out = m;
      final i = _managed.indexWhere((x) => x.id == m.id);
      if (i < 0) {
        _managed.add(m);
      } else {
        _managed[i] = m;
      }
    }
    _changed('managed', out.id);
    await _save();
    return out;
  }

  Future<void> removeManaged(String id) {
    _managed.removeWhere((m) => m.id == id);
    _changed('managed', id);
    return _save();
  }

  // ---------------------------------------------------------------- tenants

  /// App language chosen after the welcome screen ('' = not chosen yet).
  /// Kept when the broker signs out, like a phone setting.
  String language = '';

  static const _languageKey = 'tk2_language';

  Future<void> setLanguage(String code) async {
    language = code;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_languageKey, code);
    notifyListeners();
  }

  /// The agent's own tenants (typed in by the agent), newest first.
  List<Tk2Tenant> get tenants => [..._tenants]..sort((a, b) => b.createdAt.compareTo(a.createdAt));
  Tk2Tenant? tenant(String id) => _tenants.where((t) => t.id == id).firstOrNull;

  /// Add a new tenant (empty id) or save changes to one.
  Future<Tk2Tenant> saveTenant(Tk2Tenant t) async {
    final now = DateTime.now().millisecondsSinceEpoch;
    final Tk2Tenant out;
    if (t.id.isEmpty) {
      out = Tk2Tenant.fromJson({...t.toJson(), 'id': _id('t'), 'createdAt': now, 'updatedAt': now});
      _tenants.add(out);
    } else {
      out = t.copyWith(updatedAt: now);
      final at = _tenants.indexWhere((x) => x.id == t.id);
      if (at < 0) {
        _tenants.add(out);
      } else {
        _tenants[at] = out;
      }
    }
    _changed('tenants', out.id);
    await _save();
    return out;
  }

  /// The tenant filled the link [linkId]: their answers fill their card.
  /// A link the broker cancelled (or a removed tenant) is ignored.
  Future<void> takeTenantAnswers(String linkId, Map<String, dynamic> answers) async {
    final at = _tenants.indexWhere((t) => t.linkId == linkId);
    if (at < 0 || !_tenants[at].linkWaiting) return;
    final t = _tenants[at];
    final now = DateTime.now().millisecondsSinceEpoch;
    _tenants[at] = t.withAnswers(answers).copyWith(
      updatedAt: now,
      notes: [...t.notes, (at: now, text: '${t.firstName} filled their home search')],
    );
    _changed('tenants', t.id);
    await _save();
  }

  Future<void> removeTenant(String id) async {
    _tenants.removeWhere((t) => t.id == id);
    _changed('tenants', id);
    await _save();
  }

  /// Remember that [listingId] was sent to the tenant with this phone number.
  Future<void> markShared(String phone, String listingId) async {
    final key = phone.replaceAll(RegExp(r'\D'), '');
    var changed = false;
    for (var i = 0; i < _tenants.length; i++) {
      final t = _tenants[i];
      if (t.phone.replaceAll(RegExp(r'\D'), '') != key || t.shared.contains(listingId)) continue;
      _tenants[i] = t.copyWith(shared: [...t.shared, listingId]);
      _changed('tenants', t.id);
      changed = true;
    }
    if (changed) await _save();
  }

  // ------------------------------------------------------------------ deals

  final List<Tk2Deal> _deals = [];

  /// Finalised houses (token onwards), newest first.
  List<Tk2Deal> get deals => List.unmodifiable(_deals);
  Tk2Deal? deal(String id) => _deals.where((d) => d.id == id).firstOrNull;
  Tk2Deal? dealFor(String listingId) => _deals.where((d) => d.listingId == listingId && d.ended == null).firstOrNull;

  /// Society move-in steps a broker has written, by society name (lower case).
  /// Reused for every tenant moving into that society.
  final Map<String, List<dynamic>> playbooks = {};

  /// Starts a deal for [tenant] on a house. Money is fixed here from the
  /// listing. [paid] = the tenant has just paid the token (web); the broker
  /// can also start one and the tenant pays from their link.
  Future<Tk2Deal> startDeal(
    Tk2Listing l, {
    required String tenantName,
    required String tenantPhone,
    bool paid = false,
    String tenantUid = '',
    DateTime? now,
  }) async {
    if (sync != null) throw StateError('Deal creation is unavailable during the staging pilot');
    final existing = dealFor(l.id);
    if (existing != null) return existing;
    final at = (now ?? DateTime.now()).millisecondsSinceEpoch;
    final d = Tk2Deal(
      id: tenantUid.isEmpty ? _id('d') : '${tenantUid}_${l.id}',
      listingId: l.id,
      title: l.publicTitle,
      tenantName: tenantName.trim(),
      tenantPhone: tenantPhone.trim(),
      ownerName: l.ownerName,
      ownerPhone: l.ownerPhone,
      brokerName: brokerName,
      brokerPhone: brokerPhone,
      brokerUid: sync?.brokerUidFor(l.id) ?? '',
      tenantUid: tenantUid,
      token: l.tokenOr(defaultToken),
      rent: l.rent,
      deposit: l.deposit,
      brokerage: l.brokerage,
      ownerBrokerage: l.ownerBrokerage,
      maintenance: l.maintenanceIncluded ? 0 : l.maintenance,
      createdAt: at,
      t: paid ? {'tokenPaid': true, 'tokenAt': at} : null,
    );
    _deals.insert(0, d);
    await _save();
    await _block(d);
    return d;
  }

  /// A paid token takes the house off the market (shared links stop working);
  /// a broken deal puts it back.
  Future<void> _block(Tk2Deal d) async {
    if (listing(d.listingId) == null || listing(d.listingId)!.sample) return;
    final blocked = d.t['tokenPaid'] == true && d.ended == null;
    if (blocked && isActive(d.listingId)) {
      await deactivate(d.listingId, reason: Tk2Inactive.blocked, note: 'Token paid by ${d.tenantName}');
    } else if (!blocked && inactive(d.listingId)?.reason == Tk2Inactive.blocked) {
      await activate(d.listingId);
    }
  }

  /// Saves what [role] just did on a deal (only that person's part is sent to the backend).
  Future<void> saveDeal(Tk2Deal d, DealRole role) async {
    if (!_deals.contains(d)) _deals.insert(0, d);
    await _save();
    sync?.dealPart(d, role);
    if (role != DealRole.owner) await _block(d);
  }

  /// A deal opened from a link, or arriving from the backend.
  Future<void> putDeal(Tk2Deal d) async {
    _deals
      ..removeWhere((x) => x.id == d.id)
      ..insert(0, d);
    await _save();
  }

  /// Backend → this device.
  void applyDeals(List<Tk2Deal> deals, {bool block = false}) {
    _deals
      ..clear()
      ..addAll(deals..sort((a, b) => b.createdAt.compareTo(a.createdAt)));
    _save();
    if (block) {
      for (final d in deals) {
        _block(d);
      }
    }
  }

  /// The deal broke before signing. [by] = 'owner' or 'tenant'; the token
  /// follows [Tk2Deal.tokenSplit] and the house goes back on the market.
  Future<void> endDeal(Tk2Deal d, String by) {
    d.b.addAll({'ended': by, 'endedAt': DateTime.now().millisecondsSinceEpoch});
    return saveDeal(d, DealRole.broker);
  }

  // ------------------------------------------------------- notifications

  // Session-only. Supplied by the authenticated bank gate, never by sync.
  int? bankVerifiedAtMs;

  /// Everything up to this time (ms) is read ("Mark all as read").
  int notesReadBefore = 0;

  /// Single notifications opened since then.
  final Set<String> notesRead = {};

  /// Kinds the broker turned off (no badge, no phone alerts): visits · money · deals · houses.
  final Set<String> notesMuted = {};

  Future<void> readNote(String id) {
    notesRead.add(id);
    return _save();
  }

  Future<void> readAllNotes({DateTime? now}) {
    notesReadBefore = (now ?? DateTime.now()).millisecondsSinceEpoch;
    notesRead.clear();
    return _save();
  }

  Future<void> muteNotes(String kind, {required bool off}) {
    off ? notesMuted.add(kind) : notesMuted.remove(kind);
    return _save();
  }

  /// Keeps a society's steps for the next tenant moving in there.
  Future<void> savePlaybook(String society, List<dynamic> steps) {
    playbooks[society.trim().toLowerCase()] = steps;
    sync?.playbook(society.trim(), steps);
    return _save();
  }

  /// Profile details for the main app's account screens (email, city, bank,
  /// RERA…). Name and phone live in [brokerName] / [brokerPhone].
  final Map<String, dynamic> account = {};

  /// Saves profile changes from the account screens.
  Future<void> saveAccount(Map<String, dynamic> details) {
    account.addAll(details);
    final name = details['displayName'];
    if (name is String && name.trim().isNotEmpty) brokerName = name.trim();
    sync?.profile();
    return _save();
  }

  /// Profile as saved in the backend (tk2Brokers/{uid}).
  Map<String, Object?> profileJson({bool includeRecords = true}) => {
    'name': brokerName,
    'phone': brokerPhone,
    'defaultToken': defaultToken,
    'tokenSet': tokenSet,
    'account': account,
    'contacts': [
      for (final c in _contacts) {'name': c.name, 'phone': c.phone, 'email': c.email},
    ],
    if (includeRecords) ..._managementJson() else ...{
      'reminders': reminders.toJson(),
      'notify': notify.toJson(),
    },
  };

  /// Backend → this device: the broker's saved profile.
  void applyProfile(Map<String, dynamic> j) {
    brokerName = j['name'] as String? ?? brokerName;
    brokerPhone = j['phone'] as String? ?? brokerPhone;
    defaultToken = (j['defaultToken'] as num?)?.toInt() ?? defaultToken;
    tokenSet = j['tokenSet'] as bool? ?? (brokerName.isNotEmpty && j['defaultToken'] is num);
    account
      ..clear()
      ..addAll(Map<String, dynamic>.from(j['account'] as Map? ?? const {}));
    _contacts
      ..clear()
      ..addAll([
        for (final c in (j['contacts'] as List? ?? const []))
          if (c is Map) (name: c['name'] as String? ?? '', phone: c['phone'] as String? ?? '', email: c['email'] as String? ?? ''),
      ]);
    // Older profiles have no management part yet: keep what this phone has.
    if (j.containsKey('managed') || j.containsKey('reminders')) {
      if (recordOwner.isEmpty) {
        _applyManagement(j);
      } else {
        final local = _managementJson();
        List<Object?> combined(String kind, String field) {
          final current = local[field] as List;
          final ids = current.map((item) => item['id']).toSet();
          return [
            ...current,
            if (j['recordSchema'] != 1)
              for (final row in (j[field] as List? ?? const []).whereType<Map>())
                if (!ids.contains(row['id']) && !_pendingRecords.containsKey('$kind/${row['id']}')) row,
          ];
        }
        _applyManagement({...j, 'managed': combined('managed', 'managed'), 'planTasks': combined('tasks', 'planTasks')});
      }
    }
    _save();
  }

  /// Backend → this device: listings and off-market notes. Listings still
  /// uploading ([keep]) stay as they are on this device.
  /// [sentAt]: when each house was last written on the server.
  void applyListings(List<Tk2Listing> listings, Map<String, Tk2Inactive> off, {Set<String> keep = const {}, Map<String, int> sentAt = const {}, DateTime? now}) {
    final local = {for (final l in _listings) l.id: l};
    // An owner sent this house in the last day and it is new on this phone:
    // tell the agent.
    final since = (now ?? DateTime.now()).subtract(const Duration(days: 1)).millisecondsSinceEpoch;
    newOwnerHouses.addAll([for (final l in listings) if (!local.containsKey(l.id) && needsReview(l) && (sentAt[l.id] ?? 0) >= since) l.id]);
    _listings
      ..clear()
      ..addAll([for (final l in listings) keep.contains(l.id) ? local[l.id] ?? l : l]);
    for (final id in keep) {
      if (!_listings.any((l) => l.id == id) && local[id] != null) _listings.insert(0, local[id]!);
    }
    _inactive
      ..clear()
      ..addAll(off);
    _save();
  }

  /// Backend → this device: visits (broker: theirs; tenant web: own).
  void applyVisits(List<Tk2Visit> visits, {DateTime? now}) {
    // Booked in the last day and not on this phone yet: tell the broker.
    final since = (now ?? DateTime.now()).subtract(const Duration(days: 1)).millisecondsSinceEpoch;
    final had = {for (final v in _visits) v.id};
    newVisits.addAll([for (final v in visits) if (v.upcoming && !had.contains(v.id) && v.createdAt >= since) v]);
    // The tenant's code may arrive a moment after the visit: keep the one we have.
    final codes = {for (final v in _visits) v.id: v.code};
    _visits
      ..clear()
      ..addAll([for (final v in visits) v.code.isEmpty && (codes[v.id] ?? '').isNotEmpty ? v._copy(code: codes[v.id]) : v]);
    _save();
  }

  /// Houses owners just sent, until the agent's app rings for them.
  final List<String> newOwnerHouses = [];

  /// The owner filled this house in and the agent has not checked it yet. Only
  /// then is it reviewed before sharing. Houses already sent to a tenant, or
  /// with a brokerage (only the agent can set one), were checked before this
  /// was recorded.
  bool needsReview(Tk2Listing l) =>
      l.fromOwner && !l.reviewed && l.brokeragePayer == 'None' && !_tenants.any((t) => t.shared.contains(l.id));

  /// Visits customers just booked, until the broker app rings for them.
  final List<Tk2Visit> newVisits = [];

  /// After upload: photo files become web addresses.
  void replacePhotos(String id, List<String> photos) {
    final at = _listings.indexWhere((l) => l.id == id);
    if (at < 0) return;
    _listings[at] = _listings[at].copyWith(photos: photos);
    _save();
  }

  /// Log out: the backend keeps everything; this device forgets it.
  Future<void> signOut() async {
    await sync?.unregisterReminders();
    sync?.stop();
    await Tk2Cloud.signOut();
    await _clearDevice();
  }

  /// Delete account: everything on this phone is wiped (and, with the
  /// backend on, the broker's listings and profile).
  Future<void> wipe({String? expectedUid}) async {
    final cloud = sync;
    if (cloud != null) {
      if (expectedUid == null || expectedUid.isEmpty || expectedUid != recordOwner) {
        throw StateError('Account changed');
      }
      await cloud.deleteAccount(expectedUid);
      if (recordOwner != expectedUid) return;
    }
    await _clearDevice();
  }

  /// A new or different account signs in on this phone: forget the last
  /// person's data (the backend keeps theirs).
  Future<void> forgetDevice() async {
    sync?.stop();
    await _clearDevice();
  }

  Future<void> _clearDevice() async {
    recordOwner = '';
    _pendingRecords.clear();
    // Houses being set up in the main app's "Onboard property" flow too.
    await PropertyOnboardingStore.instance.clear();
    bankVerifiedAtMs = null;
    notesReadBefore = 0;
    notesRead.clear();
    notesMuted.clear();
    brokerName = '';
    brokerPhone = '';
    defaultToken = defaultTokenStart;
    tokenSet = false;
    account.clear();
    _inactive.clear();
    _contacts.clear();
    _listings.clear();
    _visits.clear();
    _deals.clear();
    _tenants.clear();
    _managed.clear();
    _planTasks.clear();
    notify = const Tk2Notify();
    reminders = const Tk2Reminders();
    playbooks.clear();
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove(_key);
    notifyListeners();
  }

  Future<void> setBroker(String name, String phone) {
    brokerName = name.trim();
    brokerPhone = phone.trim();
    sync?.profile();
    return _save();
  }

  /// The broker's usual token (first property and Profile). Properties
  /// already saved keep their own amount.
  Future<void> setDefaultToken(int amount) {
    defaultToken = amount;
    tokenSet = true;
    sync?.profile();
    return _save();
  }

  /// Owner invite link for "Send link to owner" (saved as an invite when the
  /// backend is on).
  Future<String> ownerLink(String houseName, String ownerName, String recipient) async => tk2OwnerLink(
    brokerName,
    houseName,
    inviteId: await sync?.invite(houseName: houseName, ownerName: ownerName, recipient: recipient),
    ownerName: ownerName,
    ownerContact: recipient,
  );

  static String _id(String prefix) => '$prefix${DateTime.now().microsecondsSinceEpoch.toRadixString(36)}${Random().nextInt(999)}';

  /// Saves the house facts (from the shared "Add property" screens).
  Future<BrokerProperty> saveProperty(BrokerProperty property) async {
    final id = property.id.isEmpty ? _id('p') : property.id;
    final saved = BrokerProperty(
      id: id,
      name: property.name,
      address: property.address,
      rooms: property.rooms,
      floor: property.floor,
      totalFloors: property.totalFloors,
      furnishing: property.furnishing,
      sizeSqFt: property.sizeSqFt,
      facing: property.facing,
      carParking: property.carParking,
      bikeParking: property.bikeParking,
      flat: property.flat,
      society: property.society,
      area: property.area,
      city: property.city,
      inventory: property.inventory,
    );
    // Address parts feed the listing: flat stays private (door), the rest is public.
    final locality = [property.area, property.city].map((e) => e.trim()).where((e) => e.isNotEmpty).join(', ');
    final at = _listings.indexWhere((l) => l.id == id);
    if (at >= 0) {
      _listings[at] = _listings[at].copyWith(property: saved, door: property.flat, society: property.society, locality: locality);
    } else {
      sampleJustRemoved = _listings.isEmpty;
      _listings.insert(
        0,
        Tk2Listing(
          id: id,
          property: saved,
          door: property.flat,
          society: property.society,
          locality: locality,
          token: defaultToken,
          createdAt: DateTime.now().millisecondsSinceEpoch,
        ),
      );
    }
    await _save();
    sync?.listing(id);
    return saved;
  }

  /// The house open in the listing form (photo links leave it to the form).
  String? editingListing;

  /// Id of the photo-upload drop for [listingId], or null without the server.
  Future<String?> photoDropFor(String listingId, String title) async => sync?.photoDrop(listingId, title);

  Future<void> saveListing(Tk2Listing listing) async {
    final at = _listings.indexWhere((l) => l.id == listing.id);
    if (at < 0) return;
    _listings[at] = listing;
    await _save();
    sync?.listing(listing.id);
  }

  final Map<String, Tk2Inactive> _inactive = {};

  /// Off the market, with why and when; null = active.
  Tk2Inactive? inactive(String id) => _inactive[id];
  bool isActive(String id) => !_inactive.containsKey(id);

  /// Turn a property off. Rented out: 10 months from the rent start date;
  /// otherwise from today.
  Future<void> deactivate(String id, {required String reason, String note = '', DateTime? rentStart, DateTime? now}) {
    final today = now ?? DateTime.now();
    final from = Tk2Inactive.isRented(reason) && rentStart != null ? rentStart : today;
    _inactive[id] = Tk2Inactive(
      reason: reason,
      note: note.trim(),
      since: today.millisecondsSinceEpoch,
      rentStart: Tk2Inactive.isRented(reason) ? rentStart?.millisecondsSinceEpoch : null,
      remindAt: Tk2Inactive.tenMonthsAfter(from).millisecondsSinceEpoch,
    );
    sync?.listing(id);
    return _save();
  }

  /// Back on the market. Turning it off again starts a new 10-month count.
  Future<void> activate(String id) {
    _inactive.remove(id);
    sync?.listing(id);
    return _save();
  }

  /// "Still not available": ask again 10 months from now.
  Future<void> remindLater(String id, {DateTime? now}) {
    final i = _inactive[id];
    if (i == null) return Future.value();
    _inactive[id] = i.remindLater(now ?? DateTime.now());
    sync?.listing(id);
    return _save();
  }

  /// Off-market properties whose 10 months are up (the "check with the owner" updates).
  List<Tk2Listing> remindersDue([DateTime? now]) {
    final t = now ?? DateTime.now();
    return [
      for (final l in _listings)
        if (_inactive[l.id]?.due(t) ?? false) l,
    ];
  }

  Future<void> removeListing(String id) async {
    _inactive.remove(id);
    _listings.removeWhere((l) => l.id == id);
    await _save();
    sync?.removeListing(id);
  }

  void clearSampleNotice() => sampleJustRemoved = false;

  /// Tenants to send to: people who booked visits plus numbers added before (newest first, no repeats).
  List<({String name, String phone, String email})> get contacts {
    final seen = <String>{};
    final out = <({String name, String phone, String email})>[];
    for (final c in [
      for (final t in tenants) (name: t.name, phone: t.phone, email: t.email),
      ..._contacts.reversed,
      for (final v in _visits.reversed) (name: v.customerName, phone: v.customerPhone, email: '')]) {
      final key = c.phone.replaceAll(RegExp(r'\D'), '');
      if (key.isEmpty || !seen.add(key)) continue;
      out.add(c);
    }
    return out;
  }

  /// Send a property by any mix of WhatsApp, text message and email
  /// (demo: recorded here; the backend delivers them).
  Future<void> sendListing(
    String listingId, {
    required String name,
    required String phone,
    String email = '',
    required bool whatsapp,
    required bool sms,
    bool byEmail = false,
  }) async {
    final key = phone.replaceAll(RegExp(r'\D'), '');
    final old = _contacts.where((c) => c.phone.replaceAll(RegExp(r'\D'), '') == key).firstOrNull;
    _contacts.removeWhere((c) => c.phone.replaceAll(RegExp(r'\D'), '') == key);
    _contacts.add((name: name.trim(), phone: phone.trim(), email: email.trim().isNotEmpty ? email.trim() : old?.email ?? ''));
    sync?.profile();
    await markShared(phone, listingId);
    await _save();
  }

  /// Web app: keep the listing that came in the shared link (replaces an older copy).
  Future<void> putListing(Tk2Listing l) async {
    _listings.removeWhere((x) => x.id == l.id);
    _listings.insert(0, l);
    await _save();
  }

  /// Cloud bookings are created only by a server-verified capture (or free fee).
  Future<Tk2Visit> bookVisit({required String listingId, required String name, required String phone, required DateTime at}) async {
    if (sync != null) {
      return _rememberVisit(await sync!.bookVisit(listingId: listingId, name: name, at: at));
    }
    final listing = this.listing(listingId);
    final visit = Tk2Visit(
      id: _id('v'),
      listingId: listingId,
      customerName: name.trim(),
      customerPhone: phone.trim(),
      at: at.millisecondsSinceEpoch,
      fee: listing?.visitFee ?? 150,
      code: Random.secure().nextInt(10000).toString().padLeft(4, '0'),
      createdAt: DateTime.now().millisecondsSinceEpoch,
    );
    if (!_visits.any((current) => current.id == visit.id)) _visits.add(visit);
    await _save();
    return visit;
  }

  Future<Tk2Visit> _rememberVisit(Tk2Visit visit) async {
    _visits.removeWhere((v) => v.id == visit.id);
    _visits.add(visit);
    await _save();
    return visit;
  }

  Future<Tk2Visit> recoverVisitPayment(String listingId) async {
    if (sync == null) throw StateError('Online payments are unavailable in demo mode');
    return _rememberVisit(await sync!.recoverVisitPayment(listingId));
  }

  Future<void> acknowledgeVisitPayment(String listingId, String visitId) async => sync?.visitPayments.acknowledge(listingId, visitId);
  Future<void> abandonVisitPayment(String listingId) async => sync?.visitPayments.abandon(listingId);

  /// Broker confirms the visit with the customer's code → fee released.
  /// Returns null when done, or why not: 'wrong' code, or 'window' (more than
  /// 24 hours before or after the visit time).
  Future<String?> confirmVisit(String visitId, String code, {DateTime? now}) async {
    final at = _visits.indexWhere((v) => v.id == visitId);
    // Backend: only the tenant can read the code, so the server checks it.
    if (sync != null) {
      if (at < 0) return 'wrong';
      final why = await Tk2Cloud.confirmVisit(visitId, code.trim());
      return why;
    }
    if (at < 0 || !_visits[at].upcoming || _visits[at].code != code.trim()) return 'wrong';
    if (!_visits[at].codeWorks(now ?? DateTime.now())) return 'window';
    final waived = _visits[at].fee > 0 && freeVisitsDue > 0;
    _visits[at] = _visits[at].withStatus(VisitStatus.done, now: now)._copy(penaltyVisit: waived);
    await _save();
    return null;
  }

  /// In cloud builds the server decides the actual outcome at cancellation.
  Future<bool> customerCancel(String visitId, {DateTime? now}) async {
    final at = _visits.indexWhere((v) => v.id == visitId);
    if (at < 0 || !_visits[at].upcoming) return false;
    final inTime = _visits[at].inRefundWindow(now ?? DateTime.now());
    final status = inTime ? VisitStatus.customerCancelled : VisitStatus.customerCancelledLate;
    if (sync != null) {
      await sync!.visitStatus(visitId, status);
      return true;
    }
    _visits[at] = _visits[at].withStatus(status, now: now);
    await _save();
    return true;
  }

  /// Broker adds the gate pass to the booking.
  Future<void> addGatePass(String visitId, String file) async {
    if (!_visits.any((v) => v.id == visitId)) return;
    final url = sync == null ? file : await sync!.gatePass(visitId, file);
    final at = _visits.indexWhere((v) => v.id == visitId);
    if (at < 0) return;
    _visits[at] = _visits[at]._copy(gatePass: url);
    await _save();
  }

  /// Broker cancels (full refund) or the customer did not come (broker gets half).
  Future<void> closeVisit(String visitId, String status) async {
    if (sync != null) return sync!.visitStatus(visitId, status);
    final at = _visits.indexWhere((v) => v.id == visitId);
    if (at < 0 || !_visits[at].upcoming || ![VisitStatus.cancelled, VisitStatus.noShow].contains(status)) return;
    _visits[at] = _visits[at].withStatus(status)._copy(
      penaltyVisitOwed: status == VisitStatus.cancelled && _visits[at].fee > 0);
    await _save();
  }

  /// The WhatsApp message for a home, short like the page it opens: the
  /// headline ("2 BHK for ₹25,000 in Sri Sai Residency"), a few lines, then
  /// "Know more" with the short link. Everything else is on the page. The
  /// link's preview (server build) shows the best photo above the message.
  /// Never the door number or owner.
  String shareText(Tk2Listing l, {String toName = '', String toPhone = ''}) {
    final first = toName.trim().split(' ').first;
    return [
      if (first.isNotEmpty) ...['Hi $first,', ''],
      '🏠 *${l.headline}*',
      if (l.area.isNotEmpty && l.area != l.society.trim()) '📍 ${l.area}',
      '🛋️ ${l.furnishingText}',
      '📅 Available ${l.availableFrom.isEmpty ? 'now' : 'from ${tk2Date(l.availableFrom)}'}',
      '',
      '👉 *Know more:* ${tk2PropertyLink(l.copyWith(token: l.tokenOr(defaultToken)), brokerName, brokerPhone, toName, toPhone)}',
      if (brokerName.isNotEmpty) ...['', '– $brokerName${brokerPhone.isNotEmpty ? ', $brokerPhone' : ''}'],
    ].join('\n');
  }

  /// One message with several homes for one tenant (tenant page "Send properties").
  String shareManyText(List<Tk2Listing> homes, {String tenantName = '', String tenantPhone = ''}) {
    final first = tenantName.trim().split(' ').first;
    return [
      first.isEmpty ? 'Homes that suit you:' : 'Hi $first, homes that suit you:',
      for (final (i, l) in homes.indexed) ...[
        '',
        '${i + 1}. 🏠 *${l.headline}*',
        '👉 Know more: ${tk2PropertyLink(l.copyWith(token: l.tokenOr(defaultToken)), brokerName, brokerPhone, tenantName, tenantPhone)}',
      ],
      if (brokerName.isNotEmpty) ...['', '– $brokerName${brokerPhone.isNotEmpty ? ', $brokerPhone' : ''}'],
    ].join('\n');
  }

  static String money(int v) {
    final s = v.toString();
    if (s.length <= 3) return '₹$s';
    final last3 = s.substring(s.length - 3);
    var rest = s.substring(0, s.length - 3);
    final parts = <String>[];
    while (rest.length > 2) {
      parts.insert(0, rest.substring(rest.length - 2));
      rest = rest.substring(0, rest.length - 2);
    }
    if (rest.isNotEmpty) parts.insert(0, rest);
    return '₹${parts.join(',')},$last3';
  }

  static String moneyPaise(int value) {
    if (value < 0) return '-${moneyPaise(-value)}';
    final whole = money(value ~/ 100);
    return value % 100 == 0 ? whole : '$whole.${(value % 100).toString().padLeft(2, '0')}';
  }
}

/// Lets the shared "Add property" screens save into TrustKeeper 2.
class Tk2PropertyRepository implements BrokerPropertyRepository {
  Tk2PropertyRepository(this.store);
  final Tk2Store store;

  @override
  Stream<List<BrokerProperty>> watchProperties() => Stream.value([for (final l in store.listings) l.property]);

  @override
  Future<BrokerProperty> save(BrokerProperty property) => store.saveProperty(property);
}
