import 'package:flutter/material.dart';
import 'mobile/auth_mobile.dart';
import 'web/auth_web.dart';

class AuthScreen extends StatelessWidget {
  const AuthScreen({Key? key}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    if (MediaQuery.of(context).size.width > 800) {
      return const WebAuthScreen();
    } else {
      return const MobileAuthScreen();
    }
  }
}
