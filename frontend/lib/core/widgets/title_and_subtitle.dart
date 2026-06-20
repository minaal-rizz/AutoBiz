import 'package:business_automation_app/core/constants/colors.dart';
import 'package:business_automation_app/core/widgets/custom_text.dart';
import 'package:flutter/material.dart';

class TitleAndSubtitle extends StatefulWidget {
  final String title;
  final double titleSize;
  final FontWeight titleWeight;
  final Color titleColor;
  final String subtitle;
  final double subtitleSize;
  final FontWeight subtitleWeight;
  final Color subtitleColor;
  final double topMargin;

  const TitleAndSubtitle({
    super.key,
    required this.title,
    required this.titleSize,
    this.titleWeight = FontWeight.bold,
    this.titleColor = MColors.textDark,
    required this.subtitle,
    required this.subtitleSize,
    this.subtitleWeight = FontWeight.normal,
    this.subtitleColor = MColors.textDark,
    this.topMargin = 0,
  });

  @override
  State<TitleAndSubtitle> createState() => _TitleAndSubtitleState();
}

class _TitleAndSubtitleState extends State<TitleAndSubtitle> {
  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // Title
        CustomText(
          text: widget.title,
          fontSize: widget.titleSize,
          fontWeight: widget.titleWeight,
          maxLines: 1,
          textColor: widget.titleColor,
          overflow: TextOverflow.ellipsis,
          topMargin: widget.topMargin,
        ),

        // Subtitle
        CustomText(
          text: widget.subtitle,
          fontSize: widget.subtitleSize,
          textColor: widget.subtitleColor,
          fontWeight: widget.subtitleWeight,
          maxLines: 1,
          topMargin: widget.topMargin,
        ),
      ],
    );
  }
}
