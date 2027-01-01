import 'package:firebase_core/firebase_core.dart';
import 'package:flutter/material.dart';

import '../features/auth/data/firebase_auth_service.dart';
import '../features/broker/data/broker_repository.dart';
import '../features/broker/data/property_onboarding.dart';
import '../features/broker/presentation/broker_access_gate.dart';
import '../features/payments/presentation/broker_bank_summary.dart';
import '../features/payments/presentation/live_visit_screen.dart';
import 'tk2_app.dart';
import 'tk2_cloud.dart';
import 'tk2_store.dart';
import 'tk2_sync.dart';

/// Mounted inside the existing identity, approval and payout gate. Never use
/// demo records or the staging login as a fallback for a failed live session.
class ProductionBroker extends StatefulWidget {
  const ProductionBroker({super.key});

  @override
  State<ProductionBroker> createState() => _ProductionBrokerState();
}

class _ProductionBrokerState extends State<ProductionBroker> {
  Future<Tk2Store>? loading;
  Tk2Sync? sync;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    loading ??= _start(BrokerAccess.of(context)!.profile!);
  }

  Future<Tk2Store> _start(BrokerProfile profile) async {
    Tk2Cloud.useProduction(Firebase.app());
    final uid = Tk2Cloud.uid;
    if (uid == null ||
        !Tk2Cloud.hasPhoneSession ||
        !profile.canCreateAgreements) {
      throw StateError('Agent session required.');
    }
    PropertyOnboardingStore.useProductionBroker(uid);
    final store = Tk2Store.brokerSession(uid);
    final session = Tk2Sync(store, brokerUid: uid);
    sync = store.sync = session;
    await store.load();
    if (!mounted || uid != Tk2Cloud.uid) throw StateError('Session changed.');
    final known = await session.startBroker();
    if (!mounted || uid != Tk2Cloud.uid || store.recordOwner != uid) {
      session.stop();
      throw StateError('Session changed.');
    }
    store.account['email'] = profile.email;
    if (!known ||
        store.brokerName != profile.displayName ||
        store.brokerPhone != profile.phone) {
      await store.setBroker(
        profile.displayName,
        Tk2Cloud.auth.currentUser!.phoneNumber!,
      );
    }
    return store;
  }

  @override
  void dispose() {
    sync?.stop();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => FutureBuilder<Tk2Store>(
    future: loading,
    builder: (context, snapshot) {
      if (snapshot.hasData) {
        final bank = BrokerAccess.of(context)!.bank;
        snapshot.data!.bankVerifiedAtMs = bank['state'] == 'verified'
            ? (bank['bankVerifiedAtMs'] as num?)?.toInt()
            : null;
        return TrustKeeper2App(
          store: snapshot.data,
          authenticatedWorkspace: true,
        );
      }
      return Scaffold(
        body: Center(
          child: snapshot.hasError
              ? Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    const Text('Could not load your property agent workspace.'),
                    FilledButton(
                      onPressed: () {
                        sync?.stop();
                        final profile = BrokerAccess.of(context)!.profile!;
                        setState(() => loading = _start(profile));
                      },
                      child: const Text('Try again'),
                    ),
                    TextButton(
                      onPressed: FirebaseAuthService.instance.signOut,
                      child: const Text('Sign out'),
                    ),
                  ],
                )
              : const CircularProgressIndicator(),
        ),
      );
    },
  );
}

Future<void> openLiveBank(BuildContext context) async {
  final access = BrokerAccess.of(context)!;
  await Navigator.of(context).push<void>(
    MaterialPageRoute(
      builder: (_) => const LiveVisitScreen(
        listingId: '',
        embedded: true,
        bankOnly: true,
        editBank: true,
      ),
    ),
  );
  if (context.mounted) access.readBank();
}

class ProductionPayments extends StatelessWidget {
  const ProductionPayments({super.key});

  @override
  Widget build(BuildContext context) {
    final access = BrokerAccess.of(context)!;
    return ListView(
      padding: const EdgeInsets.all(20),
      children: [
        Text('Payments', style: Theme.of(context).textTheme.headlineSmall),
        const SizedBox(height: 16),
        BrokerBankSummary(
          bank: access.bank,
          open: () => openLiveBank(context),
          refresh: access.refresh,
        ),
        const SizedBox(height: 16),
        ListTile(
          leading: const Icon(Icons.receipt_long_outlined),
          title: const Text('Visit payments'),
          subtitle: const Text('Check bookings, refunds and property agent transfers'),
          trailing: const Icon(Icons.chevron_right),
          onTap: () => Navigator.of(context).push<void>(
            MaterialPageRoute(
              builder: (_) => const LiveVisitScreen(
                listingId: '',
                embedded: true,
                historyOnly: true,
              ),
            ),
          ),
        ),
        const Divider(),
        const Text(
          'To book a visit, share an available property from Properties. After the tenant books, open Plan to enter their visit code.',
        ),
      ],
    );
  }
}
