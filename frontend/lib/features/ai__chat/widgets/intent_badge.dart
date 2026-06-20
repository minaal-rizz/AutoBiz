import 'package:business_automation_app/core/widgets/glass_box.dart';
import 'package:flutter/material.dart';

class IntentBadge extends StatelessWidget {
  final String intent;

  const IntentBadge({super.key, required this.intent});

  static const Color _indigoDeep = Color(0xFF3730A3);

  @override
  Widget build(BuildContext context) {
    final label = intent.replaceAll('_', ' ');
    final icon = _intentIcon(intent);
    final badgeWidth = _intentBadgeWidth(label);

    return GlassBox(
      width: badgeWidth,
      height: 24,
      borderRadius: 10,
      color: Colors.white,
      opacity: 0.22,
      blur: 18,
      border: 1,
      borderColor: const Color(0xFFE8E7F5),
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
      alignment: Alignment.center,
      shadows: [
        BoxShadow(
          color: Colors.black.withOpacity(0.035),
          blurRadius: 10,
          offset: const Offset(0, 4),
        ),
      ],
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(icon, style: const TextStyle(fontSize: 10)),
          const SizedBox(width: 4),
          Flexible(
            child: Text(
              label,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(
                fontSize: 10,
                fontWeight: FontWeight.w700,
                color: _indigoDeep,
              ),
            ),
          ),
        ],
      ),
    );
  }

  String _intentIcon(String intent) {
    switch (intent) {
      case 'email_read':
      case 'email_write':
        return '📧';
      case 'image_gen':
        return '🖼️';
      case 'video_gen':
        return '🎬';
      case 'rag_upload':
        return '📤';
      case 'rag_query':
        return '🔍';
      case 'rag_delete':
        return '🗑️';
      case 'workspace':
        return '🔧';
      default:
        return '💬';
    }
  }

  double _intentBadgeWidth(String label) {
    final painter = TextPainter(
      text: TextSpan(
        text: label,
        style: const TextStyle(fontSize: 10, fontWeight: FontWeight.w600),
      ),
      maxLines: null,
      textDirection: TextDirection.ltr,
    )..layout(maxWidth: 180);

    return (painter.size.width + 34).clamp(70.0, 180.0);
  }
}
