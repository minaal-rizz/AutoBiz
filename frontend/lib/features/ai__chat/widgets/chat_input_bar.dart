import 'dart:ui';

import 'package:business_automation_app/core/constants/colors.dart';
import 'package:flutter/material.dart';

class ChatInputBar extends StatelessWidget {
  final TextEditingController controller;
  final FocusNode focusNode;
  final bool isLoading;
  final bool isInitializing;
  final VoidCallback onSend;

  const ChatInputBar({
    super.key,
    required this.controller,
    required this.focusNode,
    required this.isLoading,
    required this.isInitializing,
    required this.onSend,
  });

  @override
  Widget build(BuildContext context) {
    final bool isDisabled = isLoading || isInitializing;

    return Container(
      padding: const EdgeInsets.fromLTRB(25, 10, 25, 25),
      child: Row(
        children: [
          Expanded(
            child: SizedBox(
              height: 52,
              child: Container(
                padding: const EdgeInsets.symmetric(horizontal: 15),
                decoration: BoxDecoration(
                  borderRadius: BorderRadius.circular(18),
                  color: Colors.white,
                ),
                child: Row(
                  children: [
                    Expanded(
                      child: TextField(
                        controller: controller,
                        focusNode: focusNode,
                        enabled: !isInitializing,
                        maxLines: 4,
                        minLines: 1,
                        textInputAction: TextInputAction.send,
                        style: const TextStyle(
                          fontSize: 12,
                          color: MColors.textDark,
                          fontWeight: FontWeight.w500,
                        ),
                        cursorColor: const Color(0xFF4F46E5),
                        decoration: InputDecoration(
                          hintText: isInitializing
                              ? 'Connecting…'
                              : 'Ask AutoBiz anything…',
                          hintStyle: TextStyle(
                            fontSize: 12,
                            color: MColors.textDark,
                            fontWeight: FontWeight.w500,
                          ),
                          border: InputBorder.none,
                          enabledBorder: InputBorder.none,
                          focusedBorder: InputBorder.none,
                          fillColor: Colors.transparent,
                          contentPadding: const EdgeInsets.symmetric(
                            vertical: 13,
                          ),
                        ),
                        onSubmitted: (_) {
                          if (!isDisabled) {
                            onSend();
                          }
                        },
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),

          const SizedBox(width: 10),

          ClipRRect(
            borderRadius: BorderRadius.circular(15),
            child: BackdropFilter(
              filter: ImageFilter.blur(sigmaX: 22, sigmaY: 22),
              child: AnimatedContainer(
                duration: const Duration(milliseconds: 200),
                width: 46,
                height: 46,
                decoration: BoxDecoration(
                  borderRadius: BorderRadius.circular(15),

                  // Glass button background
                  gradient: LinearGradient(
                    begin: Alignment.topLeft,
                    end: Alignment.bottomRight,
                    colors: isDisabled
                        ? [
                            Colors.white.withOpacity(0.42),
                            Colors.white.withOpacity(0.22),
                            Colors.white.withOpacity(0.10),
                          ]
                        : [
                            MColors.indigoShade500.withOpacity(0.52),
                            MColors.indigoShade700.withOpacity(0.34),
                            Colors.white.withOpacity(0.24),
                          ],
                  ),

                  // No border
                  border: Border.all(color: Colors.transparent, width: 0),

                  boxShadow: [
                    BoxShadow(
                      color: Colors.white.withOpacity(0.28),
                      blurRadius: 14,
                      spreadRadius: -6,
                      offset: const Offset(-4, -4),
                    ),
                    BoxShadow(
                      color: isDisabled
                          ? Colors.black.withOpacity(0.04)
                          : MColors.indigoShade500.withOpacity(0.20),
                      blurRadius: 18,
                      offset: const Offset(0, 8),
                    ),
                  ],
                ),
                child: Material(
                  color: Colors.transparent,
                  child: InkWell(
                    borderRadius: BorderRadius.circular(15),
                    onTap: isDisabled ? null : onSend,
                    splashColor: Colors.white.withOpacity(0.18),
                    hoverColor: Colors.white.withOpacity(0.08),
                    child: Center(
                      child: isLoading
                          ? SizedBox(
                              width: 18,
                              height: 18,
                              child: CircularProgressIndicator(
                                strokeWidth: 2,
                                color: Colors.white.withOpacity(0.95),
                              ),
                            )
                          : Icon(
                              Icons.send_rounded,
                              color: isDisabled
                                  ? MColors.textDark.withOpacity(0.35)
                                  : Colors.white.withOpacity(0.95),
                              size: 20,
                            ),
                    ),
                  ),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
