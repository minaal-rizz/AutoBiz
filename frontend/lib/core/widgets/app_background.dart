import 'dart:ui';

import 'package:flutter/material.dart';

class AppBackground extends StatelessWidget {
  final Widget child;

  const AppBackground({super.key, required this.child});

  @override
  Widget build(BuildContext context) {
    return Stack(
      children: [
        // Base background
        Container(
          decoration: const BoxDecoration(
            gradient: LinearGradient(
              begin: Alignment.topLeft,
              end: Alignment.bottomRight,
              colors: [
                Color(0xFFE8ECFF), // soft indigo
                Color(0xFFF4F6FF), // very light blue-white
                Color(0xFFFFEEF2), // light red/pink
                Color(0xFFFDF7FA), // warm white
              ],
              stops: [0.0, 0.38, 0.72, 1.0],
            ),
          ),
        ),

        // Stronger top header shade
        Positioned(
          top: -180,
          left: -120,
          child: _BackgroundGlow(
            size: 520,
            color: const Color(0xFF6366F1), // indigo
            opacity: 0.34,
            blur: 95,
          ),
        ),

        // Top-center light red shade for header visibility
        Positioned(
          top: -170,
          left: MediaQuery.of(context).size.width * 0.28,
          child: const _BackgroundGlow(
            size: 480,
            color: Color(0xFFFF8FA3), // light red/pink
            opacity: 0.24,
            blur: 100,
          ),
        ),

        // Top-right soft indigo shade
        const Positioned(
          top: -150,
          right: -130,
          child: _BackgroundGlow(
            size: 430,
            color: Color(0xFF818CF8),
            opacity: 0.22,
            blur: 95,
          ),
        ),

        // Right-side pink glow behind cards
        const Positioned(
          top: 170,
          right: -170,
          child: _BackgroundGlow(
            size: 520,
            color: Color(0xFFFFB4C2),
            opacity: 0.26,
            blur: 110,
          ),
        ),

        // Lower indigo glow behind cards
        const Positioned(
          bottom: -180,
          left: 220,
          child: _BackgroundGlow(
            size: 560,
            color: Color(0xFF4F46E5),
            opacity: 0.18,
            blur: 120,
          ),
        ),

        // Lower light red glow
        const Positioned(
          bottom: -160,
          right: 120,
          child: _BackgroundGlow(
            size: 480,
            color: Color(0xFFFFCDD5),
            opacity: 0.25,
            blur: 115,
          ),
        ),

        // Soft frosted overlay to avoid harsh colors
        Container(color: Colors.white.withOpacity(0.16)),

        // Header readability layer
        Positioned(
          top: 0,
          left: 0,
          right: 0,
          height: 96,
          child: IgnorePointer(
            child: ClipRect(
              child: BackdropFilter(
                filter: ImageFilter.blur(sigmaX: 12, sigmaY: 12),
                child: Container(
                  decoration: BoxDecoration(
                    gradient: LinearGradient(
                      begin: Alignment.topCenter,
                      end: Alignment.bottomCenter,
                      colors: [
                        Colors.white.withOpacity(0.42),
                        Colors.white.withOpacity(0.18),
                        Colors.white.withOpacity(0.02),
                      ],
                    ),
                  ),
                ),
              ),
            ),
          ),
        ),

        // Extra top-left glass shine
        IgnorePointer(
          child: Container(
            decoration: BoxDecoration(
              gradient: RadialGradient(
                center: const Alignment(-0.85, -0.95),
                radius: 0.9,
                colors: [
                  Colors.white.withOpacity(0.55),
                  Colors.white.withOpacity(0.16),
                  Colors.transparent,
                ],
              ),
            ),
          ),
        ),

        child,
      ],
    );
  }
}

class _BackgroundGlow extends StatelessWidget {
  final double size;
  final Color color;
  final double opacity;
  final double blur;

  const _BackgroundGlow({
    required this.size,
    required this.color,
    required this.opacity,
    required this.blur,
  });

  @override
  Widget build(BuildContext context) {
    return IgnorePointer(
      child: ImageFiltered(
        imageFilter: ImageFilter.blur(sigmaX: blur, sigmaY: blur),
        child: Container(
          height: size,
          width: size,
          decoration: BoxDecoration(
            shape: BoxShape.circle,
            color: color.withOpacity(opacity),
          ),
        ),
      ),
    );
  }
}
