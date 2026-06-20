import 'package:flutter/material.dart';

class AppSizes {
  // Padding and Margins
  static const double p4 = 4.0;
  static const double p8 = 8.0;
  static const double p12 = 12.0;
  static const double p16 = 16.0;
  static const double p20 = 20.0;
  static const double p24 = 24.0;
  static const double p32 = 32.0;
  static const double p48 = 48.0;
  static const double p64 = 64.0;

  // Typography Sizes
  static const double tSmall = 12.0;
  static const double tBody = 14.0;
  static const double tBodyLarge = 16.0;
  static const double tH3 = 20.0;
  static const double tH2 = 24.0;
  static const double tH1 = 32.0;

  // Icon Sizes
  static const double iconSmall = 16.0;
  static const double iconMedium = 24.0;
  static const double iconLarge = 32.0;

  // Border Radius
  static const double rSmall = 8.0;
  static const double rMedium = 12.0;
  static const double rLarge = 16.0;
  static const double rExtraLarge = 24.0;

  // Component Sizes
  static const double buttonHeight = 48.0;
  static const double inputHeight = 56.0;
  static const double maxContentWidth = 800.0; // For web/desktop centering
}

// Helper widgets to create white space
const gapW4 = SizedBox(width: AppSizes.p4);
const gapW8 = SizedBox(width: AppSizes.p8);
const gapW12 = SizedBox(width: AppSizes.p12);
const gapW16 = SizedBox(width: AppSizes.p16);
const gapW24 = SizedBox(width: AppSizes.p24);
const gapW32 = SizedBox(width: AppSizes.p32);
const gapW48 = SizedBox(width: AppSizes.p48);

const gapH4 = SizedBox(height: AppSizes.p4);
const gapH8 = SizedBox(height: AppSizes.p8);
const gapH12 = SizedBox(height: AppSizes.p12);
const gapH16 = SizedBox(height: AppSizes.p16);
const gapH24 = SizedBox(height: AppSizes.p24);
const gapH32 = SizedBox(height: AppSizes.p32);
const gapH48 = SizedBox(height: AppSizes.p48);
