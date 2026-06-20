import 'dart:ui';

import 'package:business_automation_app/core/constants/colors.dart';
import 'package:business_automation_app/core/widgets/custom_text.dart';
import 'package:flutter/material.dart';
import 'package:business_automation_app/core/helper/session_storage.dart';
import 'package:business_automation_app/core/network/api_service.dart';
import 'package:business_automation_app/features/tool/model/tool_model.dart';

class ToolsView extends StatefulWidget {
  final String searchQuery;
  const ToolsView({super.key, required this.searchQuery});

  @override
  State<ToolsView> createState() => _ToolsViewState();
}

class _ToolsViewState extends State<ToolsView> {
  // Loading State
  bool _isLoading = true;

  // Tool List State
  List<ToolModel> _tools = [];

  // Fetch tools from the API
  Future<void> _fetchTools() async {
    try {
      final userId = await SessionStorage.getUserId();

      if (userId == null) {
        setState(() => _isLoading = false);
        return;
      }

      final response = await ApiService.get('/tools?user_id=$userId');

      if (response['success'] == true) {
        final List data = response['tools'] ?? [];

        setState(() {
          _tools = data.map((item) => ToolModel.fromJson(item)).toList();
          _isLoading = false;
        });
      } else {
        setState(() => _isLoading = false);
      }
    } catch (e) {
      debugPrint('Failed to fetch tools: $e');
      setState(() => _isLoading = false);
    }
  }

  // Function to open tool dialog
  Future<void> _openToolDialog(ToolModel tool) async {
    showDialog(
      context: context,
      builder: (_) {
        return _ToolConnectionDialog(
          tool: tool,
          onConnect: () async {
            Navigator.pop(context);
            await _connectTool(tool);
          },
          onDisconnect: () async {
            Navigator.pop(context);
            await _disconnectTool(tool);
          },
        );
      },
    );
  }

  // Function to connect a tool
  Future<void> _connectTool(ToolModel tool) async {
    try {
      final userId = await SessionStorage.getUserId();

      if (userId == null) return;

      final response = await ApiService.post('/tools/${tool.slug}/connect', {
        'user_id': userId,
      });

      if (response['success'] == true) {
        final authUrl = response['auth_url'];

        if (authUrl != null) {
          // For web, open this URL using url_launcher.
          // For now, showing message.
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(content: Text('Open OAuth URL for ${tool.name}: $authUrl')),
          );
        } else {
          // Connected successfully
          await _fetchTools();
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(content: Text('${tool.name} connected successfully')),
          );
        }
      } else {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(response['message'] ?? 'Failed to connect ${tool.name}')),
        );
      }
    } catch (e) {
      debugPrint('Connect tool failed: $e');
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text('Failed to connect ${tool.name}')));
    }
  }

  // Function to disconnect a tool
  Future<void> _disconnectTool(ToolModel tool) async {
    try {
      final userId = await SessionStorage.getUserId();

      if (userId == null) return;

      final response = await ApiService.post('/tools/${tool.slug}/disconnect', {
        'user_id': userId,
      });

      if (response['success'] == true) {
        await _fetchTools();

        ScaffoldMessenger.of(
          context,
        ).showSnackBar(SnackBar(content: Text('${tool.name} disconnected')));
      }
    } catch (e) {
      debugPrint('Disconnect tool failed: $e');
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Failed to disconnect ${tool.name}')),
      );
    }
  }

  // Search
  List<ToolModel> get _filteredTools {
    final query = widget.searchQuery.trim().toLowerCase();

    if (query.isEmpty) return _tools;

    return _tools.where((tool) {
      return tool.name.toLowerCase().contains(query) ||
          tool.description.toLowerCase().contains(query) ||
          tool.provider.toLowerCase().contains(query);
    }).toList();
  }

  // Initialize state
  @override
  void initState() {
    super.initState();
    _fetchTools();
  }

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 32.0, vertical: 8.0),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Expanded(
            child: _isLoading
                ? const Center(child: CircularProgressIndicator())
                : _filteredTools.isEmpty
                ? const Center(
                    child: Text(
                      'No tools found',
                      style: TextStyle(
                        fontSize: 16,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  )
                : LayoutBuilder(
                    builder: (context, constraints) {
                      final width = constraints.maxWidth;

                      int crossAxisCount = 4;
                      if (width < 700) {
                        crossAxisCount = 1;
                      } else if (width < 1000) {
                        crossAxisCount = 2;
                      } else if (width < 1300) {
                        crossAxisCount = 3;
                      }

                      return GridView.builder(
                        padding: const EdgeInsets.only(top: 18, bottom: 32),
                        itemCount: _filteredTools.length,
                        gridDelegate: SliverGridDelegateWithFixedCrossAxisCount(
                          crossAxisCount: crossAxisCount,
                          crossAxisSpacing: 20,
                          mainAxisSpacing: 20,
                          childAspectRatio: 2.1,
                        ),
                        itemBuilder: (context, index) {
                          final tool = _filteredTools[index];

                          return ToolCard(
                            tool: tool,
                            index: index,
                            onTap: () => _openToolDialog(tool),
                          );
                        },
                      );
                    },
                  ),
          ),
        ],
      ),
    );
  }
}

// Tool card item
class ToolCard extends StatefulWidget {
  final ToolModel tool;
  final int index;
  final VoidCallback onTap;

  const ToolCard({
    super.key,
    required this.tool,
    required this.index,
    required this.onTap,
  });

  @override
  State<ToolCard> createState() => _ToolCardState();
}

class _ToolCardState extends State<ToolCard>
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
    final tool = widget.tool;

    return TweenAnimationBuilder<double>(
      tween: Tween(begin: 0, end: 1),
      duration: Duration(milliseconds: 500 + widget.index * 80),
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
      child: MouseRegion(
        onEnter: (_) => _onHoverEnter(),
        onExit: (_) => _onHoverExit(),
        child: AnimatedScale(
          scale: _isHovered ? 1.025 : 1.0,
          duration: const Duration(milliseconds: 220),
          curve: Curves.easeOut,
          child: AnimatedContainer(
            duration: const Duration(milliseconds: 220),
            curve: Curves.easeOut,
            decoration: BoxDecoration(
              borderRadius: BorderRadius.circular(26),

              // No border, only soft glass depth
              boxShadow: [
                BoxShadow(
                  color: Colors.white.withOpacity(_isHovered ? 0.40 : 0.26),
                  blurRadius: _isHovered ? 26 : 18,
                  spreadRadius: -10,
                  offset: const Offset(-8, -8),
                ),
                BoxShadow(
                  color: const Color(
                    0xFF4F46E5,
                  ).withOpacity(_isHovered ? 0.18 : 0.08),
                  blurRadius: _isHovered ? 38 : 24,
                  spreadRadius: -8,
                  offset: Offset(0, _isHovered ? 18 : 12),
                ),
                BoxShadow(
                  color: const Color(
                    0xFFFF8FA3,
                  ).withOpacity(_isHovered ? 0.16 : 0.07),
                  blurRadius: _isHovered ? 34 : 20,
                  spreadRadius: -10,
                  offset: const Offset(10, 12),
                ),
              ],
            ),
            child: ClipRRect(
              borderRadius: BorderRadius.circular(26),
              child: BackdropFilter(
                filter: ImageFilter.blur(
                  sigmaX: _isHovered ? 32 : 26,
                  sigmaY: _isHovered ? 32 : 26,
                ),
                child: InkWell(
                  onTap: widget.onTap,
                  borderRadius: BorderRadius.circular(26),
                  splashColor: Colors.white.withOpacity(0.16),
                  hoverColor: Colors.white.withOpacity(0.04),
                  highlightColor: Colors.white.withOpacity(0.06),
                  child: Stack(
                    children: [
                      // Main ultra glass body
                      Container(
                        padding: const EdgeInsets.all(18),
                        decoration: BoxDecoration(
                          borderRadius: BorderRadius.circular(20),

                          // No border here
                          gradient: LinearGradient(
                            begin: Alignment.topLeft,
                            end: Alignment.bottomRight,
                            colors: [
                              Colors.white.withOpacity(
                                _isHovered ? 0.76 : 0.66,
                              ),
                              Colors.white.withOpacity(
                                _isHovered ? 0.46 : 0.34,
                              ),
                              Colors.white.withOpacity(
                                _isHovered ? 0.24 : 0.16,
                              ),
                            ],
                          ),
                        ),
                        child: Stack(
                          children: [
                            Row(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                // Glass icon circle
                                Container(
                                  height: 35,
                                  width: 35,
                                  decoration: BoxDecoration(
                                    shape: BoxShape.rectangle,
                                    borderRadius: BorderRadius.circular(10),
                                    gradient: LinearGradient(
                                      begin: Alignment.topLeft,
                                      end: Alignment.bottomRight,
                                      colors: [
                                        Colors.white.withOpacity(0.72),
                                        Colors.white.withOpacity(0.28),
                                      ],
                                    ),
                                    boxShadow: [
                                      BoxShadow(
                                        color: tool.color.withOpacity(0.16),
                                        blurRadius: 18,
                                        offset: const Offset(0, 8),
                                      ),
                                    ],
                                  ),
                                  child: Icon(
                                    tool.icon,
                                    color: tool.color,
                                    size: 20,
                                  ),
                                ),

                                const SizedBox(width: 14),

                                // Tool Name and Description
                                Expanded(
                                  child: Padding(
                                    padding: const EdgeInsets.only(right: 76),
                                    child: Column(
                                      crossAxisAlignment:
                                          CrossAxisAlignment.start,
                                      children: [
                                        CustomText(
                                          text: tool.name,
                                          textColor: MColors.textDark,
                                          fontWeight: FontWeight.bold,
                                          fontSize: 15,
                                          maxLines: 1,
                                          overflow: TextOverflow.ellipsis,
                                        ),
                                        CustomText(
                                          text:
                                              tool.providerAccountEmail ??
                                              tool.description,
                                          textColor: MColors.textDark,
                                          fontWeight: FontWeight.w500,
                                          fontSize: 11,
                                        ),
                                      ],
                                    ),
                                  ),
                                ),
                              ],
                            ),
                          ],
                        ),
                      ),

                      // Hover glass shine - forward on hover, backward on exit
                      Positioned.fill(
                        child: IgnorePointer(
                          child: AnimatedBuilder(
                            animation: _shineAnimation,
                            builder: (context, _) {
                              final shinePosition =
                                  -1.25 + (_shineAnimation.value * 2.5);

                              return Opacity(
                                opacity: _shineAnimation.value,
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
                                            Colors.white.withOpacity(0.46),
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
                      ),

                      // Soft internal glass glow, not a border
                      Positioned(
                        top: 0,
                        left: 0,
                        right: 0,
                        height: 70,
                        child: IgnorePointer(
                          child: Container(
                            decoration: BoxDecoration(
                              gradient: LinearGradient(
                                begin: Alignment.topCenter,
                                end: Alignment.bottomCenter,
                                colors: [
                                  Colors.white.withOpacity(
                                    _isHovered ? 0.34 : 0.22,
                                  ),
                                  Colors.white.withOpacity(0.06),
                                  Colors.transparent,
                                ],
                              ),
                            ),
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

// Tool connect dialog
class _ToolConnectionDialog extends StatelessWidget {
  final ToolModel tool;
  final VoidCallback onConnect;
  final VoidCallback onDisconnect;

  const _ToolConnectionDialog({
    required this.tool,
    required this.onConnect,
    required this.onDisconnect,
  });

  @override
  Widget build(BuildContext context) {
    final active = tool.isConnected;

    return Dialog(
      backgroundColor: Colors.transparent,
      elevation: 0,
      child: ClipRRect(
        borderRadius: BorderRadius.circular(24),
        child: BackdropFilter(
          filter: ImageFilter.blur(sigmaX: 24, sigmaY: 24),
          child: Container(
            width: 420,
            padding: const EdgeInsets.all(24),
            decoration: BoxDecoration(
              color: Colors.white.withOpacity(0.76),
              borderRadius: BorderRadius.circular(24),
              boxShadow: [
                BoxShadow(
                  color: Colors.black.withOpacity(0.12),
                  blurRadius: 30,
                  offset: const Offset(0, 16),
                ),
              ],
            ),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                CircleAvatar(
                  radius: 30,
                  backgroundColor: tool.color.withOpacity(0.12),
                  child: Icon(tool.icon, color: tool.color, size: 30),
                ),
                const SizedBox(height: 18),
                Text(
                  tool.name,
                  style: const TextStyle(
                    color: Colors.black,
                    fontSize: 22,
                    fontWeight: FontWeight.w800,
                  ),
                ),
                const SizedBox(height: 8),
                Text(
                  active
                      ? 'This tool is connected to ${tool.providerAccountEmail ?? 'your account'}.'
                      : tool.description,
                  textAlign: TextAlign.center,
                  style: const TextStyle(
                    fontSize: 13,
                    color: Colors.black,
                    height: 1.4,
                  ),
                ),
                const SizedBox(height: 24),
                SizedBox(
                  width: double.infinity,
                  height: 46,
                  child: ElevatedButton(
                    onPressed: active ? onDisconnect : onConnect,
                    style: ElevatedButton.styleFrom(
                      backgroundColor: active ? Colors.redAccent : tool.color,
                      foregroundColor: Colors.white,
                      elevation: 0,
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(14),
                      ),
                    ),
                    child: Text(
                      active ? 'Disconnect Tool' : 'Connect ${tool.name}',
                      style: const TextStyle(fontWeight: FontWeight.w700),
                    ),
                  ),
                ),
                const SizedBox(height: 10),
                TextButton(
                  onPressed: () => Navigator.pop(context),
                  child: const Text('Cancel'),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
