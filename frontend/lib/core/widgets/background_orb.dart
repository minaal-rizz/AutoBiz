import 'package:flutter/material.dart';

class BackgroundOrb extends StatelessWidget {
  final double size;
  final Color color;
  final double opacity;
  final double blurRadius;
  final double spreadRadius;

  final double? top;
  final double? bottom;
  final double? left;
  final double? right;

  const BackgroundOrb({
    Key? key,
    required this.size,
    required this.color,
    required this.opacity,
    this.blurRadius = 90,
    this.spreadRadius = 30,
    this.top,
    this.bottom,
    this.left,
    this.right,
  }) : super(key: key);

  @override
  Widget build(BuildContext context) {
    return Positioned(
      top: top,
      bottom: bottom,
      left: left,
      right: right,
      child: Container(
        width: size,
        height: size,
        decoration: BoxDecoration(
          shape: BoxShape.circle,
          color: color.withOpacity(opacity),
          boxShadow: [
            BoxShadow(
              color: color.withOpacity(opacity),
              blurRadius: blurRadius,
              spreadRadius: spreadRadius,
            ),
          ],
        ),
      ),
    );
  }
}
