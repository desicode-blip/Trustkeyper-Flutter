import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:trustkeyper/src/tk2/tk2_deal.dart';
import 'package:trustkeyper/src/tk2/tk2_money.dart';
import 'package:trustkeyper/src/tk2/tk2_notes.dart';
import 'package:trustkeyper/src/tk2/tk2_store.dart';

void main() {
  setUp(() => SharedPreferences.setMockInitialValues({}));

  Future<Tk2Store> fresh() async {
    final store = Tk2Store.forTest();
    await store.load();
    return store;
  }

  test('payments: every visit fee is listed with what is yours, held or refunded', () async {
    final store = await fresh();
    final soon = DateTime.now().add(const Duration(hours: 3));
    final done = await store.bookVisit(listingId: 'sample', name: 'Ravi', phone: '', at: soon);
    final away = await store.bookVisit(listingId: 'sample', name: 'Sita', phone: '', at: soon);
    final off = await store.bookVisit(listingId: 'sample', name: 'Anil', phone: '', at: soon);
    await store.bookVisit(listingId: 'sample', name: 'Meena', phone: '', at: soon);
    expect(await store.confirmVisit(done.id, done.code), isNull);
    await store.closeVisit(away.id, VisitStatus.noShow);
    await store.customerCancel(off.id);

    final all = tk2Ledger(store);
    Tk2Txn of(String visitId) => all.firstWhere((x) => x.visitId == visitId);
    expect((of(done.id).state, of(done.id).yours), ('received', 14250));
    expect((of(away.id).state, of(away.id).yours), ('received', 7500));
    expect((of(off.id).state, of(off.id).yours, of(off.id).shown), ('received', 7500, 7500));
    expect(of(off.id).split, contains(('Back to Anil', 1500)));
    expect(all.where((x) => x.state == 'held').single.from, 'Meena');

    final totals = tk2MoneyTotals(store, all, DateTime.now());
    expect(totals.received, 292.5);
    expect(totals.month, 292.5);
    expect(totals.coming, 142.5);
  });

  test('payments: a deal adds token, move-in and owner payment; brokerage counts once paid', () async {
    final store = await fresh();
    final now = DateTime.now();
    final d = Tk2Deal(
      id: 'd1',
      listingId: 'l1',
      title: '2 BHK · Prestige Highfield',
      tenantName: 'Ravi',
      tenantPhone: '',
      ownerName: 'Hari',
      token: 15000,
      rent: 30000,
      deposit: 60000,
      brokerage: 15000,
      ownerBrokerage: 10000,
      createdAt: 1,
    );
    await store.putDeal(d);
    expect(tk2MoneyTotals(store, tk2Ledger(store), now).coming, 25000);
    while (d.stage(now).index < DealStage.handover.index) {
      DealRole.values.any((r) => d.demoDo(r, now));
    }
    final all = tk2Ledger(store);
    expect(all.map((x) => x.kind).toSet(), {'token', 'movein', 'owner'});
    expect(all.firstWhere((x) => x.kind == 'movein').paid, d.moveInTotal);
    expect(all.firstWhere((x) => x.kind == 'owner').paid, 10000 + Tk2Deal.feeShare);
    final totals = tk2MoneyTotals(store, all, now);
    expect(totals.received, 25000);
    expect(totals.coming, 0);
  });

  test('gateway test allocations and pilot records never become received bank money', () async {
    final store = await fresh();
    store.applyVisits([
      const Tk2Visit(id: 'test', listingId: 'sample', customerName: 'Test Tenant', customerPhone: '',
        at: 1, fee: 137, code: '', status: VisitStatus.done, paymentMode: 'test', paymentStatus: 'captured'),
      const Tk2Visit(id: 'pilot', listingId: 'sample', customerName: 'Pilot Tenant', customerPhone: '',
        at: 1, fee: 137, code: '', status: VisitStatus.done, paymentMode: 'pilot'),
    ]);
    final ledger = tk2Ledger(store);
    expect(ledger.map((entry) => entry.state), containsAll(['test', 'unverified']));
    expect(tk2MoneyTotals(store, ledger, DateTime.now()).received, 0);
    expect(store.releasedTotalPaise, 0);
  });

  test('server allocation and fee survive phone storage without rounding or counting as income', () async {
    final store = await fresh();
    const visit = Tk2Visit(id: 'test', listingId: 'sample', customerName: 'Test Tenant', customerPhone: '',
        at: 1, fee: 137, code: '', status: VisitStatus.done, paymentMode: 'test', paymentStatus: 'captured',
        gatewayFeePaise: 323, brokerEntitlementPaise: 13377, settlementStatus: 'test_only');
    store.applyVisits([Tk2Visit.fromJson(visit.toJson())]);
    final row = tk2Ledger(store).single;
    expect(row.yours, 0);
    expect(row.split, contains(('Razorpay fee including tax', 323)));
    expect(row.note, contains('₹133.77'));
    final pending = Tk2Visit.fromJson({...visit.toJson(), 'settlementStatus': 'fee_pending', 'brokerEntitlementPaise': 0});
    expect(pending.testAllocationLabel, 'Test allocation pending');
  });

  test('gateway refund details retain paise and pending-provider status', () async {
    final store = await fresh();
    store.applyVisits([
      const Tk2Visit(id: 'refund', listingId: 'sample', customerName: 'Test Tenant', customerPhone: '',
        at: 1, fee: 137, code: '', status: VisitStatus.customerCancelled, paymentMode: 'test',
        paymentStatus: 'captured', refundStatus: 'pending', refundAmountPaise: 13426),
    ]);
    final entry = tk2Ledger(store).single;
    expect(entry.state, 'refund_pending');
    expect(entry.split, contains(('Refund pending', 13426)));
    expect(entry.money(13426), '₹134.26');
    expect(entry.note, contains('pending'));
  });

  test('automatic refunds never warn the property agent of a penalty or create a booking alert', () async {
    final store = await fresh();
    const v = Tk2Visit(id: 'late', listingId: 'sample', customerName: 'Tenant', customerPhone: '',
      at: 1, createdAt: 1, fee: 500, code: '', status: VisitStatus.cancelled, paymentMode: 'test',
      paymentStatus: 'captured', allocationPolicy: 'gross_visit_v2',
      refundAmountPaise: 50000, refundStatus: 'processed');
    store.applyVisits([v]);
    expect(store.freeVisitsDue, 0);
    expect(tk2Notes(store, DateTime.now()).where((n) => n.visitId == v.id).single.title, 'Booking not completed');
  });

  test('two cancellations require two separate paid completions and never charge the tenant twice', () async {
    final store = await fresh();
    final at = DateTime.now().add(const Duration(hours: 1));
    Future<Tk2Visit> book() => store.bookVisit(listingId: 'sample', name: 'Tenant', phone: '', at: at);
    for (var i = 0; i < 2; i++) {
      final v = await book();
      await store.closeVisit(v.id, VisitStatus.cancelled);
      await store.closeVisit(v.id, VisitStatus.cancelled);
      expect(await store.confirmVisit(v.id, v.code), isNotNull);
    }
    expect(store.freeVisitsDue, 2);
    final cancelled = await book();
    await store.customerCancel(cancelled.id);
    expect(store.freeVisitsDue, 2);
    for (final expected in [0, 0, 14250]) {
      final v = await book();
      expect(await store.confirmVisit(v.id, ''), isNotNull);
      expect(await store.confirmVisit(v.id, v.code), isNull);
      final saved = Tk2Visit.fromJson(store.visits.singleWhere((x) => x.id == v.id).toJson());
      expect(saved.brokerSharePaise, expected);
      expect(saved.penaltyVisit, expected == 0);
      final entry = tk2Ledger(store).singleWhere((x) => x.visitId == v.id);
      expect(entry.shown, expected);
      expect(entry.paid, 15000);
    }
    expect(store.freeVisitsDue, 0);
    expect(tk2Notes(store, at).where((x) => x.title.contains('Free visit completed')), hasLength(2));
  });

  test('notifications: booking and code reminder; read one, read all, turn a kind off', () async {
    final store = await fresh();
    final v = await store.bookVisit(listingId: 'sample', name: 'Ravi', phone: '', at: DateTime.now().subtract(const Duration(hours: 2)));
    final now = DateTime.now().add(const Duration(minutes: 1));
    final notes = tk2Notes(store, now);
    expect(notes.map((n) => n.id), containsAll(['vb:${v.id}', 'vc:${v.id}']));
    expect(tk2UnreadNotes(store, now), 2);

    await store.readNote('vc:${v.id}');
    expect(tk2UnreadNotes(store, now), 1);
    await store.readAllNotes();
    expect(tk2UnreadNotes(store, now), 0);
    await Future<void>.delayed(const Duration(milliseconds: 5));

    await store.confirmVisit(v.id, v.code);
    final later = DateTime.now().add(const Duration(minutes: 5));
    expect(tk2Notes(store, later).first.title, 'Visit confirmed · 95% share');
    expect(tk2UnreadNotes(store, later), 1);
    await store.muteNotes('money', off: true);
    expect(tk2UnreadNotes(store, later), 0, reason: 'turned-off kinds do not count on the bell');
  });
}
