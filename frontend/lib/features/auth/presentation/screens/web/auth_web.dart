import 'package:business_automation_app/core/constants/app_sizes.dart';
import 'package:business_automation_app/core/helper/session_storage.dart';
import 'package:business_automation_app/core/helper/app_dialogs.dart';
import 'package:business_automation_app/core/network/api_service.dart';
import 'package:business_automation_app/core/widgets/custom_button.dart';
import 'package:business_automation_app/core/widgets/custom_text.dart';
import 'package:business_automation_app/core/widgets/custom_text_field.dart';
import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

class WebAuthScreen extends StatefulWidget {
  const WebAuthScreen({Key? key}) : super(key: key);

  @override
  State<WebAuthScreen> createState() => _WebAuthScreenState();
}

class _WebAuthScreenState extends State<WebAuthScreen> {
  // Form Key
  final _formKey = GlobalKey<FormState>();

  // State Variables
  bool _isLogin = false, _isLoading = false;

  // Controllers
  final _emailController = TextEditingController();
  final _passwordController = TextEditingController();
  final _firstNameController = TextEditingController();
  final _lastNameController = TextEditingController();

  // Submit Function
  Future<void> _submit() async {
    // Validate Form
    if (!_formKey.currentState!.validate()) return;

    // Loading State to true
    setState(() => _isLoading = true);

    // Submit
    try {
      if (_isLogin) {
        // Login
        final response = await ApiService.post('/auth/login', {
          'email': _emailController.text,
          'password': _passwordController.text,
        });

        if (mounted) {
          final userId = response['user']['id'];
          await SessionStorage.clearSession();
          await SessionStorage.saveUserId(userId);
          AppDialogs.showSuccess(
            context: context,
            content: response['message'] ?? 'Login successful!',
            onOk: () {
              // Navigate to Home Dashboard
              context.go('/home');
            },
          );
        }
      } else {
        // Signup
        final response = await ApiService.post('/auth/signup', {
          'email': _emailController.text,
          'password': _passwordController.text,
          'first_name': _firstNameController.text,
          'last_name': _lastNameController.text,
        });

        if (mounted) {
          final userId = response['user']['id'];
          await SessionStorage.clearSession();
          await SessionStorage.saveUserId(userId);

          print("Local user id: $userId");
          AppDialogs.showSuccess(
            context: context,
            content: response['message'] ?? 'Signup successful!',
            onOk: () {
              // Navigate to Business Onboarding
              context.go('/onboarding', extra: userId);
            },
          );
        }
      }
    } catch (e) {
      if (mounted) {
        AppDialogs.showError(context: context, content: e.toString());
      }
    } finally {
      if (mounted) {
        setState(() => _isLoading = false);
      }
    }
  }

  // Dispose
  @override
  void dispose() {
    _emailController.dispose();
    _passwordController.dispose();
    _firstNameController.dispose();
    _lastNameController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Row(
        children: [
          // Left side branding
          Expanded(
            child: Container(
              color: Theme.of(context).colorScheme.primary,
              child: Center(
                child: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    // Logo
                    const Icon(
                      Icons.auto_awesome,
                      size: 120,
                      color: Colors.white,
                    ),
                    // Title
                    gapH24,
                    const CustomText(
                      text: 'Business Hub',
                      fontSize: AppSizes.tH2,
                      textColor: Colors.white,
                      fontWeight: FontWeight.bold,
                    ),
                    // SubTitle
                    CustomText(
                      text: 'Automate your workflows seamlessly.',
                      fontSize: AppSizes.tSmall,
                      textColor: Colors.white.withOpacity(0.8),
                      fontWeight: FontWeight.normal,
                      topMargin: 0,
                    ),
                  ],
                ),
              ),
            ),
          ),
          // Right side form
          Expanded(
            child: Center(
              child: SizedBox(
                width: 450, // Constrain form width for web
                child: SingleChildScrollView(
                  padding: const EdgeInsets.all(AppSizes.p32),
                  child: DefaultTextStyle(
                    style:
                        Theme.of(context).textTheme.bodyMedium ??
                        const TextStyle(),
                    // Form
                    child: Form(
                      key: _formKey,
                      child: Column(
                        mainAxisAlignment: MainAxisAlignment.center,
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          // Title
                          CustomText(
                            text: _isLogin
                                ? 'Welcome Back'
                                : 'Create an Account',
                            fontSize: AppSizes.tH3,
                            textColor: Theme.of(context).colorScheme.onSurface,
                            textAlign: TextAlign.center,
                          ),
                          // SubTitle
                          CustomText(
                            text: _isLogin
                                ? 'Sign in to access your dashboard'
                                : 'Start automating your business today',
                            fontSize: AppSizes.tSmall,
                            fontWeight: FontWeight.normal,
                            textColor: Theme.of(
                              context,
                            ).colorScheme.onSurface.withOpacity(0.6),
                            textAlign: TextAlign.center,
                          ),
                          gapH32,
                          if (!_isLogin) ...[
                            Row(
                              children: [
                                Expanded(
                                  child: CustomTextField(
                                    label: 'First Name',
                                    hint: 'John',
                                    controller: _firstNameController,
                                    validator: (val) =>
                                        val == null || val.isEmpty
                                        ? 'Required'
                                        : null,
                                  ),
                                ),
                                gapW16,
                                Expanded(
                                  child: CustomTextField(
                                    label: 'Last Name',
                                    hint: 'Doe',
                                    controller: _lastNameController,
                                    validator: (val) =>
                                        val == null || val.isEmpty
                                        ? 'Required'
                                        : null,
                                  ),
                                ),
                              ],
                            ),
                            gapH16,
                          ],
                          CustomTextField(
                            label: 'Email',
                            hint: 'name@company.com',
                            controller: _emailController,
                            keyboardType: TextInputType.emailAddress,
                            validator: (val) {
                              if (val == null || val.isEmpty)
                                return 'Email is required';
                              if (!val.contains('@')) return 'Invalid email';
                              return null;
                            },
                          ),
                          gapH16,
                          CustomTextField(
                            label: 'Password',
                            hint: '••••••••',
                            controller: _passwordController,
                            isPassword: true,
                            validator: (val) {
                              if (val == null || val.isEmpty)
                                return 'Password is required';
                              if (val.length < 6)
                                return 'Password must be at least 6 characters';
                              return null;
                            },
                          ),
                          gapH32,
                          CustomButton(
                            text: _isLogin ? 'Sign In' : 'Sign Up',
                            onPressed: _submit,
                            isLoading: _isLoading,
                          ),
                          gapH8,
                          Row(
                            mainAxisAlignment: MainAxisAlignment.center,
                            children: [
                              // Don't have an account?
                              CustomText(
                                text: _isLogin
                                    ? "Don't have an account?"
                                    : 'Already have an account?',
                                fontSize: AppSizes.tSmall,
                                fontWeight: FontWeight.normal,
                                textColor: Theme.of(
                                  context,
                                ).colorScheme.onSurface,
                                bottomMargin: 0,
                              ),

                              // Sign Up / Sign In Button
                              TextButton(
                                style: TextButton.styleFrom(
                                  padding: EdgeInsets.zero,
                                ),
                                onPressed: () {
                                  setState(() {
                                    _isLogin = !_isLogin;
                                    _formKey.currentState?.reset();
                                  });
                                },
                                child: CustomText(
                                  text: _isLogin ? 'Sign Up' : 'Sign In',
                                  fontSize: AppSizes.tSmall,
                                  fontWeight: FontWeight.bold,
                                  textColor: Theme.of(
                                    context,
                                  ).colorScheme.primary,
                                ),
                              ),
                            ],
                          ),
                        ],
                      ),
                    ),
                  ),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
