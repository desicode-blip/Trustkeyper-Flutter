import 'package:flutter/material.dart';
import 'package:flutter/scheduler.dart';
import 'package:go_router/go_router.dart';

import '../theme/app_colors.dart';

/// On a computer, the login pages and the owner's pages stay a phone-width
/// white column in the middle of a pale grey page, like the tenant pages.
/// Phones and every other page keep the full width.
class PhoneFrame extends StatefulWidget {
  const PhoneFrame({required this.router, required this.child, super.key});

  final GoRouter router;
  final Widget child;

  static const maxWidth = 460.0;
  static const _pages = {
    '/login',
    '/otp',
    '/verify-email',
    '/profile-setup',
    '/roles',
    '/account-paused',
  };

  static bool framed(String path) =>
      _pages.contains(path) || path == '/owner' || path.startsWith('/owner/');

  @override
  State<PhoneFrame> createState() => _PhoneFrameState();
}

class _PhoneFrameState extends State<PhoneFrame> {
  @override
  void initState() {
    super.initState();
    widget.router.routerDelegate.addListener(_pageChanged);
  }

  @override
  void didUpdateWidget(PhoneFrame oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.router == widget.router) return;
    oldWidget.router.routerDelegate.removeListener(_pageChanged);
    widget.router.routerDelegate.addListener(_pageChanged);
  }

  @override
  void dispose() {
    widget.router.routerDelegate.removeListener(_pageChanged);
    super.dispose();
  }

  void _pageChanged() {
    // The first page is announced while the app is still being built.
    if (SchedulerBinding.instance.schedulerPhase ==
        SchedulerPhase.persistentCallbacks) {
      SchedulerBinding.instance.addPostFrameCallback((_) {
        if (mounted) setState(() {});
      });
    } else if (mounted) {
      setState(() {});
    }
  }

  String get _path {
    final current = widget.router.routerDelegate.currentConfiguration;
    return current.isNotEmpty
        ? current.uri.path
        : widget.router.routeInformationProvider.value.uri.path;
  }

  // The tree keeps one shape, so nothing typed is lost between pages.
  @override
  Widget build(BuildContext context) {
    final media = MediaQuery.of(context);
    final narrow =
        media.size.width > PhoneFrame.maxWidth + 40 && PhoneFrame.framed(_path);
    final width = narrow ? PhoneFrame.maxWidth : media.size.width;
    return ColoredBox(
      color: const Color(0xFFEEF2F7),
      child: Center(
        child: Container(
          width: width,
          decoration: BoxDecoration(
            color: Colors.white,
            boxShadow: [
              if (narrow)
                BoxShadow(
                  color: AppColors.heading.withValues(alpha: 0.08),
                  blurRadius: 40,
                  offset: const Offset(0, 12),
                ),
            ],
          ),
          child: MediaQuery(
            data: media.copyWith(size: Size(width, media.size.height)),
            child: ClipRect(child: widget.child),
          ),
        ),
      ),
    );
  }
}
