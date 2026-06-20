import 'dart:ui';

import 'package:business_automation_app/core/constants/app_sizes.dart';
import 'package:business_automation_app/core/constants/images.dart';
import 'package:business_automation_app/core/widgets/title_and_subtitle.dart';
import 'package:flutter/material.dart';

class WebHeader extends StatelessWidget {
  final String userName;
  final String companyName;

  // Optional widget, for example: tools search bar
  final Widget? trailing;

  const WebHeader({
    Key? key,
    required this.userName,
    required this.companyName,
    this.trailing,
  }) : super(key: key);

  // Get greeting message
  String _getGreeting() {
    final hour = DateTime.now().hour;

    if (hour < 12) {
      return 'Good Morning';
    } else if (hour < 17) {
      return 'Good Afternoon';
    }

    return 'Good Evening';
  }

  // Get greeting icon based on time
  IconData _getGreetingIcon() {
    final hour = DateTime.now().hour;

    if (hour < 12) {
      return Icons.wb_sunny_rounded;
    } else if (hour < 17) {
      return Icons.wb_cloudy_rounded;
    }

    return Icons.nights_stay_rounded;
  }

  // Get greeting icon color based on time
  Color _getGreetingIconColor() {
    final hour = DateTime.now().hour;

    if (hour < 12) {
      return const Color(0xFFFBBF24);
    } else if (hour < 17) {
      return const Color(0xFF60A5FA);
    }

    return const Color(0xFF818CF8);
  }

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      child: Padding(
        padding: const EdgeInsets.only(
          left: 36,
          right: 36,
          top: 15,
          bottom: 15,
        ),
        child: Row(
          children: [
            // Greeting section
            Row(
              crossAxisAlignment: CrossAxisAlignment.center,
              children: [
                TitleAndSubtitle(
                  title: _getGreeting(),
                  subtitle: '$userName | $companyName',
                  titleSize: 25,
                  subtitleSize: 10,
                ),

                SizedBox(width: AppSizes.p12),

                Icon(
                  _getGreetingIcon(),
                  color: _getGreetingIconColor(),
                  size: 30,
                ),
              ],
            ),

            // Search bar or any extra header widget
            if (trailing != null) ...[const SizedBox(width: 28), trailing!],

            const Spacer(),

            Image.asset(
              AppImages.userProfile,
              height: 50,
              width: 50,
              fit: BoxFit.contain,
            ),
          ],
        ),
      ),
    );
  }
}
