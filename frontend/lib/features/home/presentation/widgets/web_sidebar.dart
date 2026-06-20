import 'dart:ui';
import 'package:flutter/material.dart';

/// A reusable light glassmorphism sidebar widget for the web dashboard.
class WebSidebar extends StatelessWidget {
  final int selectedIndex;
  final Function(int) onItemSelected;

  const WebSidebar({
    Key? key,
    required this.selectedIndex,
    required this.onItemSelected,
  }) : super(key: key);

  static const Color _primary = Color(0xFF6366F1);
  static const Color _primaryDark = Color(0xFF4F46E5);
  static const Color _textDark = Color(0xFF1F2937);
  static const Color _textSoft = Color(0xFF667085);

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: 260,
      child: Stack(
        children: [
          // Light pastel background
          _buildSidebarBackground(),

          // Soft glass layer
          ClipRRect(
            borderRadius: BorderRadius.zero,
            child: BackdropFilter(
              filter: ImageFilter.blur(sigmaX: 18, sigmaY: 18),
              child: Container(
                decoration: BoxDecoration(
                  color: Colors.white.withOpacity(0.18),
                  border: Border(
                    right: BorderSide(
                      color: Colors.white.withOpacity(0.35),
                      width: 1,
                    ),
                  ),
                  boxShadow: [
                    BoxShadow(
                      color: Colors.white.withOpacity(0.12),
                      blurRadius: 20,
                      offset: const Offset(4, 0),
                    ),
                  ],
                ),
              ),
            ),
          ),

          // Content
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              // Logo Area
              Padding(
                padding: const EdgeInsets.symmetric(
                  horizontal: 24.0,
                  vertical: 32.0,
                ),
                child: Row(
                  children: [
                    Container(
                      width: 34,
                      height: 34,
                      decoration: BoxDecoration(
                        color: Colors.white.withOpacity(0.35),
                        borderRadius: BorderRadius.circular(12),
                        border: Border.all(
                          color: Colors.white.withOpacity(0.55),
                        ),
                        boxShadow: [
                          BoxShadow(
                            color: _primary.withOpacity(0.08),
                            blurRadius: 14,
                            offset: const Offset(0, 6),
                          ),
                        ],
                      ),
                      child: const Icon(
                        Icons.business_center_rounded,
                        color: _primary,
                        size: 21,
                      ),
                    ),
                    const SizedBox(width: 12),
                    const Text(
                      'AutoBiz',
                      style: TextStyle(
                        fontSize: 19,
                        fontWeight: FontWeight.w800,
                        letterSpacing: 0.2,
                        color: _textDark,
                      ),
                    ),
                  ],
                ),
              ),

              const SizedBox(height: 14),

              // Menu Items
              Expanded(
                child: ListView(
                  padding: const EdgeInsets.symmetric(horizontal: 16.0),
                  children: [
                    _buildMenuItem(
                      index: 0,
                      icon: Icons.dashboard_rounded,
                      title: 'Dashboard',
                    ),
                    _buildMenuItem(
                      index: 1,
                      icon: Icons.auto_awesome_rounded,
                      title: 'AI Assistant',
                    ),
                    _buildMenuItem(
                      index: 2,
                      icon: Icons.account_tree_rounded,
                      title: 'Tools',
                    ),
                    _buildMenuItem(
                      index: 3,
                      icon: Icons.mail_outline_rounded,
                      title: 'Emaili',
                    ),
                    _buildMenuItem(
                      index: 4,
                      icon: Icons.image_rounded,
                      title: 'Image Generation',
                    ),
                    _buildMenuItem(
                      index: 5,
                      icon: Icons.folder_rounded,
                      title: 'Documents',
                    ),
                  ],
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  // ── Light Background ──────────────────────────────────────────────────────

  Widget _buildSidebarBackground() {
    return Container(
      decoration: const BoxDecoration(
        gradient: LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: [
            Color(0xFFF8FAFF),
            Color(0xFFF7F8FF),
            Color(0xFFF3F7FF),
            Color(0xFFF9FBFF),
          ],
        ),
      ),
      child: Stack(
        children: [
          // Left bluish glow
          Positioned(
            top: -70,
            left: -60,
            child: _backgroundOrb(
              size: 170,
              color: const Color(0xFF8AB4F8),
              opacity: 0.18,
            ),
          ),

          // Purple soft glow
          Positioned(
            top: 120,
            right: -75,
            child: _backgroundOrb(
              size: 150,
              color: const Color(0xFFA78BFA),
              opacity: 0.12,
            ),
          ),

          // Bottom subtle lavender glow
          Positioned(
            bottom: -90,
            left: -40,
            child: _backgroundOrb(
              size: 210,
              color: const Color(0xFFC4B5FD),
              opacity: 0.16,
            ),
          ),

          // Very subtle white overlay
          Positioned.fill(
            child: Container(color: Colors.white.withOpacity(0.10)),
          ),

          // Light grid
          Positioned.fill(child: CustomPaint(painter: _SidebarGridPainter())),
        ],
      ),
    );
  }

  static Widget _backgroundOrb({
    required double size,
    required Color color,
    required double opacity,
  }) {
    return Container(
      width: size,
      height: size,
      decoration: BoxDecoration(
        shape: BoxShape.circle,
        color: color.withOpacity(opacity),
        boxShadow: [
          BoxShadow(
            color: color.withOpacity(opacity),
            blurRadius: 75,
            spreadRadius: 24,
          ),
        ],
      ),
    );
  }

  // ── Menu Item ─────────────────────────────────────────────────────────────

  Widget _buildMenuItem({
    required int index,
    required IconData icon,
    required String title,
  }) {
    final isSelected = selectedIndex == index;

    return Container(
      margin: const EdgeInsets.only(bottom: 10.0),
      child: ClipRRect(
        borderRadius: BorderRadius.circular(18),
        child: BackdropFilter(
          filter: ImageFilter.blur(
            sigmaX: isSelected ? 14 : 0,
            sigmaY: isSelected ? 14 : 0,
          ),
          child: AnimatedContainer(
            duration: const Duration(milliseconds: 220),
            curve: Curves.easeOut,
            decoration: BoxDecoration(
              borderRadius: BorderRadius.circular(18),
              color: isSelected
                  ? Colors.white.withOpacity(0.32)
                  : Colors.transparent,
              border: Border.all(
                color: isSelected
                    ? Colors.white.withOpacity(0.45)
                    : Colors.transparent,
              ),
              boxShadow: isSelected
                  ? [
                      BoxShadow(
                        color: _primary.withOpacity(0.08),
                        blurRadius: 14,
                        offset: const Offset(0, 6),
                      ),
                    ]
                  : [],
            ),
            child: ListTile(
              dense: true,
              minLeadingWidth: 26,
              horizontalTitleGap: 10,
              contentPadding: const EdgeInsets.symmetric(
                horizontal: 16,
                vertical: 4,
              ),
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(18),
              ),
              leading: Icon(
                icon,
                color: isSelected ? _primaryDark : _textSoft,
                size: 18,
              ),
              title: Text(
                title,
                style: TextStyle(
                  color: isSelected ? _primaryDark : _textSoft,
                  fontWeight: isSelected ? FontWeight.w700 : FontWeight.w500,
                  fontSize: 12.5,
                  letterSpacing: 0.15,
                ),
              ),
              onTap: () => onItemSelected(index),
            ),
          ),
        ),
      ),
    );
  }
}

class _SidebarGridPainter extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    final paint = Paint()
      ..color = Colors.white.withOpacity(0.12)
      ..strokeWidth = 1;

    const spacing = 44.0;

    for (double x = 0; x < size.width; x += spacing) {
      canvas.drawLine(Offset(x, 0), Offset(x, size.height), paint);
    }

    for (double y = 0; y < size.height; y += spacing) {
      canvas.drawLine(Offset(0, y), Offset(size.width, y), paint);
    }
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}
