import 'package:business_automation_app/core/constants/app_sizes.dart';
import 'package:business_automation_app/core/helper/session_storage.dart';
import 'package:business_automation_app/core/network/api_service.dart';
import 'package:business_automation_app/core/widgets/custom_text.dart';
import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

class WebSplashScreen extends StatefulWidget {
  const WebSplashScreen({Key? key}) : super(key: key);

  @override
  State<WebSplashScreen> createState() => _WebSplashScreenState();
}

class _WebSplashScreenState extends State<WebSplashScreen>
    with SingleTickerProviderStateMixin {
  late AnimationController _controller;
  late Animation<double> _scaleAnimation;
  late Animation<double> _opacityAnimation;

  // InitState
  @override
  void initState() {
    super.initState();
    _controller = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 2800),
    );

    _scaleAnimation = Tween<double>(
      begin: 0.8,
      end: 1.0,
    ).animate(CurvedAnimation(parent: _controller, curve: Curves.elasticOut));

    _opacityAnimation = Tween<double>(
      begin: 0.0,
      end: 1.0,
    ).animate(CurvedAnimation(parent: _controller, curve: Curves.easeIn));

    _controller.forward();

    _checkSession();
  }

  Future<void> _checkSession() async {
    final userId = await SessionStorage.getUserId();
    // Navigate after delay
    await Future.delayed(const Duration(seconds: 3));

    if (mounted) {
      if (userId == null || userId.isEmpty) {
        context.go('/auth');
      } else {
        try {
          final response = await ApiService.get('/auth/check_business/$userId');
          if (mounted) {
            if (response['has_business'] == true) {
              context.go('/home');
            } else {
              context.go('/onboarding', extra: userId);
            }
          }
        } catch (e) {
          if (mounted) {
            context.go('/auth');
          }
        }
      }
    }
  }

  // Dispose
  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Theme.of(
        context,
      ).colorScheme.primary, // Indigo background
      body: Center(
        child: AnimatedBuilder(
          animation: _controller,
          builder: (context, child) {
            return Opacity(
              opacity: _opacityAnimation.value,
              child: Transform.scale(
                scale: _scaleAnimation.value,
                child: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    // Logo
                    Container(
                      padding: const EdgeInsets.all(AppSizes.p20),
                      decoration: BoxDecoration(
                        color: Colors.white.withOpacity(0.15),
                        borderRadius: BorderRadius.circular(
                          AppSizes.rExtraLarge,
                        ),
                      ),
                      // Logo
                      child: const Icon(
                        Icons.auto_awesome,
                        size: AppSizes.iconLarge,
                        color: Colors.white,
                      ),
                    ),
                    gapH16,
                    const CustomText(
                      text: 'Business Hub',
                      fontSize: AppSizes.tH1,
                      textColor: Colors.white,
                      fontWeight: FontWeight.bold,
                    ),
                    CustomText(
                      text: 'Automate your workflows seamlessly.',
                      fontSize: AppSizes.tBody,
                      textColor: Colors.white.withOpacity(0.8),
                      fontWeight: FontWeight.normal,
                    ),
                  ],
                ),
              ),
            );
          },
        ),
      ),
    );
  }
}
