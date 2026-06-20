import 'dart:ui';

import 'package:business_automation_app/features/tool/model/tool_model.dart';
import 'package:business_automation_app/features/tool/screens/tool_view.dart';
import 'package:flutter/material.dart';
import 'package:business_automation_app/core/helper/session_storage.dart';
import 'package:business_automation_app/core/network/api_service.dart';

import 'package:business_automation_app/core/widgets/app_background.dart';
import 'package:business_automation_app/features/home/presentation/widgets/web_sidebar.dart';
import 'package:business_automation_app/features/home/presentation/widgets/web_header.dart';
import 'package:business_automation_app/features/home/presentation/widgets/ai_chat_view.dart';
import 'package:business_automation_app/features/home/presentation/widgets/dashboard_view.dart';
import 'package:business_automation_app/features/home/presentation/widgets/emaili_view.dart';
import 'package:business_automation_app/features/home/presentation/widgets/image_generation_view.dart';
import 'package:business_automation_app/features/home/presentation/widgets/document_view.dart';

class WebHomeScreen extends StatefulWidget {
  const WebHomeScreen({Key? key}) : super(key: key);

  @override
  State<WebHomeScreen> createState() => _WebHomeScreenState();
}

class _WebHomeScreenState extends State<WebHomeScreen> {
  final TextEditingController _toolsSearchController = TextEditingController();
  String _toolsSearchQuery = '';

  // User Variables
  String? userId;

  // Company / Dashboard Variables
  String _userName = 'Unknown User';
  String _companyName = 'Company Not Setup';
  String _companyType = '-';
  String _companySize = '-';

  // State Variables

  // State
  bool _isLoading = true;

  // Navigation Variables
  int _selectedIndex = 0;

  // Connected Tools
  List<ToolModel> _connectedTools = [];

  // Init State
  @override
  void initState() {
    super.initState();
    _loadUser();
  }

  @override
  void dispose() {
    _toolsSearchController.dispose();
    super.dispose();
  }

  // Load User ID from Session Storage
  // Then fetch dashboard data and connected tools
  Future<void> _loadUser() async {
    final sessionUserId = await SessionStorage.getUserId();

    if (sessionUserId == null) {
      if (mounted) {
        setState(() {
          _isLoading = false;
        });
      }
      return;
    }

    if (mounted) {
      setState(() {
        userId = sessionUserId;
      });
    }

    debugPrint("loadUser -> uid: $sessionUserId");

    await _fetchDashboardData(sessionUserId);
    await _fetchConnectedTools(sessionUserId);

    if (mounted) {
      setState(() {
        _isLoading = false;
      });
    }
  }

  // Fetch Dashboard / Profile Data
  // Gets user info and business/company details
  Future<void> _fetchDashboardData(String uid) async {
    try {
      final response = await ApiService.get('/users/$uid/profile');

      if (response['success'] == true) {
        final userData = response['user'];
        final businessData = response['business'];

        if (mounted) {
          setState(() {
            _userName =
                "${userData['first_name'] ?? ''} ${userData['last_name'] ?? ''}"
                    .trim();

            if (_userName.isEmpty) {
              _userName = 'User';
            }

            if (businessData != null) {
              _companyName =
                  businessData['company_name'] ?? 'Company Not Setup';
              _companyType = businessData['industry_type'] ?? 'N/A';
              _companySize = businessData['company_size'] ?? 'N/A';
            }
          });
        }
      }
    } catch (e) {
      debugPrint('Failed to load profile: $e');

      if (mounted) {
        setState(() {
          _isLoading = false;
        });
      }
    }
  }

  // Fetch Connected Tools
  // Only stores tools where isConnected == true
  Future<void> _fetchConnectedTools(String uid) async {
    try {
      final response = await ApiService.get('/tools?user_id=$uid');

      if (response['success'] == true) {
        final List data = response['tools'] ?? [];

        final tools = data.map((item) => ToolModel.fromJson(item)).toList();

        if (mounted) {
          setState(() {
            _connectedTools = tools.where((tool) => tool.isConnected).toList();
            
            // Add hardcoded tools
            _connectedTools.addAll([
              ToolModel(
                id: 'mock_1',
                name: 'Notion',
                slug: 'notion',
                description: 'Workspace',
                baseColor: '#000000',
                provider: 'notion',
                authType: 'oauth',
                isActive: true,
                connectionStatus: 'connected',
                providerAccountEmail: 'workspace@autobiz.com',
              ),
              ToolModel(
                id: 'mock_2',
                name: 'Slack',
                slug: 'slack',
                description: 'Communication',
                baseColor: '#E01E5A',
                provider: 'slack',
                authType: 'oauth',
                isActive: true,
                connectionStatus: 'connected',
                providerAccountEmail: 'team@autobiz.com',
              ),
              ToolModel(
                id: 'mock_3',
                name: 'Salesforce',
                slug: 'salesforce',
                description: 'CRM',
                baseColor: '#00A1E0',
                provider: 'salesforce',
                authType: 'oauth',
                isActive: true,
                connectionStatus: 'connected',
                providerAccountEmail: 'crm@autobiz.com',
              ),
            ]);
          });
        }
      }
    } catch (e) {
      debugPrint('Failed to load connected tools: $e');
    }
  }

  // Sidebar Navigation Handler
  // Updates the selected menu item/page
  void _onMenuItemSelected(int index) {
    setState(() {
      _selectedIndex = index;
    });
  }

  // Go To Tools Page
  // Used when user clicks "Add Integration" card
  void _goToToolsPage() {
    setState(() {
      _selectedIndex = 2;
    });
  }

  // Build Selected Page
  // Decides which page to show based on selected sidebar index

  Widget _buildSelectedPage() {
    if (_selectedIndex == 1) {
      return const AiChatView(key: ValueKey('ai_chat'));
    }

    if (_selectedIndex == 2) {
      return ToolsView(
        key: const ValueKey('tools_view'),
        searchQuery: _toolsSearchQuery,
      );
    }

    if (_selectedIndex == 3) {
      return const EmailiView();
    }

    if (_selectedIndex == 4) {
      return const ImageGenerationView();
    }

    if (_selectedIndex == 5) {
      return const DocumentView();
    }

    return DashboardView(
      key: const ValueKey('dashboard_view'),
      companyType: _companyType,
      companySize: _companySize,
      connectedTools: _connectedTools,
      onAddIntegrationTap: _goToToolsPage,
    );
  }

  Widget _buildToolsHeaderSearchBar() {
    return ClipRRect(
      borderRadius: BorderRadius.circular(14),
      child: BackdropFilter(
        filter: ImageFilter.blur(sigmaX: 20, sigmaY: 20),
        child: Container(
          width: 250,
          height: 38,
          decoration: BoxDecoration(
            color: Colors.white.withOpacity(0.62),
            borderRadius: BorderRadius.circular(14),
            boxShadow: [
              BoxShadow(
                color: Colors.black.withOpacity(0.06),
                blurRadius: 18,
                offset: const Offset(0, 8),
              ),
            ],
          ),
          child: TextField(
            controller: _toolsSearchController,
            onChanged: (value) {
              setState(() {
                _toolsSearchQuery = value;
              });
            },
            style: const TextStyle(
              fontSize: 12,
              color: Color(0xFF1F2937),
              fontWeight: FontWeight.w600,
            ),
            cursorColor: const Color(0xFF4F46E5),
            decoration: InputDecoration(
              hintText: 'Search tools...',
              hintStyle: TextStyle(
                color: const Color(0xFF1F2937).withOpacity(0.42),
                fontSize: 12,
                fontWeight: FontWeight.w500,
              ),
              prefixIcon: Icon(
                Icons.search_rounded,
                color: const Color(0xFF1F2937).withOpacity(0.55),
                size: 17,
              ),
              suffixIcon: _toolsSearchQuery.isNotEmpty
                  ? IconButton(
                      padding: EdgeInsets.zero,
                      icon: Icon(
                        Icons.close_rounded,
                        color: const Color(0xFF1F2937).withOpacity(0.45),
                        size: 16,
                      ),
                      onPressed: () {
                        _toolsSearchController.clear();

                        setState(() {
                          _toolsSearchQuery = '';
                        });
                      },
                    )
                  : null,
              filled: true,
              fillColor: Colors.transparent,
              contentPadding: const EdgeInsets.symmetric(
                horizontal: 12,
                vertical: 9,
              ),
              border: InputBorder.none,
              enabledBorder: InputBorder.none,
              focusedBorder: InputBorder.none,
            ),
          ),
        ),
      ),
    );
  }

  // Build Method
  // Main web layout:
  // Sidebar + shared background + header + selected page content
  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.white,
      body: Row(
        children: [
          // Sidebar Dashboard
          WebSidebar(
            selectedIndex: _selectedIndex,
            onItemSelected: _onMenuItemSelected,
          ),

          // Main Body Content
          Expanded(
            child: _isLoading
                ? const Center(child: CircularProgressIndicator())
                : AppBackground(
                    child: Column(
                      mainAxisAlignment: MainAxisAlignment.start,
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        // Reusable Header
                        WebHeader(
                          userName: _userName,
                          companyName: _companyName,
                          trailing: _selectedIndex == 2
                              ? _buildToolsHeaderSearchBar()
                              : null,
                        ),

                        // Dynamic Body Area
                        Expanded(
                          child: AnimatedSwitcher(
                            duration: const Duration(milliseconds: 300),
                            switchInCurve: Curves.easeOutCubic,
                            switchOutCurve: Curves.easeInCubic,

                            // This prevents AnimatedSwitcher from centering
                            // the page vertically during transitions.
                            layoutBuilder:
                                (
                                  Widget? currentChild,
                                  List<Widget> previousChildren,
                                ) {
                                  return Stack(
                                    alignment: Alignment.topLeft,
                                    children: <Widget>[
                                      ...previousChildren,
                                      if (currentChild != null) currentChild,
                                    ],
                                  );
                                },

                            child: _buildSelectedPage(),
                          ),
                        ),
                      ],
                    ),
                  ),
          ),
        ],
      ),
    );
  }
}
