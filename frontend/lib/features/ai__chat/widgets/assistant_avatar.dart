import 'package:business_automation_app/core/widgets/glass_box.dart'
    show GlassBox;
import 'package:flutter/material.dart';

class AssistantAvatar extends StatelessWidget {
  const AssistantAvatar({super.key});

  static const Color _indigoDeep = Color(0xFF3730A3);
  static const Color _indigoMid = Color(0xFF6366F1);

  @override
  Widget build(BuildContext context) {
    return GlassBox(
      width: 32,
      height: 32,
      borderRadius: 11,
      color: Colors.white,
      opacity: 0.22,
      blur: 18,
      border: 1,
      borderColor: Colors.white,
      child: Container(
        width: 32,
        height: 32,
        decoration: BoxDecoration(
          gradient: const LinearGradient(
            colors: [_indigoDeep, _indigoMid],
            begin: Alignment.topLeft,
            end: Alignment.bottomRight,
          ),
          borderRadius: BorderRadius.circular(11),
        ),
        child: const Icon(
          Icons.auto_awesome_rounded,
          color: Colors.white,
          size: 16,
        ),
      ),
    );
  }
}
