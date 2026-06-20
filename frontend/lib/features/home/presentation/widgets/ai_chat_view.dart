import 'dart:ui';

import 'package:business_automation_app/features/ai__chat/widgets/ai_reply_message_item.dart';
import 'package:business_automation_app/features/ai__chat/widgets/chat_input_bar.dart';
import 'package:business_automation_app/features/ai__chat/widgets/empty_chat_glass_container.dart';
import 'package:business_automation_app/features/ai__chat/widgets/user_input_message_item.dart';
import 'package:flutter/material.dart';

import 'package:business_automation_app/core/helper/session_storage.dart';
import 'package:business_automation_app/core/network/ai_service.dart';

/// A fully-connected AI chat view that communicates with the FastAPI
/// LangGraph backend via POST /chat/sync.
class AiChatView extends StatefulWidget {
  const AiChatView({Key? key}) : super(key: key);

  @override
  State<AiChatView> createState() => _AiChatViewState();
}

class _AiChatViewState extends State<AiChatView> with TickerProviderStateMixin {
  final TextEditingController _messageController = TextEditingController();
  final ScrollController _scrollController = ScrollController();
  final FocusNode _focusNode = FocusNode();

  final List<ChatMessage> _messages = [];

  String? _userId;
  String? _sessionId;
  bool _isLoading = false;
  bool _isInitializing = true;

  @override
  void dispose() {
    _messageController.dispose();
    _scrollController.dispose();
    _focusNode.dispose();
    super.dispose();
  }

  // ── Initialization ─────────────────────────────────────────────────────────

  Future<void> _initialize() async {
    _userId = await SessionStorage.getUserId() ?? 'anonymous';
    _sessionId = await AiService.newSession();

    if (mounted) {
      setState(() => _isInitializing = false);
    }
  }

  // ── Messaging ──────────────────────────────────────────────────────────────

  Future<void> _sendMessage() async {
    final text = _messageController.text.trim();
    if (text.isEmpty || _isLoading) return;

    _messageController.clear();
    _focusNode.requestFocus();

    _addMessage(
      ChatMessage(content: text, isUser: true, timestamp: DateTime.now()),
    );

    _addMessage(
      ChatMessage(
        content: '',
        isUser: false,
        timestamp: DateTime.now(),
        isLoading: true,
      ),
    );

    setState(() => _isLoading = true);
    _scrollToBottom();

    try {
      final response = await AiService.sendMessage(
        userId: _userId!,
        sessionId: _sessionId!,
        message: text,
      );

      _sessionId = response.sessionId.isNotEmpty
          ? response.sessionId
          : _sessionId;

      _replaceLoadingMessage(
        ChatMessage(
          content: response.finalResponse.isNotEmpty
              ? response.finalResponse
              : '(No response received)',
          isUser: false,
          timestamp: DateTime.now(),
          intent: response.intent,
        ),
      );
    } on AiServiceException catch (e) {
      _replaceLoadingMessage(
        ChatMessage(
          content: e.message,
          isUser: false,
          timestamp: DateTime.now(),
          isError: true,
        ),
      );
    } catch (e) {
      _replaceLoadingMessage(
        ChatMessage(
          content: 'An unexpected error occurred. Please try again.',
          isUser: false,
          timestamp: DateTime.now(),
          isError: true,
        ),
      );
    } finally {
      if (mounted) {
        setState(() => _isLoading = false);
        _scrollToBottom();
      }
    }
  }

  void _addMessage(ChatMessage message) {
    setState(() => _messages.add(message));
  }

  void _replaceLoadingMessage(ChatMessage replacement) {
    if (!mounted) return;

    setState(() {
      final idx = _messages.lastIndexWhere((m) => m.isLoading);
      if (idx != -1) {
        _messages[idx] = replacement;
      } else {
        _messages.add(replacement);
      }
    });
  }

  void _scrollToBottom() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scrollController.hasClients) {
        _scrollController.animateTo(
          _scrollController.position.maxScrollExtent,
          duration: const Duration(milliseconds: 350),
          curve: Curves.easeOut,
        );
      }
    });
  }

  // InitState
  @override
  void initState() {
    super.initState();
    _initialize();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.transparent,
      body: Stack(
        children: [
          // Soft glass wash only
          Positioned.fill(
            child: IgnorePointer(
              child: Container(
                decoration: BoxDecoration(
                  gradient: LinearGradient(
                    begin: Alignment.topLeft,
                    end: Alignment.bottomRight,
                    colors: [
                      const Color(0xFF4F46E5).withOpacity(0.06),
                      Colors.white.withOpacity(0.03),
                      const Color(0xFFFF8FA3).withOpacity(0.08),
                    ],
                  ),
                ),
              ),
            ),
          ),

          // Main Chat UI
          SafeArea(
            top: false,
            child: Padding(
              padding: const EdgeInsets.only(left: 28, right: 28, bottom: 20),
              child: Column(
                children: [
                  Expanded(
                    child: _isInitializing
                        ? _FadeInSlide(
                            child: Center(child: CircularProgressIndicator()),
                          )
                        : _messages.isEmpty
                        ? _FadeInSlide(
                            child: EmptyChatGlassContainer(
                              messageController: _messageController,
                              sendMessage: () {
                                _sendMessage();
                              },
                            ),
                          )
                        : _buildMessageList(),
                  ),

                  const SizedBox(height: 14),

                  _FadeInSlide(
                    beginOffset: const Offset(0, 0.08),
                    child: ChatInputBar(
                      controller: _messageController,
                      focusNode: _focusNode,
                      isLoading: _isLoading,
                      isInitializing: _isInitializing,
                      onSend: _sendMessage,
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

  // ── Message List ───────────────────────────────────────────────────────────

  Widget _buildMessageList() {
    return ListView.builder(
      controller: _scrollController,
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 20),
      itemCount: _messages.length,
      itemBuilder: (context, index) {
        final message = _messages[index];

        return _FadeInSlide(
          key: ValueKey(
            '${message.timestamp.millisecondsSinceEpoch}_${message.isUser}_${message.content}_${message.isLoading}',
          ),
          duration: const Duration(milliseconds: 360),
          beginOffset: Offset(message.isUser ? 0.08 : -0.08, 0.02),
          child: _buildMessageBubble(message),
        );
      },
    );
  }

  Widget _buildMessageBubble(ChatMessage message) {
    final maxBubbleWidth = MediaQuery.of(context).size.width * 0.3;
    final timeText = _formatTime(message.timestamp);

    if (message.isUser) {
      return UserInputMessageItem(
        message: message.content,
        timeText: timeText,
        maxWidth: maxBubbleWidth,
      );
    }

    return AiReplyMessageItem(
      message: message.content,
      timeText: timeText,
      maxWidth: maxBubbleWidth,
      isLoading: message.isLoading,
      isError: message.isError,
      intent: message.intent,
    );
  }
  // ── Helpers ────────────────────────────────────────────────────────────────

  String _formatTime(DateTime dt) {
    final h = dt.hour.toString().padLeft(2, '0');
    final m = dt.minute.toString().padLeft(2, '0');
    return '$h:$m';
  }
}

// ── Fade In Slide Animation ──────────────────────────────────────────────────

class _FadeInSlide extends StatefulWidget {
  final Widget child;
  final Duration duration;
  final Duration delay;
  final Offset beginOffset;

  const _FadeInSlide({
    Key? key,
    required this.child,
    this.duration = const Duration(milliseconds: 420),
    this.delay = Duration.zero,
    this.beginOffset = const Offset(0, 0.08),
  }) : super(key: key);

  @override
  State<_FadeInSlide> createState() => _FadeInSlideState();
}

class _FadeInSlideState extends State<_FadeInSlide>
    with SingleTickerProviderStateMixin {
  late final AnimationController _controller;
  late final Animation<double> _fadeAnimation;
  late final Animation<Offset> _slideAnimation;

  @override
  void initState() {
    super.initState();

    _controller = AnimationController(vsync: this, duration: widget.duration);

    _fadeAnimation = CurvedAnimation(
      parent: _controller,
      curve: Curves.easeOut,
    );

    _slideAnimation = Tween<Offset>(
      begin: widget.beginOffset,
      end: Offset.zero,
    ).animate(CurvedAnimation(parent: _controller, curve: Curves.easeOutCubic));

    Future.delayed(widget.delay, () {
      if (mounted) _controller.forward();
    });
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return FadeTransition(
      opacity: _fadeAnimation,
      child: SlideTransition(position: _slideAnimation, child: widget.child),
    );
  }
}

// ── Typing Indicator ─────────────────────────────────────────────────────────

class _TypingIndicator extends StatefulWidget {
  const _TypingIndicator();

  @override
  State<_TypingIndicator> createState() => _TypingIndicatorState();
}

class _TypingIndicatorState extends State<_TypingIndicator>
    with TickerProviderStateMixin {
  late final List<AnimationController> _controllers;
  late final List<Animation<double>> _animations;

  @override
  void initState() {
    super.initState();

    _controllers = List.generate(
      3,
      (i) => AnimationController(
        vsync: this,
        duration: const Duration(milliseconds: 500),
      ),
    );

    _animations = _controllers.map((c) {
      return Tween<double>(
        begin: 0,
        end: -6,
      ).animate(CurvedAnimation(parent: c, curve: Curves.easeInOut));
    }).toList();

    _startAnimation();
  }

  void _startAnimation() async {
    for (var i = 0; i < _controllers.length; i++) {
      await Future.delayed(Duration(milliseconds: i * 150));
      if (mounted) {
        _controllers[i].repeat(reverse: true);
      }
    }
  }

  @override
  void dispose() {
    for (final c in _controllers) {
      c.dispose();
    }
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      height: 20,
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: List.generate(3, (i) {
          return AnimatedBuilder(
            animation: _animations[i],
            builder: (_, __) {
              return Transform.translate(
                offset: Offset(0, _animations[i].value),
                child: Container(
                  width: 7,
                  height: 7,
                  margin: const EdgeInsets.symmetric(horizontal: 2.5),
                  decoration: const BoxDecoration(
                    color: Color(0xFF6366F1),
                    shape: BoxShape.circle,
                  ),
                ),
              );
            },
          );
        }),
      ),
    );
  }
}
