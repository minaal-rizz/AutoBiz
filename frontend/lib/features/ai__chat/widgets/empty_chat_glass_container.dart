import 'package:business_automation_app/core/constants/colors.dart';
import 'package:business_automation_app/core/widgets/custom_text.dart';
import 'package:business_automation_app/core/widgets/glass_box.dart';
import 'package:business_automation_app/features/ai__chat/widgets/suggestion_card.dart';
import 'package:flutter/material.dart';

class EmptyChatGlassContainer extends StatelessWidget {
  final double height;
  final EdgeInsetsGeometry margin;
  final EdgeInsetsGeometry padding;
  final TextEditingController messageController;
  final VoidCallback sendMessage;

  const EmptyChatGlassContainer({
    super.key,
    this.height = 430,
    this.margin = const EdgeInsets.symmetric(horizontal: 28),
    this.padding = const EdgeInsets.symmetric(horizontal: 20, vertical: 30),
    required this.messageController,
    required this.sendMessage,
  });

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Padding(
        padding: margin,
        child: GlassBox(
          width: double.infinity,
          height: height,
          borderRadius: 40,
          color: Colors.white,
          opacity: 0.10,
          blur: 30,
          border: 0,
          borderColor: Colors.white,
          padding: padding,
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              // Title
              CustomText(
                textWidth: 450,
                text: 'What can i automate today?',
                fontSize: 22,
                textAlign: TextAlign.center,
                textColor: MColors.textDark,
                fontWeight: FontWeight.bold,
              ),

              // Quick Suggestions
              const SizedBox(height: 30),

              Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  SugestionCards(
                    label: 'Read my latest emails',
                    onTap: (label) {
                      messageController.text = label.replaceAll(
                        RegExp(r'^[\s]+\s'),
                        '',
                      );
                      sendMessage();
                    },
                  ),
                  SugestionCards(
                    label: 'Generate a product image',
                    onTap: (label) {
                      messageController.text = label.replaceAll(
                        RegExp(r'^[\s]+\s'),
                        '',
                      );
                      sendMessage();
                    },
                  ),
                  SugestionCards(
                    label: 'Search my documents',
                    onTap: (label) {
                      messageController.text = label.replaceAll(
                        RegExp(r'^[\s]+\s'),
                        '',
                      );
                      sendMessage();
                    },
                  ),
                  SugestionCards(
                    label: 'What can you do?',
                    onTap: (label) {
                      messageController.text = label.replaceAll(
                        RegExp(r'^[\s]+\s'),
                        '',
                      );
                      sendMessage();
                    },
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}
