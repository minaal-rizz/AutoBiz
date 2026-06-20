import 'package:business_automation_app/core/widgets/custom_text.dart';
import 'package:flutter/material.dart';
import '../constants/app_sizes.dart';

class CustomTextField extends StatelessWidget {
  final String label;
  final String hint;
  final TextEditingController? controller;
  final bool isPassword;
  final TextInputType keyboardType;
  final String? Function(String?)? validator;

  const CustomTextField({
    Key? key,
    required this.label,
    required this.hint,
    this.controller,
    this.isPassword = false,
    this.keyboardType = TextInputType.text,
    this.validator,
  }) : super(key: key);

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // Label
        CustomText(
          text: label,
          fontSize: AppSizes.tSmall,
          textColor: Theme.of(context).colorScheme.onSurface,
          fontWeight: FontWeight.normal,
          textAlign: TextAlign.center,
        ),
        // Text Form
        gapH4,
        TextFormField(
          controller: controller,
          obscureText: isPassword,
          keyboardType: keyboardType,
          validator: validator,
          decoration: InputDecoration(hintText: hint),
          style: TextStyle(
            fontSize: AppSizes.tSmall,
            fontWeight: FontWeight.normal,
            color: Theme.of(context).colorScheme.onSurface,
          ),
        ),
      ],
    );
  }
}
