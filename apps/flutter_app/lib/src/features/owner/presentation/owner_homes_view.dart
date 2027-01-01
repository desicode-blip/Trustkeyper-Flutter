import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

import '../../../core/theme/app_colors.dart';
import '../../../tk2/tk2_manage_screens.dart' show Tk2ConfidentialPanel;
import '../../../tk2/tk2_store.dart' show Tk2Listing;
import '../../../tk2/tk2_tenants.dart' show tk2Call;
import '../../broker/presentation/onboarding_widgets.dart';
import '../data/owner_homes.dart';

final _money = NumberFormat.currency(locale: 'en_IN', symbol: '₹', decimalDigits: 0);
String ownerRupees(int value) => _money.format(value);
String _day(DateTime at) => DateFormat('d MMM yyyy').format(at);
String _monthName(DateTime at) => DateFormat('MMMM yyyy').format(at);

const ownerRentNote = 'Your property agent marks rent in the app. This is not a bank record, so check your bank too.';

(String, String) ownerStatePill(OwnerHome home) => switch (home.state) {
  OwnerHomeState.occupied => ('Occupied', 'ok'),
  OwnerHomeState.moving => ('Tenant moving in', 'info'),
  OwnerHomeState.vacant => ('Vacant', 'wait'),
};

(String, String) ownerRentPill(OwnerRentState state) => switch (state) {
  OwnerRentState.paid => ('Received', 'ok'),
  OwnerRentState.part => ('Part received', 'wait'),
  OwnerRentState.due => ('Due', 'info'),
  OwnerRentState.withAgent => ('With your agent', 'wait'),
  OwnerRentState.late => ('Not marked yet', 'need'),
};

String _rentLine(OwnerHome home, OwnerRentMonth month) => switch (month.state) {
  OwnerRentState.paid || OwnerRentState.part => [
    ownerRupees(month.receivedRupees),
    if (month.at != null) 'on ${DateFormat('d MMM').format(month.at!)}',
  ].join(' '),
  OwnerRentState.due => '${ownerRupees(home.rentRupees)} due on ${DateFormat('d MMM').format(DateTime(month.month.year, month.month.month, home.rentDay.clamp(1, 28)))}',
  OwnerRentState.withAgent => month.paidByTenantRupees > 0
      ? 'Tenant paid ${ownerRupees(month.paidByTenantRupees)}. Your agent has not marked it as sent to you.'
      : 'Tenant paid. Your agent has not marked it as sent to you.',
  OwnerRentState.late => 'Your agent has not marked this month. Call them to check.',
};

/// "2 homes · 1 occupied · 1 vacant"
String ownerHomesCount(List<OwnerHome> homes) {
  int count(OwnerHomeState s) => homes.where((h) => h.state == s).length;
  return [
    '${homes.length} ${homes.length == 1 ? 'home' : 'homes'}',
    if (count(OwnerHomeState.occupied) > 0) '${count(OwnerHomeState.occupied)} occupied',
    if (count(OwnerHomeState.moving) > 0) '${count(OwnerHomeState.moving)} moving in',
    if (count(OwnerHomeState.vacant) > 0) '${count(OwnerHomeState.vacant)} vacant',
  ].join(' · ');
}

/// Light blue box: what reached the owner this month.
class OwnerReceivedCard extends StatelessWidget {
  const OwnerReceivedCard({required this.homes, required this.now, super.key});
  final OwnerHomes homes;
  final DateTime now;

  @override
  Widget build(BuildContext context) {
    final rented = homes.rented.toList();
    final tracked = [for (final home in rented) ?home.monthOf(now)];
    final paid = tracked.where((m) => m.state == OwnerRentState.paid).length;
    return Container(
      padding: const EdgeInsets.all(18),
      decoration: BoxDecoration(color: AppColors.primarySoft, borderRadius: BorderRadius.circular(24)),
      child: Column(
        children: [
          Text(
            'Received in ${DateFormat('MMMM').format(now)}',
            style: const TextStyle(color: AppColors.primary, fontWeight: FontWeight.w600),
          ),
          const SizedBox(height: 12),
          if (tracked.isEmpty)
            const Text('Not marked yet', style: TextStyle(fontSize: 24, fontWeight: FontWeight.w700, color: AppColors.heading))
          else
            FittedBox(
              child: Text(
                ownerRupees(homes.receivedIn(now)),
                style: const TextStyle(fontSize: 44, fontWeight: FontWeight.w700, color: AppColors.heading),
              ),
            ),
          const SizedBox(height: 10),
          Text(
            tracked.isEmpty
                ? 'Amounts show here once your property agent adds the rent.'
                : 'Full rent from $paid of ${tracked.length} ${tracked.length == 1 ? 'home' : 'homes'} · marked by your agent',
            textAlign: TextAlign.center,
            style: const TextStyle(color: AppColors.muted),
          ),
        ],
      ),
    );
  }
}

class _Photo extends StatelessWidget {
  const _Photo(this.url);
  final String? url;

  @override
  Widget build(BuildContext context) {
    const blank = ColoredBox(
      color: AppColors.primarySoft,
      child: Center(child: Icon(Icons.home_work_outlined, size: 40, color: AppColors.primaryDark)),
    );
    return url == null
        ? blank
        : Image.network(
            url!,
            fit: BoxFit.cover,
            // Same as the other home photos: the store sends no CORS headers.
            webHtmlElementStrategy: WebHtmlElementStrategy.fallback,
            errorBuilder: (_, _, _) => blank,
          );
  }
}

/// One home: photo, vacant or occupied, who lives there and this month's rent.
class OwnerHomeCard extends StatelessWidget {
  const OwnerHomeCard({required this.home, required this.now, required this.onTap, super.key});
  final OwnerHome home;
  final DateTime now;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final (label, kind) = ownerStatePill(home);
    final month = home.monthOf(now);
    const small = TextStyle(fontSize: 14, height: 20 / 14, color: AppColors.muted);
    return Padding(
      padding: const EdgeInsets.only(bottom: 14),
      child: Semantics(
        button: true,
        child: Material(
          color: Colors.white,
          clipBehavior: Clip.antiAlias,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(24), side: const BorderSide(color: AppColors.border)),
          child: InkWell(
            onTap: onTap,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                if (home.photos.isNotEmpty) SizedBox(height: 150, child: _Photo(home.photos.first)),
                Padding(
                  padding: const EdgeInsets.all(18),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      OnbPill(label, kind),
                      const SizedBox(height: 10),
                      Row(
                        children: [
                          Expanded(
                            child: Text(
                              home.title,
                              style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700, color: AppColors.heading),
                            ),
                          ),
                          const Icon(Icons.chevron_right, color: AppColors.muted),
                        ],
                      ),
                      if (home.area.isNotEmpty) Text(home.area, style: small),
                      const SizedBox(height: 10),
                      if (home.rentRupees > 0)
                        Text(
                          '${ownerRupees(home.rentRupees)} a month${home.state == OwnerHomeState.occupied ? '' : ' expected'}',
                          style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600, color: AppColors.heading),
                        ),
                      Text(ownerHomeLine(home), style: small),
                      if (month != null) ...[
                        const Divider(height: 24),
                        Row(
                          children: [
                            Expanded(child: Text('${DateFormat('MMMM').format(now)} rent', style: const TextStyle(fontSize: 15, color: AppColors.heading))),
                            OnbPill(ownerRentPill(month.state).$1, ownerRentPill(month.state).$2),
                          ],
                        ),
                      ],
                    ],
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

/// One plain sentence on where the home stands.
String ownerHomeLine(OwnerHome home) => switch (home.state) {
  OwnerHomeState.occupied => [
    home.tenantName.isEmpty ? 'A tenant lives here' : '${home.tenantName} lives here',
    if (home.since != null) 'since ${_day(home.since!)}',
  ].join(' '),
  OwnerHomeState.moving => '${home.tenantName.isEmpty ? 'A tenant' : home.tenantName} has booked this home. Move-in is not finished yet.',
  OwnerHomeState.vacant => home.shown ? 'Your property agent is showing it to tenants.' : 'Not being shown to tenants right now.',
};

class OwnerWaitingCard extends StatelessWidget {
  const OwnerWaitingCard(this.home, {super.key});
  final OwnerWaitingHome home;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(bottom: 14),
    child: OnbCard(
      child: OnbRow(
        icon: Icons.hourglass_empty,
        tone: 'wait',
        title: home.houseName.isEmpty ? 'House details not sent yet' : '${home.houseName} · details not sent yet',
        subtitle: 'Open the link ${home.agentName.isEmpty ? 'your property agent' : home.agentName} sent you on WhatsApp and finish it.',
        trailing: home.agentPhone.isEmpty ? null : _CallButton(home.agentPhone),
      ),
    ),
  );
}

class _CallButton extends StatelessWidget {
  const _CallButton(this.phone);
  final String phone;
  @override
  Widget build(BuildContext context) => IconButton(
    tooltip: 'Call your property agent',
    onPressed: () => tk2Call(phone),
    icon: const Icon(Icons.call_outlined, color: AppColors.primaryDark),
  );
}

/// Month by month for one home, newest first.
class OwnerRentMonths extends StatelessWidget {
  const OwnerRentMonths({required this.home, this.most = 12, super.key});
  final OwnerHome home;
  final int most;

  @override
  Widget build(BuildContext context) {
    if (home.months.isEmpty) {
      return OnbBanner(
        home.state == OwnerHomeState.occupied
            ? 'Your property agent has not added rent records for this home yet.'
            : 'Rent shows here once a tenant moves in.',
        icon: Icons.info_outline,
      );
    }
    final months = home.months.take(most).toList();
    return OnbCard(
      child: Column(
        children: [
          for (final (index, month) in months.indexed)
            Container(
              padding: const EdgeInsets.symmetric(vertical: 12),
              decoration: BoxDecoration(
                border: index == months.length - 1 ? null : const Border(bottom: BorderSide(color: Color(0xFFEEF1F5))),
              ),
              child: Row(
                children: [
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          _monthName(month.month),
                          style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w500, color: AppColors.heading),
                        ),
                        Text(_rentLine(home, month), style: const TextStyle(fontSize: 14, color: AppColors.muted)),
                      ],
                    ),
                  ),
                  const SizedBox(width: 10),
                  OnbPill(ownerRentPill(month.state).$1, ownerRentPill(month.state).$2),
                ],
              ),
            ),
        ],
      ),
    );
  }
}

/// Everything about one home.
class OwnerHomeScreen extends StatelessWidget {
  const OwnerHomeScreen({required this.home, super.key});
  final OwnerHome home;

  static String _hour(int hour) => DateFormat('h a').format(DateTime(2000, 1, 1, hour)).toLowerCase();

  static String visitText(OwnerHome home) {
    final days = Tk2Listing.visitDaySet(home.detail('visitDays')).toList()..sort();
    final names = days.length == 7 ? 'Every day' : [for (final d in days) Tk2Listing.dayNames[d - 1]].join(', ');
    final from = home.number('visitFrom'), to = home.number('visitTo');
    return from > 0 && to > from ? '$names, ${_hour(from)} to ${_hour(to)}' : names;
  }

  static List<(String, String)> detailRows(OwnerHome home) {
    final floor = home.number('floor'), floors = home.number('totalFloors');
    final car = home.number('carParking'), bike = home.number('bikeParking');
    final parking = [if (car > 0) '$car car', if (bike > 0) '$bike bike'].join(', ');
    final from = DateTime.tryParse(home.detail('availableFrom'));
    return [
      if (home.address.isNotEmpty) ('Address', home.address),
      if (home.detail('rooms').isNotEmpty) ('Rooms', home.detail('rooms')),
      if (home.number('sizeSqFt') > 0) ('Size', '${home.number('sizeSqFt')} sq ft'),
      if (home.detail('furnishing').isNotEmpty) ('Furnishing', home.detail('furnishing')),
      if (floors > 0) ('Floor', '${floor == 0 ? 'Ground' : floor} of $floors'),
      if (home.detail('facing').isNotEmpty) ('Facing', home.detail('facing')),
      if (parking.isNotEmpty) ('Parking', parking),
      if (home.details.isNotEmpty) ('Who can rent', Tk2Listing.tenantLabel(home.detail('tenants'))),
      if (home.details['pets'] is bool) ('Pets', home.details['pets'] == true ? 'Allowed' : 'Not allowed'),
      if (home.state == OwnerHomeState.vacant && home.details.isNotEmpty) ...[
        ('Available', from == null || from.isBefore(DateTime.now()) ? 'Now' : 'From ${_day(from)}'),
        ('Visits', visitText(home)),
      ],
    ];
  }

  @override
  Widget build(BuildContext context) {
    final (label, kind) = ownerStatePill(home);
    final occupied = home.state == OwnerHomeState.occupied;
    final money = [
      if (home.rentRupees > 0) (occupied ? 'Rent' : 'Expected rent', '${ownerRupees(home.rentRupees)} a month'),
      if (home.maintenanceRupees > 0)
        ('Maintenance', '${ownerRupees(home.maintenanceRupees)}${home.maintenanceIncluded ? ', included in rent' : ' extra'}')
      else if (home.details.isNotEmpty && home.maintenanceIncluded)
        ('Maintenance', 'Included in rent'),
      if (home.depositRupees > 0) ('Deposit', ownerRupees(home.depositRupees)),
      if (!occupied && home.negotiable) ('Rent can change', 'Yes, a little'),
      if (occupied && home.managed) ('How rent comes', home.agentCollects ? 'Agent collects it and sends it to you' : 'Tenant pays you directly'),
      if (occupied && home.ends != null) ('Agreement ends', _day(home.ends!)),
    ];
    final details = detailRows(home);
    Widget heading(String text) => Padding(
      padding: const EdgeInsets.only(top: 24, bottom: 10),
      child: Text(text, style: const TextStyle(fontSize: 19, fontWeight: FontWeight.w700, color: AppColors.heading)),
    );
    Widget table(List<(String, String)> rows) => OnbCard(
      child: Column(
        children: [for (final (i, row) in rows.indexed) OnbKeyValue(row.$1, row.$2, last: i == rows.length - 1)],
      ),
    );
    return ColoredBox(
      color: Colors.white,
      child: Center(
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 440),
        child: OnbPage(
          title: home.title,
          subtitle: home.area.isEmpty ? null : home.area,
          onBack: () => Navigator.of(context).pop(),
          children: [
            if (home.photos.isNotEmpty) ...[
              SizedBox(
                height: 190,
                child: ListView.separated(
                  scrollDirection: Axis.horizontal,
                  itemCount: home.photos.length,
                  separatorBuilder: (_, _) => const SizedBox(width: 10),
                  itemBuilder: (_, i) => ClipRRect(
                    borderRadius: BorderRadius.circular(20),
                    child: SizedBox(width: 270, child: _Photo(home.photos[i])),
                  ),
                ),
              ),
              const SizedBox(height: 16),
            ],
            Align(alignment: Alignment.centerLeft, child: OnbPill(label, kind)),
            const SizedBox(height: 8),
            Text(ownerHomeLine(home), style: const TextStyle(fontSize: 16, height: 22 / 16, color: AppColors.body)),
            if (money.isNotEmpty) ...[heading('Rent'), table(money)],
            if (occupied) ...[
              heading('Money received'),
              OwnerRentMonths(home: home),
              if (home.months.isNotEmpty) ...[
                const SizedBox(height: 10),
                const Text(ownerRentNote, style: TextStyle(fontSize: 13, color: AppColors.muted)),
              ],
            ],
            if (details.isNotEmpty) ...[heading('Home details'), table(details)],
            if (home.keys.isNotEmpty || home.papers.isNotEmpty) ...[
              const SizedBox(height: 24),
              Tk2ConfidentialPanel(
                children: [
                  if (home.keys.isNotEmpty) OnbRow(icon: Icons.key_outlined, tone: 'ok', title: 'Keys', subtitle: home.keys.join('\n')),
                  if (home.papers.isNotEmpty)
                    OnbRow(icon: Icons.description_outlined, tone: 'ok', title: 'Documents you sent', subtitle: home.papers.join('\n')),
                ],
              ),
            ],
            if (home.agentName.isNotEmpty || home.agentPhone.isNotEmpty) ...[
              heading('Your property agent'),
              OnbCard(
                child: OnbRow(
                  icon: Icons.support_agent,
                  title: home.agentName.isEmpty ? 'Your property agent' : home.agentName,
                  subtitle: 'Call to change any detail above',
                  trailing: home.agentPhone.isEmpty ? null : _CallButton(home.agentPhone),
                ),
              ),
            ],
          ],
        ),
      ),
      ),
    );
  }
}
