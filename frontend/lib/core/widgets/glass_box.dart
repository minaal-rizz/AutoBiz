import 'package:flutter/material.dart';
import 'package:flutter_glass_morphism/flutter_glass_morphism.dart';

class GlassBox extends StatelessWidget {
  final double? width;
  final double? height;
  final double borderRadius;
  final Widget child;
  final Color color;
  final double opacity;
  final double blur;
  final double border;
  final EdgeInsetsGeometry? padding;
  final AlignmentGeometry alignment;
  final Color? borderColor;
  final List<BoxShadow>? shadows;

  const GlassBox({
    super.key,
    this.width,
    this.height,
    required this.borderRadius,
    required this.child,
    required this.color,
    this.opacity = 0.12,
    this.blur = 20,
    this.border = 1,
    this.padding,
    this.alignment = Alignment.center,
    this.borderColor,
    this.shadows,
  });

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: width,
      height: height,
      child: GlassMorphismMaterial(
        blurIntensity: blur,
        opacity: opacity,
        backgroundOpacity: 0.55,
        glassThickness: border,
        tintColor: color,
        borderRadius: BorderRadius.circular(borderRadius),
        adaptToBackground: true,
        enableBackgroundDistortion: true,
        enableGlassBorder: true,
        shadows:
            shadows ??
            [
              BoxShadow(
                color: Colors.black.withOpacity(0.035),
                blurRadius: 24,
                offset: const Offset(0, 10),
              ),
            ],
        child: Container(
          alignment: alignment,
          padding: padding,
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(borderRadius),
            border: Border.all(
              color: (borderColor ?? Colors.white).withOpacity(0.42),
              width: border,
            ),
          ),
          child: child,
        ),
      ),
    );
  }
}
