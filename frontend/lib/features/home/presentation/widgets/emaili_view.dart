import 'dart:ui';
import 'package:business_automation_app/core/constants/colors.dart';
import 'package:flutter/material.dart';

class EmailiView extends StatelessWidget {
  const EmailiView({Key? key}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    return SingleChildScrollView(
      key: const ValueKey('emaili_view'),
      padding: const EdgeInsets.symmetric(horizontal: 32.0, vertical: 24.0),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            'Emaili',
            style: TextStyle(
              fontSize: 20,
              color: MColors.textDark,
              fontWeight: FontWeight.bold,
            ),
          ),
          const Text(
            'Summarized emails from Gmail with AI-drafted replies.',
            style: TextStyle(fontSize: 12, color: MColors.textDark),
          ),
          const SizedBox(height: 32),
          _buildEmailCard(
            sender: 'john.doe@example.com',
            subject: 'Project Update: Q3 Goals',
            summary:
                'John provided an update on the Q3 goals. They are on track but need a review of the marketing budget.',
            draftReply:
                'Hi John, thanks for the update. I will review the marketing budget tomorrow and get back to you. Best.',
          ),
          const SizedBox(height: 16),
          _buildEmailCard(
            sender: 'jane.smith@partner.com',
            subject: 'Partnership Agreement Revision',
            summary:
                'Jane sent the revised partnership agreement. She highlighted section 4 regarding liability.',
            draftReply:
                'Hi Jane, received. I will have our legal team review section 4 and get back to you by EOD Friday.',
          ),
        ],
      ),
    );
  }

  Widget _buildEmailCard({
    required String sender,
    required String subject,
    required String summary,
    required String draftReply,
  }) {
    return Container(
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
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    const Icon(
                      Icons.mail_outline_rounded,
                      color: Color(0xFF4F46E5),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            subject,
                            style: const TextStyle(
                              fontWeight: FontWeight.bold,
                              fontSize: 15,
                              color: MColors.textDark,
                            ),
                          ),
                          Text(
                            sender,
                            style: TextStyle(
                              color: MColors.textDark,
                              fontSize: 11,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 16),
                const Text(
                  'AI Summary',
                  style: TextStyle(
                    fontWeight: FontWeight.bold,
                    fontSize: 12,
                    color: MColors.textDark,
                  ),
                ),
                Text(
                  summary,
                  style: const TextStyle(fontSize: 10, color: MColors.textDark),
                ),
                const SizedBox(height: 16),
                const Text(
                  'Draft Reply',
                  style: TextStyle(
                    fontWeight: FontWeight.w600,
                    fontSize: 11,
                    color: MColors.textDark,
                  ),
                ),
                const SizedBox(height: 8),
                Container(
                  decoration: BoxDecoration(
                    color: Colors.white.withOpacity(0.6),
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: TextField(
                    controller: TextEditingController(text: draftReply),
                    maxLines: 3,
                    decoration: const InputDecoration(
                      fillColor: Colors.transparent,
                      focusedBorder: OutlineInputBorder(
                        borderSide: BorderSide(color: Colors.transparent),
                      ),
                      enabledBorder: OutlineInputBorder(
                        borderSide: BorderSide(color: Colors.transparent),
                      ),
                      border: OutlineInputBorder(borderSide: BorderSide.none),
                      hintText: 'Edit reply...',
                    ),
                    style: const TextStyle(
                      fontSize: 12,
                      color: MColors.textDark,
                    ),
                  ),
                ),
                const SizedBox(height: 16),
                Align(
                  alignment: Alignment.centerRight,
                  child: Container(
                    width: 200,
                    child: ElevatedButton.icon(
                      onPressed: () {},
                      icon: const Icon(Icons.send_rounded, size: 15),
                      label: const Text(
                        'Send Reply',
                        style: TextStyle(fontSize: 12, color: Colors.white),
                      ),
                      style: ElevatedButton.styleFrom(
                        backgroundColor: const Color(0xFF4F46E5),
                        foregroundColor: Colors.white,
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(12),
                        ),
                        padding: const EdgeInsets.symmetric(
                          horizontal: 24,
                          vertical: 16,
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
    );
  }
}
