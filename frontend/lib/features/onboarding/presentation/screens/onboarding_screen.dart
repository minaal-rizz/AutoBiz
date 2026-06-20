import 'package:flutter/material.dart';
import 'mobile/onboarding_mobile.dart';
import 'web/onboarding_web.dart';

class OnboardingScreen extends StatelessWidget {
  final String userId;
  const OnboardingScreen({Key? key, required this.userId}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    if (MediaQuery.of(context).size.width > 800) {
      return WebOnboardingScreen(userId: userId);
    } else {
      return MobileOnboardingScreen(userId: userId);
    }
  }
}
