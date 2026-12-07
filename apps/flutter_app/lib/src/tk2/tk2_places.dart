import 'tk2_store.dart';

/// Hyderabad areas (from the Rental Desk list, plus more).
const tk2Areas = [
  'Gachibowli',
  'Kondapur',
  'Madhapur',
  'Hitech City',
  'Financial District',
  'Nanakramguda',
  'Kokapet',
  'Narsingi',
  'Puppalaguda',
  'Manikonda',
  'Nallagandla',
  'Tellapur',
  'Kollur',
  'Gopanpally',
  'Lingampally',
  'Chandanagar',
  'Miyapur',
  'Bachupally',
  'Nizampet',
  'Kukatpally',
  'KPHB',
  'Jubilee Hills',
  'Banjara Hills',
  'Film Nagar',
  'Raidurg',
  'Khajaguda',
  'Shaikpet',
  'Tolichowki',
  'Mehdipatnam',
  'Attapur',
  'Begumpet',
  'Ameerpet',
  'Somajiguda',
  'Secunderabad',
  'Kompally',
  'Uppal',
  'LB Nagar',
  'Kothapet',
  'Dilsukhnagar',
  'Gandipet',
  'Osman Nagar',
  'Serilingampally',
  'Hafeezpet',
  'Hydernagar',
  'Pragathi Nagar',
  'Moosapet',
  'Erragadda',
  'SR Nagar',
  'Panjagutta',
  'Mokila',
  'Shamshabad',
  'Adibatla',
  'Pocharam',
  'Kokapet Neopolis',
  'Mindspace',
  'Alkapur Township',
  'Bowenpally',
  'Kapra',
  'Sainikpuri',
  'Malkajgiri',
  'Habsiguda',
  'Tarnaka',
  'Nagole',
  'Madinaguda',
  'Ameenpur',
  'Beeramguda',
  'Patancheru',
  'Shamirpet',
  'Medchal',
  'Kismatpur',
  'Bandlaguda Jagir',
  'Rajendranagar',
  'Manchirevula',
  'Gowlidoddi',
  'Masjid Banda',
  'Botanical Garden',
  'Kavuri Hills',
  'Ayyappa Society',
  'Jubilee Enclave',
  'Whitefields',
  'Sriram Nagar',
  'Vittal Rao Nagar',
  'Kothaguda',
  'Madhura Nagar',
  'Yousufguda',
  'Borabanda',
  'Sanath Nagar',
  'Balanagar',
  'Jeedimetla',
  'Suchitra',
  'Alwal',
  'Trimulgherry',
  'Marredpally',
  'Himayatnagar',
  'Abids',
  'Nampally',
  'Lakdikapul',
  'Khairatabad',
  'Narayanguda',
  'Kachiguda',
  'Malakpet',
  'Saroornagar',
  'Vanasthalipuram',
  'Hayathnagar',
  'Boduppal',
  'Peerzadiguda',
  'Ghatkesar',
  'ECIL',
  'AS Rao Nagar',
  'Neredmet',
  'Yapral',
];

/// Well-known gated societies in Hyderabad.
const tk2Societies = [
  'Prestige High Fields',
  'Aparna Zenon',
  'ASBL Spectra',
  'Sumadhura Olympus',
  'Golf Edge',
  'Vasavi GP Trends',
  'Mantri Celestia',
  'Ace Atlantis',
  'Fountainhead',
  'Smondo',
  'My Home Vihanga',
  'Sumadhura Horizon',
  'Bollineni Bion',
  'My Home Mangala',
  'My Home Bhooja',
  'My Home Avatar',
  'Rajapushpa Provincia',
  'Rajapushpa Atria',
  'Gem Nakshatra',
  'Prestige Tranquil',
  'My Home Tridasa',
  'Mayfair',
  'EIPL Cornerstone',
  'Aparna Sarovar',
  'Aparna Sarovar Grande',
  'Lodha Bellezza',
  'Lodha Meridian',
  'PBEL City',
  'Rainbow Vistas',
  'Jayabheri Orange County',
  'Hallmark Vicinia',
  'Honer Vivantis',
  'My Home Jewel',
  'My Home Abhra',
  'Aparna Cyberzon',
  'Aparna Kanopy',
  'Cybercity Rainbow Vistas',
  'Indu Fortune Fields',
  'SMR Vinay Iconia',
  'Ramky Towers',
  'Vertex Panache',
  'Sri Sai Residency',
  'Hill Ridge Springs',
  'NCC Urban One',
  'Raintree Park',
  'Mahindra Ashvita',
  'Prestige Bella Vista',
  'Ashoka One Mall Residences',
  'Incor PBEL City',
  'Candeur Crescent',
];

/// Suggestions for "Preferred societies or areas": the broker's own homes and
/// tenants first, then the built-in lists. Shown from the 3rd letter typed.
List<String> tk2PlaceSuggestions(String typed, Tk2Store store, {Iterable<String> picked = const [], int max = 8}) {
  final q = typed.trim().toLowerCase();
  if (q.length < 3) return const [];
  final seen = <String>{for (final p in picked) p.toLowerCase()};
  final own = <String>[
    for (final l in store.listings) ...[l.society, l.area.split(',').first],
    for (final t in store.tenants) ...t.areas.split(','),
  ];
  final out = <String>[];
  void add(String raw) {
    final v = raw.trim();
    if (v.isEmpty || !seen.add(v.toLowerCase())) return;
    out.add(v);
  }
  // Starts with the typed text first, then contains it.
  for (final pass in [true, false]) {
    for (final v in [...own, ...tk2Societies, ...tk2Areas]) {
      final low = v.trim().toLowerCase();
      if (pass ? low.startsWith(q) || low.split(' ').any((w) => w.startsWith(q)) : low.contains(q)) add(v);
    }
  }
  return out.take(max).toList();
}

/// Suggestions for one property's "Society" or "Area / locality" box.
List<String> tk2PropertyPlaceSuggestions(String typed, String kind, Tk2Store store) {
  final q = typed.trim().toLowerCase();
  if (q.length < 3) return const [];
  final source = kind == 'society'
      ? [for (final l in store.listings) l.society, ...tk2Societies]
      : [for (final l in store.listings) l.area.split(',').first, ...tk2Areas];
  final seen = <String>{};
  final starts = <String>[], has = <String>[];
  for (final raw in source) {
    final v = raw.trim();
    final low = v.toLowerCase();
    if (v.isEmpty || !seen.add(low)) continue;
    if (low.startsWith(q) || low.split(' ').any((w) => w.startsWith(q))) {
      starts.add(v);
    } else if (low.contains(q)) {
      has.add(v);
    }
  }
  return [...starts, ...has];
}
