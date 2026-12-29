import 'package:flutter/material.dart';

import '../core/theme/app_colors.dart';
import '../tk2/tk2_store.dart';
import '../tk2/tk2_widgets.dart';

/// A new share timestamp or a missing local trip does not cancel a booking.
List<Tk2Visit> tenantHistory(Iterable<Tk2Visit> visits, String? uid) {
  if (uid == null || uid.isEmpty) return const [];
  return visits.where((v) => v.customerUid == uid).toList()..sort((a, b) {
    if (a.upcoming != b.upcoming) return a.upcoming ? -1 : 1;
    final time = a.upcoming ? a.at.compareTo(b.at) : b.at.compareTo(a.at);
    return time == 0 ? a.id.compareTo(b.id) : time;
  });
}

Tk2Visit? activeBooking(Iterable<Tk2Visit> mine, String listingId) =>
    mine.where((v) => v.listingId == listingId && v.upcoming).firstOrNull;

String visitHeading(Tk2Visit visit) => visit.listingTitle.trim().isEmpty
    ? 'Property visit'
    : visit.listingTitle.trim();

class TenantVisitList extends StatelessWidget {
  const TenantVisitList({
    super.key,
    required this.visits,
    required this.onOpen,
  });
  final List<Tk2Visit> visits;
  final ValueChanged<Tk2Visit> onOpen;

  @override
  Widget build(BuildContext context) {
    final active = visits.where((v) => v.upcoming).toList();
    final done = visits.where((v) => v.status == VisitStatus.done).toList();
    final closed = visits
        .where((v) => !v.upcoming && v.status != VisitStatus.done)
        .toList();
    return ListView(
      padding: const EdgeInsets.fromLTRB(18, 12, 18, 36),
      children: [
        _section(
          context,
          'Active',
          active,
          'No active visits. Open a property link to book a visit.',
        ),
        _section(context, 'Completed', done, 'No completed visits yet.'),
        if (closed.isNotEmpty)
          _section(context, 'Cancelled and missed', closed, ''),
      ],
    );
  }

  Widget _section(
    BuildContext context,
    String title,
    List<Tk2Visit> rows,
    String empty,
  ) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            '$title (${rows.length})',
            style: Theme.of(context).textTheme.titleMedium,
          ),
          const SizedBox(height: 8),
          if (rows.isEmpty)
            Text(empty, style: const TextStyle(color: AppColors.muted)),
          for (final row in rows) _card(row),
        ],
      ),
    );
  }

  Widget _card(Tk2Visit row) {
    final at = DateTime.fromMillisecondsSinceEpoch(row.at);
    final fee = row.fee == 0 ? 'Free' : Tk2Store.money(row.fee);
    final label = row.underReview && row.upcoming
        ? 'Under review'
        : switch (row.status) {
            VisitStatus.booked => 'Booked',
            VisitStatus.done => 'Completed',
            VisitStatus.noShow => 'Missed',
            _ => 'Cancelled',
          };
    return Card(
      key: ValueKey('visit-${row.id}'),
      margin: const EdgeInsets.only(bottom: 10),
      child: ListTile(
        contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 6),
        leading: Icon(
          row.upcoming
              ? Icons.event_available_outlined
              : row.status == VisitStatus.done
              ? Icons.check_circle_outline
              : Icons.event_busy_outlined,
          color: row.upcoming ? AppColors.primaryDark : AppColors.muted,
        ),
        title: Text(
          visitHeading(row),
          maxLines: 2,
          overflow: TextOverflow.ellipsis,
        ),
        subtitle: Text(
          '${tk2Day(at, now: DateTime(2000))} ${at.year} · ${tk2Time(at)}\n$label · $fee',
        ),
        trailing: const Icon(Icons.chevron_right),
        onTap: () => onOpen(row),
      ),
    );
  }
}
