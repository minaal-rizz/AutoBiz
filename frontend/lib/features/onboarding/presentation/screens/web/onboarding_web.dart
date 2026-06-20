import 'package:business_automation_app/core/constants/app_sizes.dart';
import 'package:business_automation_app/core/helper/app_dialogs.dart';
import 'package:business_automation_app/core/network/api_service.dart';
import 'package:business_automation_app/core/theme/app_colors.dart';
import 'package:business_automation_app/core/widgets/custom_button.dart';
import 'package:business_automation_app/core/widgets/custom_scaffold.dart';
import 'package:business_automation_app/core/widgets/custom_text_field.dart';
import 'package:business_automation_app/core/widgets/custom_text.dart';
import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

class WebOnboardingScreen extends StatefulWidget {
  final String userId; // Passed from AuthScreen after signup/login

  const WebOnboardingScreen({Key? key, required this.userId}) : super(key: key);

  @override
  State<WebOnboardingScreen> createState() => _WebOnboardingScreenState();
}

class _WebOnboardingScreenState extends State<WebOnboardingScreen> {
  // Form Key
  final _formKey = GlobalKey<FormState>();

  // Current Step for onboarding
  int _currentStep = 0;

  // Loading State
  bool _isLoading = false;

  // Controllers
  final _companyNameController = TextEditingController();
  final _roleController = TextEditingController();

  // Selected Industry
  String _selectedIndustry = 'Healthcare';

  // Selected Company Size
  String _selectedSize = '1-10';

  // Selected Goals
  final List<String> _selectedGoals = [];

  // List of Industries
  final List<String> _industries = [
    'Healthcare',
    'Restaurants & Cafes',
    'Marketing Agencies',
    'Retail Stores',
    'Real Estate',
    'Other',
  ];

  // List of Company Sizes
  final List<String> _companySizes = [
    '1-10',
    '11-50',
    '51-200',
    '201-500',
    '500+',
  ];

  // List of Goals
  final List<String> _availableGoals = [
    'Save time on repetitive tasks',
    'Improve customer communication',
    'Connect my tools together',
    'Get better analytics',
    'Use AI for my business',
  ];

  // Submit Onboarding
  Future<void> _submitOnboarding() async {
    // Validate Form
    if (!_formKey.currentState!.validate()) return;

    // Validate Goals
    if (_selectedGoals.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Please select at least one goal'),
          backgroundColor: AppColors.error,
        ),
      );
      return;
    }

    // Set Loading State
    setState(() => _isLoading = true);

    // Try to submit onboarding
    try {
      final response = await ApiService.post('/auth/onboard_business', {
        'user_id': widget.userId,
        'company_name': _companyNameController.text,
        'industry_type': _selectedIndustry,
        'company_size': _selectedSize,
        'role': _roleController.text,
        'goals': _selectedGoals,
      });

      if (mounted) {
        AppDialogs.showSuccess(
          context: context,
          content: response['message'] ?? 'Business Profile Created!',
          onOk: () {
            // Navigate to Business Onboarding
            context.go('/home', extra: widget.userId);
          },
        );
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

  // Next Step Function
  void _next() {
    // Validate Form
    if (_currentStep == 0) {
      if (!_formKey.currentState!.validate()) return;
    }

    // Set State
    setState(() {
      if (_currentStep < 2) {
        _currentStep++;
      } else {
        _submitOnboarding();
      }
    });
  }

  // Back Step Function
  void _back() {
    setState(() {
      if (_currentStep > 0) _currentStep--;
    });
  }

  // Dispose
  @override
  void dispose() {
    _companyNameController.dispose();
    _roleController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return CustomScaffold(
      title: 'Set Up Your Business',
      showBackButton: false,
      body: Center(
        child: SizedBox(
          width: 600, // Constrain width for web readability
          child: Column(
            children: [
              gapH24,
              // Progress indicator
              Row(
                children: List.generate(
                  3,
                  (index) => Expanded(
                    child: Container(
                      height: 8,
                      margin: const EdgeInsets.symmetric(horizontal: 4),
                      decoration: BoxDecoration(
                        color: index <= _currentStep
                            ? Theme.of(context).colorScheme.primary
                            : Theme.of(
                                context,
                              ).colorScheme.primary.withOpacity(0.2),
                        borderRadius: BorderRadius.circular(AppSizes.rMedium),
                      ),
                    ),
                  ),
                ),
              ),
              gapH48, // slightly more spacing on web
              // Form
              Expanded(
                child: Form(
                  key: _formKey,
                  child: SingleChildScrollView(child: _buildStepContent()),
                ),
              ),
              gapH24,
              // Buttons
              Row(
                children: [
                  if (_currentStep > 0) ...[
                    Expanded(
                      // Back Button
                      child: CustomButton(
                        text: 'Back',
                        onPressed: _back,
                        isOutlined: true,
                      ),
                    ),
                    gapW16,
                  ],
                  // Continue Button
                  Expanded(
                    child: CustomButton(
                      text: _currentStep == 2 ? 'Complete Setup' : 'Continue',
                      onPressed: _next,
                      isLoading: _isLoading,
                    ),
                  ),
                ],
              ),
              gapH32,
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildStepContent() {
    switch (_currentStep) {
      case 0:
        return Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            CustomText(
              text: 'Tell us about your business',
              fontSize: AppSizes.tH2,
              textColor: Theme.of(context).colorScheme.onSurface,
            ),
            gapH8,
            CustomText(
              text: 'We use this to personalize your automation templates.',
              fontSize: AppSizes.tBody,
              fontWeight: FontWeight.normal,
              textColor: Theme.of(
                context,
              ).colorScheme.onSurface.withOpacity(0.7),
            ),
            gapH32,
            CustomTextField(
              label: 'Company Name',
              hint: 'Acme Corp',
              controller: _companyNameController,
              validator: (val) =>
                  val == null || val.isEmpty ? 'Required' : null,
            ),
            gapH24,
            CustomTextField(
              label: 'Your Role / Title',
              hint: 'Owner, Manager, etc.',
              controller: _roleController,
              validator: (val) =>
                  val == null || val.isEmpty ? 'Required' : null,
            ),
          ],
        );
      case 1:
        return Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            CustomText(
              text: 'Industry and Team Size',
              fontSize: AppSizes.tH2,
              textColor: Theme.of(context).colorScheme.onSurface,
            ),
            gapH32,
            CustomText(
              text: 'Industry Type',
              fontSize: AppSizes.tBodyLarge,
              textColor: Theme.of(context).colorScheme.onSurface,
            ),
            gapH16,
            Wrap(
              spacing: 8.0,
              runSpacing: 8.0,
              children: _industries.map((industry) {
                final isSelected = _selectedIndustry == industry;
                return ChoiceChip(
                  label: Text(industry),
                  selected: isSelected,
                  onSelected: (selected) {
                    if (selected) setState(() => _selectedIndustry = industry);
                  },
                );
              }).toList(),
            ),
            gapH32,
            CustomText(
              text: 'Company Size',
              fontSize: AppSizes.tBodyLarge,
              textColor: Theme.of(context).colorScheme.onSurface,
            ),
            gapH16,
            Wrap(
              spacing: 8.0,
              children: _companySizes.map((size) {
                final isSelected = _selectedSize == size;
                return ChoiceChip(
                  label: Text(size),
                  selected: isSelected,
                  onSelected: (selected) {
                    if (selected) setState(() => _selectedSize = size);
                  },
                );
              }).toList(),
            ),
          ],
        );
      case 2:
        return Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            CustomText(
              text: 'What are your primary goals?',
              fontSize: AppSizes.tH2,
              textColor: Theme.of(context).colorScheme.onSurface,
            ),
            gapH8,
            CustomText(
              text: 'Select all that apply to get better AI recommendations.',
              fontSize: AppSizes.tBody,
              fontWeight: FontWeight.normal,
              textColor: Theme.of(
                context,
              ).colorScheme.onSurface.withOpacity(0.7),
            ),
            gapH32,
            ..._availableGoals.map((goal) {
              final isSelected = _selectedGoals.contains(goal);
              return CheckboxListTile(
                title: Text(goal),
                value: isSelected,
                activeColor: Theme.of(context).colorScheme.primary,
                contentPadding: EdgeInsets.zero,
                controlAffinity: ListTileControlAffinity.leading,
                onChanged: (bool? checked) {
                  setState(() {
                    if (checked == true) {
                      _selectedGoals.add(goal);
                    } else {
                      _selectedGoals.remove(goal);
                    }
                  });
                },
              );
            }).toList(),
          ],
        );
      default:
        return const SizedBox();
    }
  }
}
