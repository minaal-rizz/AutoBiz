import 'package:business_automation_app/core/constants/colors.dart';
import 'package:business_automation_app/core/widgets/custom_text.dart';
import 'package:business_automation_app/core/widgets/glass_box.dart';
import 'package:flutter/material.dart';

class UserInputMessageItem extends StatelessWidget {
  final String message;
  final String timeText;
  final double maxWidth;

  const UserInputMessageItem({
    super.key,
    required this.message,
    required this.timeText,
    required this.maxWidth,
  });

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 14),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.end,
        mainAxisAlignment: MainAxisAlignment.end,
        children: [
          Flexible(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.end,
              children: [
                ConstrainedBox(
                  constraints: BoxConstraints(
                    maxWidth: maxWidth,
                    minHeight: 44,
                  ),
                  child: GlassBox(
                    borderRadius: 20,
                    color: Colors.white,
                    opacity: 0.20,
                    blur: 24,
                    border: 0,
                    borderColor: Colors.white.withOpacity(0.42),
                    padding: const EdgeInsets.symmetric(
                      horizontal: 14,
                      vertical: 11,
                    ),
                    alignment: Alignment.centerLeft,
                    shadows: [
                      BoxShadow(
                        color: Colors.black.withOpacity(0.045),
                        blurRadius: 18,
                        offset: const Offset(0, 8),
                      ),
                    ],
                    child: SelectableText(
                      message,
                      textAlign: TextAlign.left,
                      style: TextStyle(
                        fontSize: 12,
                        height: 1.5,
                        color: MColors.textDark,
                      ),
                    ),
                  ),
                ),
                Padding(
                  padding: const EdgeInsets.only(top: 4, right: 2),
                  child: CustomText(
                    text: timeText,
                    fontSize: 10,
                    textColor: MColors.textDark,
                    fontWeight: FontWeight.w500,
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(width: 8),
        ],
      ),
    );
  }
}
