import 'package:business_automation_app/core/constants/app_sizes.dart';
import 'package:business_automation_app/core/theme/app_colors.dart';
import 'package:business_automation_app/core/widgets/custom_button.dart';
import 'package:business_automation_app/core/widgets/custom_text.dart';
import 'package:flutter/material.dart';

class AppDialogs {
  // ---------------------------
  // COMMON DIALOG CONTAINER
  // ---------------------------
  static Widget _buildDialog({
    required BuildContext context,
    required IconData icon,
    required Color iconColor,
    required String title,
    required String content,
    required String buttonText,
    required VoidCallback onPressed,
  }) {
    final screenWidth = MediaQuery.of(context).size.width;

    return Dialog(
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(AppSizes.rExtraLarge),
      ),
      child: SizedBox(
        width: screenWidth * 0.2, // 🔥 responsive width
        child: Padding(
          padding: const EdgeInsets.all(20),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(icon, color: iconColor, size: AppSizes.p64),
              gapH16,
              CustomText(
                text: title,
                fontSize: AppSizes.tH3,
                fontWeight: FontWeight.bold,
                textAlign: TextAlign.center,
              ),
              gapH12,
              CustomText(
                text: content,
                textAlign: TextAlign.center,
                fontWeight: FontWeight.normal,
                fontSize: AppSizes.tSmall,
              ),
              gapH24,
              SizedBox(
                width: 140,
                child: CustomButton(text: buttonText, onPressed: onPressed),
              ),
            ],
          ),
        ),
      ),
    );
  }

  // ---------------------------
  // SUCCESS DIALOG
  // ---------------------------
  static void showSuccess({
    required BuildContext context,
    String? title,
    String? content,
    String? buttonText,
    VoidCallback? onOk,
  }) {
    showDialog(
      context: context,
      barrierDismissible: false,
      builder: (ctx) => _buildDialog(
        context: ctx,
        icon: Icons.check_circle_outline,
        iconColor: AppColors.success,
        title: title ?? 'Success',
        content: content ?? 'Operation completed successfully.',
        buttonText: buttonText ?? 'OK',
        onPressed: () {
          Navigator.of(ctx).pop();
          if (onOk != null) onOk();
        },
      ),
    );
  }

  // ---------------------------
  // ERROR DIALOG
  // ---------------------------
  static void showError({
    required BuildContext context,
    String? title,
    String? content,
    String? buttonText,
    VoidCallback? onOk,
  }) {
    showDialog(
      context: context,
      barrierDismissible: false,
      builder: (ctx) => _buildDialog(
        context: ctx,
        icon: Icons.error_outline,
        iconColor: AppColors.error,
        title: title ?? 'Error',
        content: content ?? 'Something went wrong.',
        buttonText: buttonText ?? 'OK',
        onPressed: () {
          Navigator.of(ctx).pop();
          if (onOk != null) onOk();
        },
      ),
    );
  }
}
