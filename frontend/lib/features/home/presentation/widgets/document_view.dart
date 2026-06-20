import 'dart:ui';
import 'package:business_automation_app/core/constants/colors.dart';
import 'package:flutter/material.dart';

class DocumentView extends StatelessWidget {
  const DocumentView({Key? key}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    return SingleChildScrollView(
      key: const ValueKey('document_view'),
      padding: const EdgeInsets.symmetric(horizontal: 32.0, vertical: 24.0),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            'Document Intelligence',
            style: TextStyle(
              fontSize: 20,
              color: MColors.textDark,
              fontWeight: FontWeight.bold,
            ),
          ),
          const Text(
            'Upload a document to summarize it and ask questions.',
            style: TextStyle(fontSize: 12, color: MColors.textDark),
          ),
          const SizedBox(height: 32),
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Expanded(flex: 1, child: _buildUploadSection()),
              const SizedBox(width: 32),
              Expanded(flex: 2, child: _buildInteractionSection()),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildUploadSection() {
    return _buildGlassContainer(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            'Upload Document',
            style: TextStyle(
              fontSize: 15,
              fontWeight: FontWeight.bold,
              color: MColors.textDark,
            ),
          ),
          const SizedBox(height: 16),
          Container(
            height: 200,
            width: double.infinity,
            decoration: BoxDecoration(
              color: Colors.white.withOpacity(0.6),
              borderRadius: BorderRadius.circular(20),
              border: Border.all(
                color: const Color(0xFF4F46E5).withOpacity(0.3),
                width: 1,
                style: BorderStyle.none,
              ),
            ),
            child: const Column(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                Icon(
                  Icons.upload_file_rounded,
                  size: 40,
                  color: Color(0xFF4F46E5),
                ),
                SizedBox(height: 12),
                Text(
                  'Drag & drop your PDF or Docx here',
                  style: TextStyle(color: Colors.black, fontSize: 12),
                ),
                Text(
                  'or click to browse',
                  style: TextStyle(
                    color: Color(0xFF4F46E5),
                    fontWeight: FontWeight.w500,
                    fontSize: 12,
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),
          const Text(
            'Recent Documents',
            style: TextStyle(
              fontWeight: FontWeight.bold,
              color: MColors.textDark,
              fontSize: 12,
            ),
          ),
          const SizedBox(height: 8),
          ListTile(
            leading: const Icon(Icons.picture_as_pdf, color: Colors.red),
            title: const Text(
              'Q3_Financial_Report.pdf',
              style: TextStyle(fontSize: 11, color: Colors.black),
            ),
            trailing: const Icon(Icons.more_vert, color: MColors.textDark),
            contentPadding: EdgeInsets.zero,
            dense: true,
          ),
          ListTile(
            leading: const Icon(Icons.description, color: Colors.blue),
            title: const Text(
              'Marketing_Strategy_2026.docx',
              style: TextStyle(fontSize: 11, color: Colors.black),
            ),
            trailing: const Icon(Icons.more_vert, color: MColors.textDark),
            contentPadding: EdgeInsets.zero,
            dense: true,
          ),
        ],
      ),
    );
  }

  Widget _buildInteractionSection() {
    return _buildGlassContainer(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            'Summary & Q&A',
            style: TextStyle(
              fontSize: 15,
              fontWeight: FontWeight.bold,
              color: MColors.textDark,
            ),
          ),
          const SizedBox(height: 16),
          Container(
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: const Color(0xFF4F46E5).withOpacity(0.05),
              borderRadius: BorderRadius.circular(16),
            ),
            child: const Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'AI Summary',
                  style: TextStyle(
                    fontWeight: FontWeight.bold,
                    color: Color(0xFF4F46E5),
                    fontSize: 14,
                  ),
                ),
                SizedBox(height: 4),
                Text(
                  'This document outlines the Q3 financial results. Revenue increased by 15% compared to Q2, driven mainly by the new product launch in the European market. Operating expenses grew by 5% due to increased marketing spend.',
                  style: TextStyle(
                    height: 1.5,
                    fontSize: 12,
                    color: Colors.black,
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 24),
          const Text(
            'Ask a Question',
            style: TextStyle(
              fontWeight: FontWeight.bold,
              color: MColors.textDark,
              fontSize: 14,
            ),
          ),
          const SizedBox(height: 12),
          Container(
            height: 170,
            width: double.infinity,
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: Colors.white.withOpacity(0.6),
              borderRadius: BorderRadius.circular(16),
            ),
            child: ListView(
              children: [
                _buildChatBubble(
                  text: 'What drove the revenue increase?',
                  isUser: true,
                ),
                _buildChatBubble(
                  text:
                      'The revenue increase was primarily driven by the new product launch in the European market, which contributed to a 15% overall growth.',
                  isUser: false,
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),
          Row(
            children: [
              Expanded(
                child: TextField(
                  style: TextStyle(color: Colors.black, fontSize: 12),
                  decoration: InputDecoration(
                    hintText: 'Ask anything about the document...',
                    filled: true,
                    fillColor: Colors.white,
                    hintStyle: TextStyle(color: MColors.textDark, fontSize: 12),
                    border: OutlineInputBorder(
                      borderRadius: BorderRadius.circular(16),
                      borderSide: BorderSide.none,
                    ),
                    enabledBorder: OutlineInputBorder(
                      borderRadius: BorderRadius.circular(16),
                      borderSide: BorderSide.none,
                    ),
                    focusedBorder: OutlineInputBorder(
                      borderRadius: BorderRadius.circular(16),
                      borderSide: BorderSide.none,
                    ),
                    contentPadding: const EdgeInsets.symmetric(
                      horizontal: 20,
                      vertical: 14,
                    ),
                  ),
                ),
              ),
              const SizedBox(width: 12),
              CircleAvatar(
                radius: 24,
                backgroundColor: MColors.textDark,
                child: IconButton(
                  icon: const Icon(
                    Icons.send_rounded,
                    color: Colors.white,
                    size: 15,
                  ),
                  onPressed: () {},
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildChatBubble({required String text, required bool isUser}) {
    return Align(
      alignment: isUser ? Alignment.centerRight : Alignment.centerLeft,
      child: Container(
        margin: const EdgeInsets.only(bottom: 12),
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
        constraints: const BoxConstraints(maxWidth: 400),
        decoration: BoxDecoration(
          color: isUser ? const Color(0xFF4F46E5) : Colors.white,
          borderRadius: BorderRadius.circular(16),
          boxShadow: [
            if (!isUser)
              BoxShadow(
                color: Colors.black.withOpacity(0.05),
                blurRadius: 10,
                offset: const Offset(0, 4),
              ),
          ],
        ),
        child: Text(
          text,
          style: TextStyle(
            color: isUser ? Colors.white : MColors.textDark,
            fontSize: 12,
            height: 1.4,
          ),
        ),
      ),
    );
  }

  Widget _buildGlassContainer({required Widget child}) {
    return Container(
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
          child: Padding(padding: const EdgeInsets.all(24.0), child: child),
        ),
      ),
    );
  }
}
