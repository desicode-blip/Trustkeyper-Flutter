part of 'broker_portal_screen.dart';

const _denied = 'This login cannot open this page';
String _message(Object e) {
  if (e is FirebaseFunctionsException) {
    if (e.code == 'deadline-exceeded') {
      return 'This is taking long. Refresh and check if it worked.';
    }
    if (['permission-denied', 'unauthenticated'].contains(e.code)) {
      return _denied;
    }
    if ([
          'failed-precondition',
          'invalid-argument',
          'already-exists',
          'unavailable',
        ].contains(e.code) &&
        e.message?.isNotEmpty == true) {
      return e.message!;
    }
  }
  return 'Something went wrong. Try again.';
}

DateTime _ist(int ms) => DateTime.fromMillisecondsSinceEpoch(
  ms,
  isUtc: true,
).add(const Duration(hours: 5, minutes: 30));
// The portal uses fixed English labels even before the host loads locales.
const _months = [
  'Jan',
  'Feb',
  'Mar',
  'Apr',
  'May',
  'Jun',
  'Jul',
  'Aug',
  'Sep',
  'Oct',
  'Nov',
  'Dec',
];
String _time(DateTime d) {
  final hour = (d.hour + 11) % 12 + 1;
  final minutes = d.minute.toString().padLeft(2, '0');
  return '$hour:$minutes ${d.hour < 12 ? 'AM' : 'PM'}';
}

String _cash(int? n) {
  if (n == null) return 'Not known yet';
  final amount = NumberFormat.decimalPattern('en_IN').format(n.abs() ~/ 100);
  return '${n < 0 ? '-' : ''}₹$amount${n % 100 == 0 ? '' : '.${(n.abs() % 100).toString().padLeft(2, '0')}'}';
}

String _name(String s) => s.trim().isEmpty ? 'No name yet' : s;
Widget _avatar(String s) => CircleAvatar(
  backgroundColor: AppColors.primarySoft,
  child: Text(s.trim().isEmpty ? '?' : s.trim().characters.first.toUpperCase()),
);
Widget _title(String s) => Text(
  s,
  style: const TextStyle(
    fontSize: 20,
    fontWeight: FontWeight.bold,
    color: AppColors.heading,
  ),
);
Widget _wrap(List<Widget> children) => Wrap(
  spacing: 10,
  runSpacing: 8,
  crossAxisAlignment: WrapCrossAlignment.center,
  children: children,
);
Widget _tag(String label, IconData icon, [Color color = AppColors.primary]) =>
    Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(icon, size: 20, color: color),
        const SizedBox(width: 6),
        Flexible(
          child: Text(
            label,
            style: TextStyle(
              color: color,
              fontSize: 16,
              fontWeight: FontWeight.w600,
            ),
          ),
        ),
      ],
    );
Widget _badge(String? kind) => switch (kind) {
  'staff' => _tag('Our staff', Icons.badge_outlined),
  'outside' => _tag('Outside', Icons.person_outline, AppColors.muted),
  _ => _tag('Not marked', Icons.help_outline, AppColors.warning),
};
Widget _card(
  List<Widget> children, {
  VoidCallback? tap,
  Color color = AppColors.background,
}) => Material(
  color: color,
  shape: RoundedRectangleBorder(
    side: const BorderSide(color: AppColors.border),
    borderRadius: BorderRadius.circular(18),
  ),
  clipBehavior: Clip.antiAlias,
  child: InkWell(
    onTap: tap,
    child: Padding(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        mainAxisSize: MainAxisSize.min,
        spacing: 8,
        children: children,
      ),
    ),
  ),
);
Widget _button(String text, VoidCallback? action, {bool main = false}) {
  const labelStyle = TextStyle(
    fontFamily: 'Roboto',
    fontFamilyFallback: ['GeneralSans'],
    fontSize: 16,
  );
  final style = FilledButton.styleFrom(
    minimumSize: const Size(48, 48),
    textStyle: labelStyle,
  );
  return main
      ? FilledButton(style: style, onPressed: action, child: Text(text))
      : OutlinedButton(
          style: OutlinedButton.styleFrom(
            minimumSize: const Size(48, 48),
            textStyle: labelStyle,
          ),
          onPressed: action,
          child: Text(text),
        );
}

Widget _choices(
  List<String> labels,
  String selected,
  ValueChanged<String> pick, {
  String key = 'filter',
}) => Wrap(
  spacing: 8,
  runSpacing: 8,
  children: [
    for (final label in labels)
      ChoiceChip(
        key: ValueKey('$key-$label'),
        label: Text(label),
        selected: selected == label,
        showCheckmark: false,
        onSelected: (_) => pick(label),
        labelStyle: TextStyle(
          fontSize: 16,
          fontWeight: FontWeight.w600,
          color: selected == label ? Colors.white : AppColors.body,
        ),
        selectedColor: AppColors.primary,
        backgroundColor: AppColors.background,
        side: BorderSide(
          color: selected == label ? AppColors.primary : AppColors.border,
        ),
        shape: const StadiumBorder(),
        padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 8),
      ),
  ],
);

/// A small round number, for the menu.
Widget _count(int n, Color color) => Container(
  padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 2),
  decoration: BoxDecoration(
    color: color,
    borderRadius: BorderRadius.circular(20),
  ),
  child: Text(
    '$n',
    style: const TextStyle(
      color: Colors.white,
      fontSize: 14,
      fontWeight: FontWeight.w700,
    ),
  ),
);

Widget _bottom(String label, IconData icon, bool on, VoidCallback tap) =>
    Expanded(
      child: InkWell(
        onTap: tap,
        child: Padding(
          padding: const EdgeInsets.symmetric(vertical: 10, horizontal: 2),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(icon, color: on ? AppColors.primary : AppColors.muted),
              FittedBox(
                fit: BoxFit.scaleDown,
                child: Text(
                  label,
                  maxLines: 1,
                  style: TextStyle(
                    fontSize: 16,
                    color: on ? AppColors.primary : AppColors.muted,
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );

/// A coloured status word, such as "Paid" or "Late".
Widget _pill(String label, Color color, Color soft) => Container(
  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 5),
  decoration: BoxDecoration(
    color: soft,
    borderRadius: BorderRadius.circular(20),
  ),
  child: Text(
    label,
    style: TextStyle(color: color, fontSize: 15, fontWeight: FontWeight.w700),
  ),
);
Widget _good(String s) => _pill(s, AppColors.success, AppColors.successSoft);
Widget _wait(String s) => _pill(s, AppColors.warning, AppColors.warningSoft);
Widget _bad(String s) => _pill(s, AppColors.error, AppColors.errorSoft);
Widget _info(String s) => _pill(s, AppColors.primary, AppColors.primarySoft);

Widget _quiet(String s) =>
    Text(s, style: const TextStyle(color: AppColors.muted, fontSize: 15));
Widget _strong(String s) => Text(
  s,
  style: const TextStyle(
    fontSize: 17,
    fontWeight: FontWeight.w700,
    color: AppColors.heading,
  ),
);

/// One person or home in a list: picture, name, details, status on the right.
Widget _line({
  required Widget leading,
  required String title,
  List<String> details = const [],
  List<Widget> marks = const [],
  List<Widget> below = const [],
  VoidCallback? tap,
}) => _card([
  LayoutBuilder(
    builder: (_, box) {
      final wide = box.maxWidth >= 620;
      final tags = Wrap(
        spacing: 8,
        runSpacing: 6,
        alignment: wide ? WrapAlignment.end : WrapAlignment.start,
        children: marks,
      );
      return Row(
        children: [
          leading,
          const SizedBox(width: 14),
          Expanded(
            flex: 3,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              spacing: 3,
              children: [
                _strong(title),
                for (final s in details)
                  if (s.trim().isNotEmpty) _quiet(s),
                if (!wide && marks.isNotEmpty)
                  Padding(padding: const EdgeInsets.only(top: 6), child: tags),
              ],
            ),
          ),
          if (wide && marks.isNotEmpty) Expanded(flex: 2, child: tags),
          if (tap != null)
            const Icon(Icons.chevron_right, color: AppColors.muted),
        ],
      );
    },
  ),
  ...below,
], tap: tap);

/// Cards side by side when there is room for them.
Widget _grid(List<Widget> children, {double min = 230}) => LayoutBuilder(
  builder: (_, box) {
    final fit = (box.maxWidth / min).floor().clamp(1, children.length);
    final width = (box.maxWidth - 12 * (fit - 1)) / fit;
    return Wrap(
      spacing: 12,
      runSpacing: 12,
      children: [for (final c in children) SizedBox(width: width, child: c)],
    );
  },
);

/// A label with its number, for the top of a page.
Widget _fact(
  String label,
  String value, {
  VoidCallback? tap,
  Color color = AppColors.heading,
}) => _card([
  _quiet(label),
  FittedBox(
    fit: BoxFit.scaleDown,
    alignment: Alignment.centerLeft,
    child: Text(
      value,
      style: TextStyle(fontSize: 26, fontWeight: FontWeight.w800, color: color),
    ),
  ),
], tap: tap);
Widget _private(List<Widget> body) => _card([
  _tag('Confidential · only for admins', Icons.lock, AppColors.success),
  const Text('Never share these details.'),
  ...body,
], color: AppColors.successSoft);

extension _Shared on _Portal {
  String _day(int ms) {
    if (ms <= 0) return 'Date unknown';
    final date = _ist(ms);
    for (final n in [-1, 0, 1]) {
      if (DateUtils.isSameDay(date, now.add(Duration(days: n)))) {
        return ['Yesterday', 'Today', 'Tomorrow'][n + 1];
      }
    }
    return '${date.day} ${_months[date.month - 1]} ${date.year}';
  }

  String _when(int ms) =>
      ms <= 0 ? 'Not known yet' : '${_day(ms)} · ${_time(_ist(ms))}';

  /// "today", "3 days ago".
  String _ago(int ms) {
    if (ms <= 0) return '';
    final days = DateUtils.dateOnly(
      now,
    ).difference(DateUtils.dateOnly(_ist(ms))).inDays;
    return days <= 0
        ? 'today'
        : days == 1
        ? 'yesterday'
        : '$days days ago';
  }

  BrokerRow? _find(String id) =>
      data?.brokers.where((b) => b.uid == id).firstOrNull;
  Widget _person(String id, String name) =>
      _wrap([Text(_name(name)), _badge(_find(id)?.kind)]);
  Widget _filters(List<String> names, String hint) => Column(
    spacing: 12,
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      TextField(
        controller: search,
        onChanged: (s) => change(() {
          query = s.trim().toLowerCase();
        }),
        decoration: InputDecoration(
          prefixIcon: const Icon(Icons.search),
          hintText: hint,
          border: const OutlineInputBorder(),
          suffixIcon: query.isEmpty
              ? null
              : IconButton(
                  icon: const Icon(Icons.clear),
                  onPressed: () {
                    search.clear();
                    change(() {
                      query = '';
                    });
                  },
                ),
        ),
      ),
      _choices(
        {...names, filter}.toList(),
        filter,
        (s) => change(() {
          filter = s;
        }),
      ),
    ],
  );
  Future<String?> _ask(
    String title,
    String info, {
    String? field,
    int max = 300,
    String initial = '',
    int min = 3,
  }) async {
    String value = initial;
    return showDialog<String>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, update) => AlertDialog(
          scrollable: true,
          insetPadding: const EdgeInsets.symmetric(
            horizontal: 16,
            vertical: 20,
          ),
          title: Text(title),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(info),
              if (field != null)
                TextFormField(
                  initialValue: initial,
                  maxLength: max,
                  maxLines: 3,
                  decoration: InputDecoration(
                    labelText: field,
                    helperMaxLines: 2,
                    helperText: min > 0 ? 'At least $min letters' : null,
                  ),
                  onChanged: (s) => update(() {
                    value = s;
                  }),
                ),
            ],
          ),
          actions: [
            _button('Cancel', () => Navigator.pop(ctx)),
            _button(
              'Confirm',
              field != null && value.trim().length < min
                  ? null
                  : () => Navigator.pop(ctx, value.trim()),
              main: true,
            ),
          ],
        ),
      ),
    );
  }

  /// Several short answers at once. Returns only what was changed.
  Future<Json?> _form(
    String title,
    String info,
    List<({String key, String label, String value, TextInputType type})> fields,
  ) {
    final values = {for (final f in fields) f.key: f.value};
    return showDialog<Json>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, update) {
          final changed = {
            for (final f in fields)
              if (values[f.key]!.trim() != f.value.trim())
                f.key: values[f.key]!.trim(),
          };
          return AlertDialog(
            scrollable: true,
            insetPadding: const EdgeInsets.symmetric(
              horizontal: 16,
              vertical: 20,
            ),
            title: Text(title),
            content: SizedBox(
              width: 420,
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.start,
                spacing: 14,
                children: [
                  Text(info),
                  for (final f in fields)
                    TextFormField(
                      key: ValueKey('edit-${f.key}'),
                      initialValue: f.value,
                      keyboardType: f.type,
                      decoration: InputDecoration(
                        labelText: f.label,
                        border: const OutlineInputBorder(),
                      ),
                      onChanged: (s) => update(() => values[f.key] = s),
                    ),
                ],
              ),
            ),
            actions: [
              _button('Cancel', () => Navigator.pop(ctx)),
              _button(
                'Save',
                changed.isEmpty ? null : () => Navigator.pop(ctx, changed),
                main: true,
              ),
            ],
          );
        },
      ),
    );
  }

  Widget _reach(String phone, [List<Widget> more = const []]) => _wrap([
    if (phone.trim().isNotEmpty) ...[
      _button('Call', () => _contact(phone)),
      _button('WhatsApp', () => _contact(phone, chat: true)),
    ],
    ...more,
  ]);

  void _contact(String phone, {bool chat = false}) => run(() async {
    final digits = phone.replaceAll(RegExp('[^0-9]'), '');
    if (digits.isEmpty ||
        !await launchUrl(
          Uri.parse(
            chat
                ? 'https://wa.me/${digits.length == 10 ? '91' : ''}$digits'
                : 'tel:$digits',
          ),
        )) {
      tell('Could not open. Use $phone');
    }
  }, save: false);
}
