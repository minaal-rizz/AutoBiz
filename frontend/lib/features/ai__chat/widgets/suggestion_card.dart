import 'package:business_automation_app/core/constants/colors.dart';
import 'package:business_automation_app/core/widgets/custom_text.dart';
import 'package:business_automation_app/core/widgets/glass_box.dart';
import 'package:flutter/material.dart';

class SugestionCards extends StatelessWidget {
  final String label;
  final Function(String) onTap;
  const SugestionCards({super.key, required this.label, required this.onTap});

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: () => onTap(label),
      child: GlassBox(
        width: 190,
        height: 35,
        borderRadius: 10,
        color: Colors.white,
        opacity: 0.22,
        blur: 20,
        border: 1,
        borderColor: const Color(0xFFE9E8F7),
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 9),
        child: CustomText(
          text: label,
          fontSize: 11,
          textColor: MColors.textDark,
          maxLines: 1,
          overflow: TextOverflow.ellipsis,
          fontWeight: FontWeight.w500,
        ),
      ),
    );
  }
}
