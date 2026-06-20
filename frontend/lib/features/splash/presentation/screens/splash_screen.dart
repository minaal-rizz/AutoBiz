import 'package:flutter/material.dart';
import 'mobile/splash_mobile.dart';
import 'web/splash_web.dart';

class SplashScreen extends StatelessWidget {
  const SplashScreen({Key? key}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    if (MediaQuery.of(context).size.width > 800) {
      return const WebSplashScreen();
    } else {
      return const MobileSplashScreen();
    }
  }
}
