import 'dart:async';
import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../core/theme/app_colors.dart';
import 'tk2_cloud.dart';
import 'tk2_places.dart';
import 'tk2_tenant.dart';

// ---------------------------------------------------------------- extractor

/// What the assistant understood from a conversation. Only the parts it is
/// sure about are set; null / empty = not heard.
class Tk2Heard {
  String? name;
  String? phone;
  int? budget;
  int? budgetFlex;
  final List<String> areas = [];
  String? space;
  String? rooms;
  String? furnished;
  String? tenantType;
  String? moveIn; // yyyy-mm-dd
  int? people;
  String? work;
  String? food;
  String? pets; // 'yes' · 'no'

  /// Labels of the boxes this would fill, for "Filled: …".
  List<String> get labels => [
    if (name != null) 'Name',
    if (phone != null) 'Number',
    if (budget != null) 'Budget',
    if (budgetFlex != null) 'Adjustable budget',
    if (areas.isNotEmpty) 'Areas',
    if (space != null) 'Home or room',
    if (rooms != null) 'BHK',
    if (furnished != null) 'Furnished',
    if (tenantType != null) 'Tenant type',
    if (moveIn != null) 'Move-in',
    if (people != null) 'People',
    if (work != null) 'Work',
    if (food != null) 'Food',
    if (pets != null) 'Pets',
  ];
}

const _numberWords = {
  'one': 1, 'ek': 1, 'two': 2, 'do': 2, 'three': 3, 'teen': 3, 'four': 4, 'char': 4, 'chaar': 4, 'five': 5, 'paanch': 5, 'panch': 5,
  'six': 6, 'chhe': 6, 'seven': 7, 'saat': 7, 'eight': 8, 'aath': 8, 'nine': 9, 'nau': 9, 'ten': 10, 'das': 10,
  'fifteen': 15, 'pandrah': 15, 'twenty': 20, 'bees': 20, 'twenty five': 25, 'pachees': 25, 'pachchis': 25, 'thirty': 30, 'tees': 30,
  'thirty five': 35, 'paintees': 35, 'forty': 40, 'chaalis': 40, 'chalis': 40, 'forty five': 45, 'paintalis': 45, 'fifty': 50, 'pachas': 50, 'pachaas': 50,
  'sixty': 60, 'saath': 60, 'seventy': 70, 'sattar': 70, 'eighty': 80, 'assi': 80, 'ninety': 90, 'nabbe': 90,
  // Telugu
  'okati': 1, 'rendu': 2, 'moodu': 3, 'naalugu': 4, 'aidu': 5, 'iravai': 20, 'muppai': 30, 'nalabhai': 40, 'yabhai': 50,
};

const _months = ['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october', 'november', 'december'];

/// Stand-in for the TrustKeyper server's AI: reads a conversation (English,
/// Hinglish and common Hindi / Telugu words) and picks out tenant details.
/// The real model on the server replaces this; the app side stays the same.
Tk2Heard tk2ExtractTenant(String said, {DateTime? now}) {
  // The tenant's own form (link from "Send link to tenant") sends labelled
  // lines; read those exactly instead of guessing.
  if (said.contains(tk2TenantFormHeader)) return tk2ReadTenantForm(said);
  final h = Tk2Heard();
  final today = now ?? DateTime.now();
  var t = ' ${said.toLowerCase().replaceAll(RegExp(r'[,.!?;:]'), ' ').replaceAll(RegExp(r'\s+'), ' ')} ';
  // Number words → digits ("pachees hazaar" → "25 hazaar").
  final words = _numberWords.keys.toList()..sort((a, b) => b.length.compareTo(a.length));
  for (final w in words) {
    t = t.replaceAll(' $w ', ' ${_numberWords[w]} ');
  }
  t = t.replaceAll(RegExp(r'(\d)\s+(\d{3})\b'), r'$1$2');
  // "25 to 30 thousand" → "25 thousand to 30 thousand".
  t = t.replaceAllMapped(
    RegExp(r'\b(\d+(?:\.\d+)?)\s*(to|se|-|or)\s*(\d+(?:\.\d+)?)\s*(k|thousand|hazaar|hazar|hajar|vela|veyyi|lakh|lakhs|lac)\b'),
    (m) => '${m[1]} ${m[4]} ${m[2]} ${m[3]} ${m[4]}',
  );

  // Phone: 10 digits (spaces allowed), optional +91.
  final phone = RegExp(r'(?:\+?91[\s-]?)?([6-9](?:[\s-]?\d){9})').firstMatch(t);
  if (phone != null) {
    h.phone = phone.group(1)!.replaceAll(RegExp(r'\D'), '');
    t = t.replaceRange(phone.start, phone.end, ' ');
  }

  // Name: "my name is X", "this is X", "mera naam X hai", "naa peru X".
  final name = RegExp(r'(?:my name is|name is|this is|i am|i\x27m|mera naam|naam|naa peru|peru)\s+([a-z]+(?:\s+[a-z]+)?)').firstMatch(t);
  if (name != null) {
    final parts = name.group(1)!.split(' ').where((w) => !const {'hai', 'he', 'and', 'from', 'looking', 'calling', 'speaking', 'here', 'ji'}.contains(w)).toList();
    if (parts.isNotEmpty && !RegExp(r'\d').hasMatch(parts.first)) {
      h.name = parts.map((w) => w[0].toUpperCase() + w.substring(1)).join(' ');
    }
  }

  // Rooms: "2 bhk", "2 bedroom", "do bhk", "1 rk", "2.5 bhk".
  final bhk = RegExp(r'(\d(?:\.5)?)\s*(?:bhk|b h k|bedroom|bed room|bedrooms)').firstMatch(t);
  if (bhk != null) {
    final n = double.tryParse(bhk.group(1)!) ?? 0;
    h.rooms = n >= 5 ? '4+ BHK' : '${n == n.roundToDouble() ? n.toInt() : n} BHK';
    if (!Tk2Tenant.roomChoices.contains(h.rooms)) h.rooms = null;
  } else if (RegExp(r'\b1\s*rk\b|\bstudio\b').hasMatch(t)) {
    h.rooms = '1 RK';
  }

  // Home or room.
  if (RegExp(r'\b(shared|sharing|bed space|pg)\b').hasMatch(t)) {
    h.space = 'Shared room / bed';
  } else if (RegExp(r'\b(single room|private room|one room|room only|flatmate)\b').hasMatch(t)) {
    h.space = 'Private room';
  } else if (h.rooms != null || RegExp(r'\b(flat|apartment|house|independent|villa|entire)\b').hasMatch(t)) {
    h.space = 'Entire home';
  }

  // Budget: "25000", "25k", "25 thousand / hazaar / vela", "1.2 lakh".
  final money = <int>[];
  for (final m in RegExp(r'(\d+(?:\.\d+)?)\s*(k|thousand|hazaar|hazar|hajar|vela|veyyi|lakh|lakhs|lac)?\b').allMatches(t)) {
    final v = double.tryParse(m.group(1)!) ?? 0;
    final unit = m.group(2) ?? '';
    final amount = switch (unit) {
      'lakh' || 'lakhs' || 'lac' => v * 100000,
      '' => v,
      _ => v * 1000,
    }.round();
    if (amount >= 3000 && amount <= 1000000) money.add(amount);
  }
  final budgetCue = RegExp(r'(budget|rent|kiraya|kiraaya|adde|afford|max|maximum|upto|up to|within|around|range)');
  if (money.isNotEmpty && (budgetCue.hasMatch(t) || money.length == 1)) {
    money.sort();
    h.budget = money.first;
    // "25 to 30 thousand": the top becomes the stretch.
    if (money.length >= 2 && RegExp(r'\b(to|se|or|till|-)\b').hasMatch(t)) {
      final flex = money[1] - money.first;
      if (flex > 0 && flex <= 50000) h.budgetFlex = flex;
    }
  }

  // Furnished.
  if (RegExp(r'semi[\s-]?furnish').hasMatch(t)) {
    h.furnished = 'Semi';
  } else if (RegExp(r'\b(unfurnish|empty|bare|khali)').hasMatch(t)) {
    h.furnished = 'Empty';
  } else if (RegExp(r'(fully furnish|full furnish|furnished)').hasMatch(t)) {
    h.furnished = 'Full';
  } else if (RegExp(r'\b(any furnishing|anything is fine|koi bhi)').hasMatch(t)) {
    h.furnished = 'Any';
  }

  // Tenant type.
  if (RegExp(r'\b(family|wife|husband|kids|children|parents|bachche|pillalu)\b').hasMatch(t)) {
    h.tenantType = 'Family';
  } else if (RegExp(r'\b(company lease|company will pay|corporate)\b').hasMatch(t)) {
    h.tenantType = 'Company';
  } else if (RegExp(r'\b(girls|ladies|female|women)\b').hasMatch(t) && RegExp(r'\b(bachelor|single|working|students?|girls)\b').hasMatch(t)) {
    h.tenantType = 'Bachelor female';
  } else if (RegExp(r'\b(bachelor|bachelors|single|boys|friends)\b').hasMatch(t)) {
    h.tenantType = 'Bachelor male';
  }

  // People.
  final people = RegExp(r'(\d)\s*(?:people|persons|members|log|members|mandi)').firstMatch(t);
  if (people != null) h.people = int.parse(people.group(1)!).clamp(1, 5);

  // Work.
  if (RegExp(r'\b(software|it company|working in|job|employee|engineer|office|naukri)\b').hasMatch(t)) {
    h.work = 'Job in a company';
  } else if (RegExp(r'\b(business|self employed|own shop|dhanda|vyapar)\b').hasMatch(t)) {
    h.work = 'Business / self-employed';
  } else if (RegExp(r'\b(government|govt|sarkari)\b').hasMatch(t)) {
    h.work = 'Government job';
  } else if (RegExp(r'\b(student|studying|college)\b').hasMatch(t)) {
    h.work = 'Student';
  }

  // Food.
  if (RegExp(r'\b(non[\s-]?veg|nonveg|chicken|meat|egg)\b').hasMatch(t)) {
    h.food = 'Non-veg';
  } else if (RegExp(r'\b(veg|vegetarian|pure veg|shakahari)\b').hasMatch(t)) {
    h.food = 'Veg';
  }

  // Pets.
  if (RegExp(r'\b(no pets?|no dog|no cat|pets? nahi)\b').hasMatch(t)) {
    h.pets = 'no';
  } else if (RegExp(r'\b(dog|cat|pet|pets|puppy)\b').hasMatch(t)) {
    h.pets = 'yes';
  }

  // Move-in: "immediately", "next month", "1st of march", "in 15 days", "march".
  DateTime? move;
  if (RegExp(r'\b(immediate|immediately|right away|asap|turant|abhi|ippude|this week)\b').hasMatch(t)) {
    move = today;
  } else if (RegExp(r'\b(next month|agle mahine|agla mahina|next nela)\b').hasMatch(t)) {
    move = DateTime(today.year, today.month + 1, 1);
  } else {
    final days = RegExp(r'(?:in|within|after)\s*(\d{1,2})\s*(?:days|din|rojulu)').firstMatch(t);
    if (days != null) {
      move = today.add(Duration(days: int.parse(days.group(1)!)));
    } else {
      for (var i = 0; i < 12; i++) {
        final m = RegExp('(?:(\\d{1,2})(?:st|nd|rd|th)?\\s*(?:of\\s*)?)?\\b${_months[i]}\\b').firstMatch(t);
        if (m == null) continue;
        final day = int.tryParse(m.group(1) ?? '') ?? 1;
        var d = DateTime(today.year, i + 1, day.clamp(1, 28));
        if (d.isBefore(DateTime(today.year, today.month, 1))) d = DateTime(today.year + 1, i + 1, day.clamp(1, 28));
        move = d;
        break;
      }
    }
  }
  if (move != null) h.moveIn = '${move.year}-${move.month.toString().padLeft(2, '0')}-${move.day.toString().padLeft(2, '0')}';

  // Areas and societies we know.
  for (final place in [...tk2Societies, ...tk2Areas]) {
    final p = place.toLowerCase();
    if (t.contains(' $p ') && !h.areas.any((a) => a.toLowerCase() == p)) h.areas.add(place);
  }
  return h;
}

// ---------------------------------------------------------------- listening

/// One update from the phone's listener.
class Tk2ListenEvent {
  const Tk2ListenEvent({this.text = '', this.final_ = false, this.status = '', this.file = ''});
  final String text;
  final bool final_;

  /// 'listening' · 'offline' (recording only, no live text) · 'stopped' · 'error:…' · 'interrupted'
  final String status;

  /// The saved recording (for the server) when stopped.
  final String file;
}

/// Phone side of the call assistant. iPhone: Apple's speech service writes
/// the words live while the phone also records the audio; with no internet
/// it keeps recording (and writes on the phone when the iPhone supports it).
/// The recording is queued for the TrustKeyper server.
class Tk2Listener {
  static const _calls = MethodChannel('tk2/listen');
  static const _events = EventChannel('tk2/listen/events');

  /// Starts listening. [language] e.g. 'en-IN', 'hi-IN', 'te-IN'.
  static Future<Stream<Tk2ListenEvent>?> start({String language = 'en-IN'}) async {
    if (kIsWeb) return null;
    try {
      final ok = await _calls.invokeMethod<bool>('start', {'language': language});
      if (ok != true) return null;
    } on MissingPluginException {
      return null;
    } on PlatformException {
      return null;
    }
    return _events.receiveBroadcastStream().map((e) {
      final m = Map<String, dynamic>.from(e as Map);
      return Tk2ListenEvent(text: m['text'] as String? ?? '', final_: m['final'] == true, status: m['status'] as String? ?? '', file: m['file'] as String? ?? '');
    });
  }

  static Future<void> stop() async {
    try {
      await _calls.invokeMethod<void>('stop');
    } catch (_) {}
  }
}

/// Recordings waiting for the TrustKeyper server (kept on the phone; sent
/// when the server is connected and the internet is back).
class Tk2CallQueue {
  static String get _key => Tk2Cloud.localKey('tk2_call_queue');

  static Future<List<Map<String, dynamic>>> all() async {
    final p = await SharedPreferences.getInstance();
    final raw = p.getString(_key);
    if (raw == null) return [];
    return [for (final e in jsonDecode(raw) as List) Map<String, dynamic>.from(e as Map)];
  }

  static Future<void> add({required String file, required String transcript, required String tenantName}) async {
    final p = await SharedPreferences.getInstance();
    final list = await all();
    list.add({'file': file, 'text': transcript, 'tenant': tenantName, 'at': DateTime.now().millisecondsSinceEpoch, 'state': 'waiting'});
    await p.setString(_key, jsonEncode(list));
  }
}

// ---------------------------------------------------------------- widgets

/// Header switch: "Assistant" with a mic.
class Tk2AssistantToggle extends StatelessWidget {
  const Tk2AssistantToggle({required this.on, required this.onChanged, super.key});
  final bool on;
  final ValueChanged<bool> onChanged;

  @override
  Widget build(BuildContext context) => Material(
    key: const ValueKey('assistant-toggle'),
    color: on ? AppColors.primaryDark : AppColors.primarySoft,
    shape: const StadiumBorder(),
    child: InkWell(
      customBorder: const StadiumBorder(),
      onTap: () => onChanged(!on),
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(on ? Icons.mic : Icons.mic_none, size: 18, color: on ? Colors.white : AppColors.primaryDark),
            const SizedBox(width: 6),
            Text('Assistant', style: TextStyle(fontSize: 14, fontWeight: FontWeight.w600, color: on ? Colors.white : AppColors.primaryDark)),
          ],
        ),
      ),
    ),
  );
}

/// The listening panel on top of Add tenant: status, live words, what was
/// filled, and "Type what was said" when listening cannot run.
class Tk2AssistantPanel extends StatelessWidget {
  const Tk2AssistantPanel({
    required this.status,
    required this.words,
    required this.filled,
    required this.onPaste,
    required this.onStop,
    super.key,
  });

  /// 'starting' · 'listening' · 'offline' · 'unavailable' · 'interrupted' · 'stopped'
  final String status;
  final String words;
  final List<String> filled;
  final VoidCallback onPaste;
  final VoidCallback onStop;

  @override
  Widget build(BuildContext context) {
    final (title, sub) = switch (status) {
      'listening' => ('Listening…', 'Put the call on speaker. Details fill in as you talk.'),
      'offline' => ('Recording (no internet)', 'Details fill in when the internet is back.'),
      'interrupted' => ('Stopped by the phone call', 'iPhone does not let apps listen during a call on the same phone. Use another phone on speaker, or type the notes.'),
      'unavailable' => ('Listening is not on this phone yet', 'Type or paste what was said. The assistant fills the boxes.'),
      'stopped' => ('Assistant stopped', 'Check the boxes it filled.'),
      _ => ('Starting…', 'Allow the microphone if the phone asks.'),
    };
    return Container(
      key: const ValueKey('assistant-panel'),
      margin: const EdgeInsets.only(bottom: 20),
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(color: AppColors.primarySoft, borderRadius: BorderRadius.circular(18)),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(status == 'listening' || status == 'offline' ? Icons.graphic_eq : Icons.mic_none, color: AppColors.primaryDark),
              const SizedBox(width: 8),
              Expanded(child: Text(title, style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700, color: AppColors.heading))),
              if (status == 'listening' || status == 'offline' || status == 'starting') TextButton(onPressed: onStop, child: const Text('Stop')),
            ],
          ),
          const SizedBox(height: 4),
          Text(sub, style: const TextStyle(fontSize: 14, height: 20 / 14, color: AppColors.body)),
          if (words.isNotEmpty) ...[
            const SizedBox(height: 10),
            Container(
              constraints: const BoxConstraints(maxHeight: 110),
              padding: const EdgeInsets.all(10),
              decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(12)),
              child: SingleChildScrollView(
                reverse: true,
                child: Text(words, style: const TextStyle(fontSize: 14, height: 20 / 14, color: AppColors.body)),
              ),
            ),
          ],
          if (filled.isNotEmpty) ...[
            const SizedBox(height: 10),
            Text('Filled: ${filled.join(', ')}', style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w600, color: AppColors.success)),
          ],
          const SizedBox(height: 6),
          Align(
            alignment: Alignment.centerLeft,
            child: TextButton.icon(
              key: const ValueKey('assistant-paste'),
              onPressed: onPaste,
              icon: const Icon(Icons.edit_note, size: 20),
              label: const Text('Type or paste what was said'),
            ),
          ),
        ],
      ),
    );
  }
}

/// First line of the message a tenant sends from their own form.
const tk2TenantFormHeader = 'My details for a home';

/// Labels on the tenant's form message, one "Label: value" per line.
const tk2TenantFormLabels = (
  name: 'Name',
  phone: 'Phone',
  space: 'Home or room',
  rooms: 'BHK',
  furnished: 'Furnished',
  budget: 'Budget a month',
  areas: 'Areas',
  moveIn: 'Move in',
  type: 'Who will stay',
  pets: 'Pets',
);

/// Reads the labelled message a tenant sends from their own form.
Tk2Heard tk2ReadTenantForm(String text) {
  final h = Tk2Heard();
  const l = tk2TenantFormLabels;
  for (final line in text.split('\n')) {
    final at = line.indexOf(':');
    if (at < 1) continue;
    final key = line.substring(0, at).trim().toLowerCase();
    final v = line.substring(at + 1).trim();
    if (v.isEmpty) continue;
    if (key == l.name.toLowerCase()) h.name = v;
    if (key == l.phone.toLowerCase()) h.phone = v;
    if (key == l.space.toLowerCase()) h.space = v;
    if (key == l.rooms.toLowerCase()) h.rooms = v;
    if (key == l.furnished.toLowerCase()) h.furnished = v;
    if (key == l.budget.toLowerCase()) h.budget = int.tryParse(v.replaceAll(RegExp(r'\D'), ''));
    if (key == l.areas.toLowerCase()) h.areas.addAll(v.split(',').map((a) => a.trim()).where((a) => a.isNotEmpty));
    if (key == l.moveIn.toLowerCase() && RegExp(r'^\d{4}-\d{2}-\d{2}$').hasMatch(v)) h.moveIn = v;
    if (key == l.type.toLowerCase()) h.tenantType = v;
    if (key == l.pets.toLowerCase()) h.pets = v.toLowerCase().startsWith('y') ? 'yes' : 'no';
  }
  return h;
}
