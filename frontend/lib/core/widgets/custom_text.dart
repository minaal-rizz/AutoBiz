import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

import '../theme/app_colors.dart';

class CustomText extends StatelessWidget {
  final String text;
  final int? maxLines;
  final FontWeight fontWeight;
  final double fontSize;
  final double bottomMargin;
  final double rightMargin;
  final double leftMargin;
  final double? topMargin;
  final double? textWidth;
  final Color textColor;
  final TextAlign textAlign;
  final TextOverflow? overflow;
  final bool textVisible;

  const CustomText({
    super.key,
    required this.text,
    this.fontWeight = FontWeight.bold,
    required this.fontSize,
    this.textColor = AppColors.primaryLight,
    this.topMargin,
    this.bottomMargin = 0,
    this.rightMargin = 0,
    this.leftMargin = 0,
    this.textAlign = TextAlign.left,
    this.maxLines,
    this.overflow,
    this.textVisible = true,
    this.textWidth,
  });

  @override
  Widget build(BuildContext context) {
    // Determine the effective top margin; default to 0 if not provided
    final double defaultTopMargin = topMargin ?? 0.0;
    
    return Visibility(
      visible: textVisible,
      child: Padding(
        padding: EdgeInsets.only(
          top: defaultTopMargin,
          bottom: bottomMargin,
          right: rightMargin,
          left: leftMargin,
        ),
        child: SizedBox(
          width: textWidth,
          child: Text(
            text,
            textAlign: textAlign,
            softWrap: true,
            maxLines: maxLines,
            overflow: overflow,
            style: GoogleFonts.poppins(
              fontWeight: fontWeight,
              fontSize: fontSize,
              color: textColor,
            ),
          ),
        ),
      ),
    );
  }
}
