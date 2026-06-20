import 'package:business_automation_app/features/splash/presentation/screens/web/splash_web.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import 'core/theme/app_theme.dart';
import 'features/auth/presentation/screens/auth_screen.dart';
import 'features/onboarding/presentation/screens/onboarding_screen.dart';
import 'features/home/presentation/screens/home_screen.dart';

void main() {
  runApp(const ProviderScope(child: BusinessAutomationApp()));
}

final goRouterProvider = Provider<GoRouter>((ref) {
  return GoRouter(
    initialLocation: '/splash',
    routes: [
      // Splash Screen
      GoRoute(
        path: '/splash',
        pageBuilder: (context, state) => _buildPageWithTransition(
          state: state,
          child: const WebSplashScreen(),
        ),
      ),

      // Auth
      GoRoute(
        path: '/auth',
        pageBuilder: (context, state) =>
            _buildPageWithTransition(state: state, child: const AuthScreen()),
      ),

      // OnBoarding
      GoRoute(
        path: '/onboarding',
        pageBuilder: (context, state) {
          final userId = state.extra as String? ?? 'temp-user-id';
          return _buildPageWithTransition(
            state: state,
            child: OnboardingScreen(userId: userId),
          );
        },
      ),

      // Home
      GoRoute(
        path: '/home',
        pageBuilder: (context, state) =>
            _buildPageWithTransition(state: state, child: const HomeScreen()),
      ),
    ],
  );
});

CustomTransitionPage<dynamic> _buildPageWithTransition({
  required GoRouterState state,
  required Widget child,
}) {
  return CustomTransitionPage<dynamic>(
    key: state.pageKey,
    transitionDuration: const Duration(milliseconds: 600),
    child: child,
    transitionsBuilder: (context, animation, secondaryAnimation, child) {
      final fadeAnimation = CurvedAnimation(
        parent: animation,
        curve: Curves.easeInOut,
      );

      final slideAnimation = Tween<Offset>(
        begin: const Offset(0.15, 0),
        end: Offset.zero,
      ).animate(fadeAnimation);

      return FadeTransition(
        opacity: fadeAnimation,
        child: SlideTransition(position: slideAnimation, child: child),
      );
    },
  );
}

class BusinessAutomationApp extends ConsumerWidget {
  const BusinessAutomationApp({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final router = ref.watch(goRouterProvider);

    return MaterialApp.router(
      title: 'Business Automation Platform',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.lightTheme,
      darkTheme: AppTheme.darkTheme,
      themeMode: ThemeMode.system, // Respects device settings automatically
      routerConfig: router,
    );
  }
}
