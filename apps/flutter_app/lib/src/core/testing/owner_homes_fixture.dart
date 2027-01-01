import '../../features/owner/data/owner_homes.dart';

/// Made-up homes for screens and tests. [kind]: all, vacant, empty, waiting or fail.
class OfflineOwnerHomes implements OwnerHomesGateway {
  OfflineOwnerHomes([this.kind = 'all']);
  String kind;
  int reads = 0;

  static int _ms(int y, int m, int d) => DateTime(y, m, d).millisecondsSinceEpoch;

  static final occupied = {
    'id': 'one',
    'title': '2 BHK · Sunrise Residency',
    'area': 'Kondapur, Hyderabad',
    'address': 'Flat 402, Sunrise Residency, Kondapur, Hyderabad',
    'state': 'occupied',
    'tenantName': 'Priya Sharma',
    'sinceMs': _ms(2026, 7, 1),
    'endsMs': _ms(2027, 5, 31),
    'rentRupees': 25000,
    'depositRupees': 50000,
    'maintenanceRupees': 2500,
    'maintenanceIncluded': false,
    'managed': true,
    'rentDay': 5,
    'months': [
      {'month': '2026-10', 'state': 'paid', 'receivedRupees': 25000, 'paidByTenantRupees': 25000, 'atMs': _ms(2026, 10, 4)},
      {'month': '2026-09', 'state': 'part', 'receivedRupees': 15000, 'paidByTenantRupees': 15000, 'atMs': _ms(2026, 9, 6)},
      {'month': '2026-08', 'state': 'late', 'receivedRupees': 0, 'paidByTenantRupees': 0, 'atMs': 0},
      {'month': '2026-07', 'state': 'withAgent', 'receivedRupees': 0, 'paidByTenantRupees': 25000, 'atMs': 0},
    ],
    'details': {'rooms': '2 BHK', 'sizeSqFt': 1150, 'furnishing': 'Semi furnished', 'floor': 4, 'totalFloors': 9, 'facing': 'East', 'carParking': 1, 'bikeParking': 1, 'tenants': 'Family', 'pets': false, 'visitDays': 'all', 'visitFrom': 7, 'visitTo': 23},
    'keys': ['Security has the keys', 'Ramesh · 9000000003'],
    'papers': ['Aadhaar card', 'Electricity bill'],
    'agentName': 'Madhav',
    'agentPhone': '+919000000004',
  };

  static final vacant = {
    'id': 'two',
    'title': '3 BHK · Lake View Towers',
    'area': 'Gachibowli, Hyderabad',
    'state': 'vacant',
    'shown': true,
    'rentRupees': 42000,
    'depositRupees': 84000,
    'negotiable': true,
    'details': {'rooms': '3 BHK', 'furnishing': 'Unfurnished', 'tenants': 'Anyone', 'pets': true, 'visitDays': '1,3,6', 'visitFrom': 10, 'visitTo': 18},
    'agentName': 'Madhav',
    'agentPhone': '+919000000004',
  };

  @override
  Future<OwnerHomes> read() async {
    reads++;
    if (kind == 'fail') throw StateError('offline');
    return OwnerHomes.fromJson({
      'homes': [if (kind == 'all') occupied, if (kind == 'all' || kind == 'vacant') vacant],
      'waiting': [
        if (kind == 'waiting') {'houseName': 'Green Villa', 'agentName': 'Madhav', 'agentPhone': '+919000000004'},
      ],
    });
  }
}
