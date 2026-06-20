import 'dart:ui';

import 'package:business_automation_app/core/constants/colors.dart';
import 'package:business_automation_app/core/widgets/custom_text.dart';
import 'package:flutter/material.dart';
import 'package:business_automation_app/features/tool/model/tool_model.dart';

class DashboardView extends StatelessWidget {
  final String companyType;
  final String companySize;
  final List<ToolModel> connectedTools;
  final VoidCallback onAddIntegrationTap;

  const DashboardView({
    Key? key,
    required this.companyType,
    required this.companySize,
    required this.connectedTools,
    required this.onAddIntegrationTap,
  }) : super(key: key);

  @override
  Widget build(BuildContext context) {
    return SingleChildScrollView(
      key: const ValueKey('dashboard_view'),
      padding: const EdgeInsets.symmetric(horizontal: 32.0, vertical: 24.0),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          _buildOverviewSection(),
          const SizedBox(height: 48),

          _buildActivitySection(),
        ],
      ),
    );
  }

  Widget _buildOverviewSection() {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Expanded(flex: 2, child: _buildMetricCards()),

        const SizedBox(width: 32),

        Expanded(flex: 1, child: _buildConnectedTools()),
      ],
    );
  }

  Widget _buildMetricCards() {
    return Wrap(
      spacing: 24,
      runSpacing: 24,
      children: [
        _GlassDashboardCard(
          index: 0,
          title: 'Company Type',
          value: companyType,
          icon: Icons.domain_rounded,
          iconColor: const Color(0xFF4F46E5),
        ),
        _GlassDashboardCard(
          index: 1,
          title: 'Company Size',
          value: companySize,
          icon: Icons.groups_rounded,
          iconColor: const Color(0xFFFF6B81),
        ),
      ],
    );
  }

  Widget _buildConnectedTools() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text(
          'Connected Tools',
          style: TextStyle(
            fontSize: 16,
            color: Color(0xFF111827),
            fontWeight: FontWeight.w800,
          ),
        ),

        const SizedBox(height: 16),

        GridView.builder(
          shrinkWrap: true,
          physics: const NeverScrollableScrollPhysics(),
          gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
            crossAxisCount: 2,
            crossAxisSpacing: 16,
            mainAxisSpacing: 16,
            childAspectRatio: 2.0,
          ),
          itemCount: connectedTools.isEmpty ? 1 : connectedTools.length,
          itemBuilder: (context, index) {
            if (connectedTools.isEmpty) {
              return _GlassAddToolCard(
                index: index,
                label: 'Add Integration',
                onTap: onAddIntegrationTap,
              );
            }

            final tool = connectedTools[index];

            return _GlassConnectedToolCard(
              index: index,
              toolName: tool.name.isNotEmpty ? tool.name : 'Unknown Tool',
              description: tool.providerAccountEmail?.trim().isNotEmpty == true
                  ? tool.providerAccountEmail!
                  : 'Connected',
              icon: tool.icon,
              iconColor: tool.color,
            );
          },
        ),
      ],
    );
  }

  Widget _buildActivitySection() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text(
          'Recent Automation Activity',
          style: TextStyle(
            fontSize: 20,
            color: Color(0xFF111827),
            fontWeight: FontWeight.w800,
          ),
        ),
        const SizedBox(height: 24),
        Container(
          width: double.infinity,
          decoration: BoxDecoration(
            color: Colors.white.withOpacity(0.4),
            borderRadius: BorderRadius.circular(24),
            border: Border.all(color: Colors.white.withOpacity(0.5), width: 1.5),
            boxShadow: [
              BoxShadow(
                color: const Color(0xFF4F46E5).withOpacity(0.04),
                blurRadius: 24,
                offset: const Offset(0, 10),
              ),
            ],
          ),
          child: ClipRRect(
            borderRadius: BorderRadius.circular(24),
            child: BackdropFilter(
              filter: ImageFilter.blur(sigmaX: 20, sigmaY: 20),
              child: Padding(
                padding: const EdgeInsets.all(24.0),
                child: Column(
                  children: [
                    _buildActivityRow(
                      icon: Icons.mark_email_read_rounded,
                      iconColor: const Color(0xFF4F46E5),
                      title: 'Sent 4 emails to potential leads',
                      time: '10 mins ago',
                      isLast: false,
                    ),
                    _buildActivityRow(
                      icon: Icons.camera_alt_rounded,
                      iconColor: const Color(0xFFFF8FA3),
                      title: 'New Instagram post ready for review',
                      time: '1 hr ago',
                      isLast: false,
                    ),
                    _buildActivityRow(
                      icon: Icons.share_rounded,
                      iconColor: const Color(0xFF0EA5E9),
                      title: 'Scheduled LinkedIn post',
                      time: '2 hrs ago',
                      isLast: false,
                    ),
                    _buildActivityRow(
                      icon: Icons.chat_bubble_rounded,
                      iconColor: const Color(0xFFF59E0B),
                      title: 'Twitter engagement updated',
                      time: '3 hrs ago',
                      isLast: false,
                    ),
                    _buildActivityRow(
                      icon: Icons.folder_shared_rounded,
                      iconColor: const Color(0xFF10B981),
                      title: 'Google Drive folder updated with new assets',
                      time: '5 hrs ago',
                      isLast: true,
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildActivityRow({
    required IconData icon,
    required Color iconColor,
    required String title,
    required String time,
    required bool isLast,
  }) {
    return Column(
      children: [
        Row(
          children: [
            _GlassIconBox(
              icon: icon,
              color: iconColor,
              size: 42,
              iconSize: 20,
            ),
            const SizedBox(width: 16),
            Expanded(
              child: Text(
                title,
                style: const TextStyle(
                  fontSize: 14,
                  fontWeight: FontWeight.w600,
                  color: Color(0xFF1F2937),
                ),
              ),
            ),
            Text(
              time,
              style: TextStyle(
                fontSize: 12,
                fontWeight: FontWeight.w500,
                color: const Color(0xFF6B7280),
              ),
            ),
          ],
        ),
        if (!isLast)
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 16.0),
            child: Divider(
              color: const Color(0xFF1F2937).withOpacity(0.08),
              height: 1,
            ),
          ),
      ],
    );
  }
}

class _GlassDashboardCard extends StatefulWidget {
  final int index;
  final String title;
  final String value;
  final IconData icon;
  final Color iconColor;

  const _GlassDashboardCard({
    required this.index,
    required this.title,
    required this.value,
    required this.icon,
    required this.iconColor,
  });

  @override
  State<_GlassDashboardCard> createState() => _GlassDashboardCardState();
}

class _GlassDashboardCardState extends State<_GlassDashboardCard>
    with SingleTickerProviderStateMixin {
  bool _isHovered = false;

  late final AnimationController _shineController;
  late final Animation<double> _shineAnimation;

  @override
  void initState() {
    super.initState();

    _shineController = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 850),
    );

    _shineAnimation = CurvedAnimation(
      parent: _shineController,
      curve: Curves.easeInOutCubic,
      reverseCurve: Curves.easeInOutCubic,
    );
  }

  @override
  void dispose() {
    _shineController.dispose();
    super.dispose();
  }

  void _onHoverEnter() {
    setState(() => _isHovered = true);
    _shineController.forward();
  }

  void _onHoverExit() {
    setState(() => _isHovered = false);
    _shineController.reverse();
  }

  @override
  Widget build(BuildContext context) {
    return _FadeSlideIn(
      index: widget.index,
      child: MouseRegion(
        onEnter: (_) => _onHoverEnter(),
        onExit: (_) => _onHoverExit(),
        child: AnimatedScale(
          scale: _isHovered ? 1.025 : 1.0,
          duration: const Duration(milliseconds: 220),
          curve: Curves.easeOut,
          child: SizedBox(
            width: 270,
            child: _GlassBox(
              isHovered: _isHovered,
              child: Stack(
                children: [
                  Padding(
                    padding: const EdgeInsets.all(18),
                    child: Row(
                      mainAxisAlignment: MainAxisAlignment.start,
                      children: [
                        _GlassIconBox(
                          icon: widget.icon,
                          color: widget.iconColor,
                        ),

                        const SizedBox(width: 14),

                        Expanded(
                          child: Column(
                            mainAxisAlignment: MainAxisAlignment.center,
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              CustomText(
                                text: widget.title,
                                fontSize: 15,
                                fontWeight: FontWeight.bold,
                                textColor: MColors.textDark,
                              ),
                              CustomText(
                                text: widget.value,
                                fontSize: 10,
                                fontWeight: FontWeight.w500,
                                textColor: MColors.textDark,
                              ),
                            ],
                          ),
                        ),
                      ],
                    ),
                  ),

                  _GlassShine(animation: _shineAnimation),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _GlassConnectedToolCard extends StatefulWidget {
  final int index;
  final String toolName;
  final String description;
  final IconData icon;
  final Color iconColor;

  const _GlassConnectedToolCard({
    required this.index,
    required this.toolName,
    required this.description,
    required this.icon,
    required this.iconColor,
  });

  @override
  State<_GlassConnectedToolCard> createState() =>
      _GlassConnectedToolCardState();
}

class _GlassConnectedToolCardState extends State<_GlassConnectedToolCard>
    with SingleTickerProviderStateMixin {
  bool _isHovered = false;

  late final AnimationController _shineController;
  late final Animation<double> _shineAnimation;

  @override
  void initState() {
    super.initState();

    _shineController = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 850),
    );

    _shineAnimation = CurvedAnimation(
      parent: _shineController,
      curve: Curves.easeInOutCubic,
      reverseCurve: Curves.easeInOutCubic,
    );
  }

  @override
  void dispose() {
    _shineController.dispose();
    super.dispose();
  }

  void _onHoverEnter() {
    setState(() => _isHovered = true);
    _shineController.forward();
  }

  void _onHoverExit() {
    setState(() => _isHovered = false);
    _shineController.reverse();
  }

  @override
  Widget build(BuildContext context) {
    return _FadeSlideIn(
      index: widget.index,
      child: MouseRegion(
        onEnter: (_) => _onHoverEnter(),
        onExit: (_) => _onHoverExit(),
        child: AnimatedScale(
          scale: _isHovered ? 1.025 : 1.0,
          duration: const Duration(milliseconds: 220),
          curve: Curves.easeOut,
          child: _GlassBox(
            isHovered: _isHovered,
            child: Stack(
              children: [
                Padding(
                  padding: const EdgeInsets.all(14),
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      _GlassIconBox(
                        icon: widget.icon,
                        color: widget.iconColor,
                        size: 34,
                        iconSize: 18,
                      ),

                      const SizedBox(width: 12),

                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              widget.toolName,
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: const TextStyle(
                                color: Color(0xFF111827),
                                fontSize: 13,
                                fontWeight: FontWeight.w800,
                              ),
                            ),

                            const SizedBox(height: 4),

                            Text(
                              widget.description,
                              maxLines: 2,
                              overflow: TextOverflow.ellipsis,
                              style: TextStyle(
                                color: const Color(
                                  0xFF111827,
                                ).withOpacity(0.58),
                                fontSize: 10,
                                height: 1.3,
                                fontWeight: FontWeight.w500,
                              ),
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
                ),

                _GlassShine(animation: _shineAnimation),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _GlassAddToolCard extends StatefulWidget {
  final int index;
  final String label;
  final VoidCallback onTap;

  const _GlassAddToolCard({
    required this.index,
    required this.label,
    required this.onTap,
  });

  @override
  State<_GlassAddToolCard> createState() => _GlassAddToolCardState();
}

class _GlassAddToolCardState extends State<_GlassAddToolCard>
    with SingleTickerProviderStateMixin {
  bool _isHovered = false;

  late final AnimationController _shineController;
  late final Animation<double> _shineAnimation;

  @override
  void initState() {
    super.initState();

    _shineController = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 850),
    );

    _shineAnimation = CurvedAnimation(
      parent: _shineController,
      curve: Curves.easeInOutCubic,
      reverseCurve: Curves.easeInOutCubic,
    );
  }

  @override
  void dispose() {
    _shineController.dispose();
    super.dispose();
  }

  void _onHoverEnter() {
    setState(() => _isHovered = true);
    _shineController.forward();
  }

  void _onHoverExit() {
    setState(() => _isHovered = false);
    _shineController.reverse();
  }

  @override
  Widget build(BuildContext context) {
    return _FadeSlideIn(
      index: widget.index,
      child: MouseRegion(
        onEnter: (_) => _onHoverEnter(),
        onExit: (_) => _onHoverExit(),
        child: AnimatedScale(
          scale: _isHovered ? 1.025 : 1.0,
          duration: const Duration(milliseconds: 220),
          curve: Curves.easeOut,
          child: InkWell(
            onTap: widget.onTap,
            borderRadius: BorderRadius.circular(24),
            child: _GlassBox(
              isHovered: _isHovered,
              child: Stack(
                children: [
                  Padding(
                    padding: const EdgeInsets.all(14),
                    child: Row(
                      children: [
                        const _GlassIconBox(
                          icon: Icons.add_rounded,
                          color: Color(0xFF4F46E5),
                          size: 34,
                          iconSize: 20,
                        ),

                        const SizedBox(width: 12),

                        Expanded(
                          child: Text(
                            widget.label,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(
                              color: Color(0xFF111827),
                              fontSize: 13,
                              fontWeight: FontWeight.w800,
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),

                  _GlassShine(animation: _shineAnimation),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _GlassBox extends StatelessWidget {
  final Widget child;
  final bool isHovered;

  const _GlassBox({required this.child, required this.isHovered});

  @override
  Widget build(BuildContext context) {
    return AnimatedContainer(
      duration: const Duration(milliseconds: 220),
      curve: Curves.easeOut,
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(24),
        boxShadow: [
          BoxShadow(
            color: Colors.white.withOpacity(isHovered ? 0.34 : 0.22),
            blurRadius: isHovered ? 24 : 16,
            spreadRadius: -10,
            offset: const Offset(-8, -8),
          ),
          BoxShadow(
            color: const Color(0xFF4F46E5).withOpacity(isHovered ? 0.16 : 0.07),
            blurRadius: isHovered ? 34 : 22,
            spreadRadius: -8,
            offset: Offset(0, isHovered ? 16 : 10),
          ),
          BoxShadow(
            color: const Color(0xFFFF8FA3).withOpacity(isHovered ? 0.14 : 0.06),
            blurRadius: isHovered ? 30 : 18,
            spreadRadius: -10,
            offset: const Offset(10, 12),
          ),
        ],
      ),
      child: ClipRRect(
        borderRadius: BorderRadius.circular(24),
        child: BackdropFilter(
          filter: ImageFilter.blur(
            sigmaX: isHovered ? 30 : 24,
            sigmaY: isHovered ? 30 : 24,
          ),
          child: Container(
            decoration: BoxDecoration(
              borderRadius: BorderRadius.circular(24),
              gradient: LinearGradient(
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
                colors: [
                  Colors.white.withOpacity(isHovered ? 0.76 : 0.64),
                  Colors.white.withOpacity(isHovered ? 0.46 : 0.34),
                  Colors.white.withOpacity(isHovered ? 0.24 : 0.16),
                ],
              ),
            ),
            child: child,
          ),
        ),
      ),
    );
  }
}

class _GlassIconBox extends StatelessWidget {
  final IconData icon;
  final Color color;
  final double size;
  final double iconSize;

  const _GlassIconBox({
    required this.icon,
    required this.color,
    this.size = 38,
    this.iconSize = 20,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      height: size,
      width: size,
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(11),
        gradient: LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: [
            Colors.white.withOpacity(0.78),
            Colors.white.withOpacity(0.34),
          ],
        ),
        boxShadow: [
          BoxShadow(
            color: color.withOpacity(0.16),
            blurRadius: 18,
            offset: const Offset(0, 8),
          ),
        ],
      ),
      child: Icon(icon, color: color, size: iconSize),
    );
  }
}

class _GlassShine extends StatelessWidget {
  final Animation<double> animation;

  const _GlassShine({required this.animation});

  @override
  Widget build(BuildContext context) {
    return Positioned.fill(
      child: IgnorePointer(
        child: AnimatedBuilder(
          animation: animation,
          builder: (context, _) {
            final shinePosition = -1.25 + (animation.value * 2.5);

            return Opacity(
              opacity: animation.value,
              child: Transform.translate(
                offset: Offset(shinePosition * 300, 0),
                child: Transform.rotate(
                  angle: -0.45,
                  child: Container(
                    width: 90,
                    decoration: BoxDecoration(
                      gradient: LinearGradient(
                        begin: Alignment.topCenter,
                        end: Alignment.bottomCenter,
                        colors: [
                          Colors.white.withOpacity(0.0),
                          Colors.white.withOpacity(0.38),
                          Colors.white.withOpacity(0.0),
                        ],
                      ),
                    ),
                  ),
                ),
              ),
            );
          },
        ),
      ),
    );
  }
}

class _FadeSlideIn extends StatelessWidget {
  final int index;
  final Widget child;

  const _FadeSlideIn({required this.index, required this.child});

  @override
  Widget build(BuildContext context) {
    return TweenAnimationBuilder<double>(
      tween: Tween(begin: 0, end: 1),
      duration: Duration(milliseconds: 500 + index * 80),
      curve: Curves.easeOutCubic,
      builder: (context, value, child) {
        return Opacity(
          opacity: value,
          child: Transform.translate(
            offset: Offset(0, 24 * (1 - value)),
            child: Transform.scale(scale: 0.96 + (0.04 * value), child: child),
          ),
        );
      },
      child: child,
    );
  }
}
