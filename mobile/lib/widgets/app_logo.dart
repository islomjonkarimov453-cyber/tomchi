import 'package:flutter/material.dart';

import '../theme/app_theme.dart';

class AppLogo extends StatelessWidget {
  const AppLogo({super.key, this.size = 36, this.showText = true});

  final double size;
  final bool showText;

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Container(
          width: size,
          height: size,
          decoration: BoxDecoration(
            gradient: const LinearGradient(
              begin: Alignment.topLeft,
              end: Alignment.bottomRight,
              colors: [Color(0xFF06B6D4), Color(0xFF0E4A5C)],
            ),
            borderRadius: BorderRadius.circular(size * 0.28),
            boxShadow: [
              BoxShadow(
                color: AppColors.red.withValues(alpha: 0.30),
                blurRadius: size * 0.35,
                offset: Offset(0, size * 0.12),
              ),
            ],
          ),
          alignment: Alignment.center,
          child: Icon(
            Icons.water_drop_rounded,
            size: size * 0.58,
            color: Colors.white,
          ),
        ),
        if (showText) ...[
          const SizedBox(width: 10),
          Text(
            'TOMCHI',
            style: AppText.display(size: size * 0.55, letterSpacing: -0.8),
          ),
        ],
      ],
    );
  }
}
