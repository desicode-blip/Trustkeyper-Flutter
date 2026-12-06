import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../core/theme/app_colors.dart';
import '../core/widgets/app_brand.dart';
import '../core/widgets/primary_button.dart';
import '../features/auth/presentation/approved_auth_widgets.dart';
import 'tk2_store.dart';

/// Right after the welcome screens: pick a language. Only English is built;
/// Hindi and Telugu open a small "coming soon" screen for now.
class Tk2LanguageScreen extends StatelessWidget {
  const Tk2LanguageScreen({required this.store, super.key});
  final Tk2Store store;

  static const options = [
    (code: 'en', name: 'English', native: 'English', ready: true),
    (code: 'hi', name: 'Hindi', native: 'हिन्दी', ready: false),
    (code: 'te', name: 'Telugu', native: 'తెలుగు', ready: false),
  ];

  Future<void> _pick(BuildContext context, ({String code, String name, String native, bool ready}) o) async {
    if (!o.ready) {
      await Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => Tk2LanguageSoon(store: store, native: o.native, name: o.name)));
      return;
    }
    await store.setLanguage(o.code);
    if (context.mounted) context.go('/login?from=onboarding');
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    backgroundColor: Colors.white,
    body: SafeArea(
      child: ListView(
        padding: const EdgeInsets.fromLTRB(24, 16, 24, 32),
        children: [
          Row(
            children: [
              ApprovedBackButton(onPressed: () => context.go('/onboarding?page=3')),
              const Expanded(child: Center(child: AppBrand(height: 32))),
              const SizedBox(width: 48),
            ],
          ),
          const SizedBox(height: 40),
          const Text(
            'Choose your language',
            style: TextStyle(fontSize: 28, height: 34 / 28, fontWeight: FontWeight.w700, color: AppColors.heading),
          ),
          const SizedBox(height: 6),
          const Text('भाषा चुनें · భాష ఎంచుకోండి', style: TextStyle(fontSize: 17, color: AppColors.muted)),
          const SizedBox(height: 28),
          for (final o in options)
            Padding(
              padding: const EdgeInsets.only(bottom: 12),
              child: Material(
                color: Colors.white,
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(20),
                  side: BorderSide(color: store.language == o.code ? AppColors.primary : AppColors.border, width: store.language == o.code ? 1.6 : 1),
                ),
                child: InkWell(
                  key: ValueKey('lang-${o.code}'),
                  borderRadius: BorderRadius.circular(20),
                  onTap: () => _pick(context, o),
                  child: Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 20),
                    child: Row(
                      children: [
                        CircleAvatar(
                          radius: 24,
                          backgroundColor: AppColors.primarySoft,
                          child: Text(
                            o.native.characters.first,
                            style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w700, color: AppColors.primaryDark),
                          ),
                        ),
                        const SizedBox(width: 16),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(o.native, style: const TextStyle(fontSize: 21, fontWeight: FontWeight.w700, color: AppColors.heading)),
                              if (o.native != o.name) Text(o.name, style: const TextStyle(fontSize: 15, color: AppColors.muted)),
                            ],
                          ),
                        ),
                        const Icon(Icons.chevron_right, color: AppColors.muted),
                      ],
                    ),
                  ),
                ),
              ),
            ),
        ],
      ),
    ),
  );
}

/// Hindi / Telugu for now: a short note and "Continue in English".
class Tk2LanguageSoon extends StatelessWidget {
  const Tk2LanguageSoon({required this.store, required this.native, required this.name, super.key});
  final Tk2Store store;
  final String native;
  final String name;

  @override
  Widget build(BuildContext context) => Scaffold(
    backgroundColor: Colors.white,
    body: SafeArea(
      child: Padding(
        padding: const EdgeInsets.fromLTRB(24, 16, 24, 32),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Align(alignment: Alignment.centerLeft, child: ApprovedBackButton(onPressed: () => Navigator.of(context).maybePop())),
            const Spacer(),
            const CircleAvatar(
              radius: 40,
              backgroundColor: AppColors.primarySoft,
              child: Icon(Icons.translate_rounded, size: 38, color: AppColors.primaryDark),
            ),
            const SizedBox(height: 24),
            Text(
              '$native coming soon',
              textAlign: TextAlign.center,
              style: const TextStyle(fontSize: 26, height: 32 / 26, fontWeight: FontWeight.w700, color: AppColors.heading),
            ),
            const SizedBox(height: 10),
            Text(
              'TrustKeyper in $name is on the way. Please use English for now.',
              textAlign: TextAlign.center,
              style: const TextStyle(fontSize: 17, height: 24 / 17, color: AppColors.muted),
            ),
            const Spacer(),
            PrimaryButton(
              label: 'Continue in English',
              icon: Icons.chevron_right,
              onPressed: () async {
                await store.setLanguage('en');
                if (context.mounted) context.go('/login?from=onboarding');
              },
            ),
            const SizedBox(height: 8),
            TextButton(onPressed: () => Navigator.of(context).maybePop(), child: const Text('Choose another language')),
          ],
        ),
      ),
    ),
  );
}
