import 'package:business_automation_app/core/constants/colors.dart';
import 'package:business_automation_app/core/widgets/custom_text.dart';
import 'package:business_automation_app/core/widgets/glass_box.dart';
import 'package:flutter/material.dart';

import 'assistant_avatar.dart';
import 'intent_badge.dart';
import 'typing_indicator.dart';

class AiReplyMessageItem extends StatelessWidget {
  final String message;
  final String timeText;
  final double maxWidth;
  final bool isLoading;
  final bool isError;
  final String? intent;

  const AiReplyMessageItem({
    super.key,
    required this.message,
    required this.timeText,
    required this.maxWidth,
    this.isLoading = false,
    this.isError = false,
    this.intent,
  });

  @override
  Widget build(BuildContext context) {
    final bool showIntentBadge =
        intent != null && intent!.isNotEmpty && !isLoading && !isError;

    return Padding(
      padding: const EdgeInsets.only(bottom: 14),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.end,
        mainAxisAlignment: MainAxisAlignment.start,
        children: [
          const AssistantAvatar(),
          const SizedBox(width: 8),
          Flexible(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                if (showIntentBadge)
                  Padding(
                    padding: const EdgeInsets.only(bottom: 4, left: 2),
                    child: IntentBadge(intent: intent!),
                  ),
                ConstrainedBox(
                  constraints: BoxConstraints(
                    maxWidth: maxWidth,
                    minWidth: isLoading ? 62 : 56,
                    minHeight: 44,
                  ),
                  child: GlassBox(
                    borderRadius: 20,
                    color: isError ? const Color(0xFFFEF2F2) : Colors.white,
                    opacity: isError ? 0.34 : 0.20,
                    blur: 24,
                    border: 1,
                    borderColor: const Color(0xFFEAE8F6),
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
                    child: isLoading
                        ? const TypingIndicator()
                        : SelectableText(
                            message,
                            style: TextStyle(
                              fontSize: 12,
                              height: 1.5,
                              color: isError
                                  ? const Color(0xFFB91C1C)
                                  : const Color(0xFF1E1B4B),
                            ),
                          ),
                  ),
                ),
                Padding(
                  padding: const EdgeInsets.only(top: 4, left: 2),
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
        ],
      ),
    );
  }
}
