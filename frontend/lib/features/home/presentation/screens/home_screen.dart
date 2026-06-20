import 'package:flutter/material.dart';
import 'mobile/home_mobile.dart';
import 'web/home_web.dart';

class HomeScreen extends StatelessWidget {
  const HomeScreen({Key? key}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    if (MediaQuery.of(context).size.width > 800) {
      return const WebHomeScreen();
    } else {
      return const MobileHomeScreen();
    }
  }
}
