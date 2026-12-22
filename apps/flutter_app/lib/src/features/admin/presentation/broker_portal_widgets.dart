part of 'broker_portal_screen.dart';

const _denied = 'This login cannot open this page';
String _message(Object e) {
  if (e is FirebaseFunctionsException) {
    if (['permission-denied', 'unauthenticated'].contains(e.code)) {
      return _denied;
    }
    if (['failed-precondition', 'invalid-argument'].contains(e.code) &&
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
  ValueChanged<String> pick,
) => _wrap([
  for (final label in labels)
    _button(label, () => pick(label), main: selected == label),
]);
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
