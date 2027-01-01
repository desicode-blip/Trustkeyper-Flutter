import 'package:flutter/material.dart';
import 'package:flutter_svg/flutter_svg.dart';

import '../theme/app_colors.dart';

class ApprovedBrokerNavigation extends StatelessWidget {
  const ApprovedBrokerNavigation({
    required this.selectedIndex,
    required this.onSelected,
    this.labels = defaultLabels,
    this.icons,
    this.locked = const {},
    super.key,
  });
  final int selectedIndex;
  final ValueChanged<int> onSelected;
  final List<String> labels;
  final Set<int> locked;

  /// Icon file names (assets/design/nav-NAME.svg); defaults to the labels.
  final List<String>? icons;
  static const defaultLabels = [
    'Home',
    'Agreements',
    'Records',
    'Payments',
    'Profile',
  ];

  @override
  Widget build(BuildContext context) {
    // Allow extra space for longer labels while keeping every tab tappable.
    final compact = MediaQuery.sizeOf(context).width < 390;
    return SafeArea(
      top: false,
      bottom: false,
      child: Container(
        margin: const EdgeInsets.fromLTRB(12, 0, 12, 8),
        padding: const EdgeInsets.fromLTRB(6, 12, 6, 16),
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(38),
          border: Border.all(color: const Color(0xFFEEF2F8)),
          boxShadow: [
            BoxShadow(
              color: AppColors.heading.withValues(alpha: 0.14),
              blurRadius: 28,
              offset: const Offset(0, 8),
            ),
          ],
        ),
        child: Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: List.generate(labels.length, (index) {
            final disabled = locked.contains(index);
            final selected = index == selectedIndex;
            final color = selected ? AppColors.primaryDark : AppColors.muted;
            return Expanded(
              flex: labels[index].length > 7 ? 13 : 10,
              child: Semantics(
                selected: selected,
                enabled: !disabled,
                hint: disabled
                    ? "Locked until property agent and bank verification"
                    : null,
                button: true,
                child: Material(
                  color: selected ? AppColors.primarySoft : Colors.transparent,
                  borderRadius: BorderRadius.circular(26),
                  child: InkWell(
                    borderRadius: BorderRadius.circular(26),
                    onTap: disabled ? null : () => onSelected(index),
                    child: Padding(
                      padding: EdgeInsets.symmetric(
                        horizontal: compact ? 1 : 4,
                        vertical: 8,
                      ),
                      child: Column(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          if (disabled)
                            const Icon(
                              Icons.lock_outline,
                              size: 24,
                              color: AppColors.disabled,
                            )
                          else
                            SvgPicture.asset(
                              'assets/design/nav-${(icons ?? labels)[index].toLowerCase()}.svg',
                              width: 24,
                              height: 24,
                              colorFilter: ColorFilter.mode(
                                color,
                                BlendMode.srcIn,
                              ),
                            ),
                          const SizedBox(height: 3),
                          FittedBox(
                            fit: BoxFit.scaleDown,
                            child: Text(
                              labels[index],
                              maxLines: 1,
                              softWrap: false,
                              style: TextStyle(
                                fontSize: compact ? 11 : 12,
                                height: 16 / 12,
                                color: color,
                                fontWeight: selected
                                    ? FontWeight.w500
                                    : FontWeight.w400,
                              ),
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                ),
              ),
            );
          }),
        ),
      ),
    );
  }
}
