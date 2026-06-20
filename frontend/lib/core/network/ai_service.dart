import 'dart:convert';
import 'package:http/http.dart' as http;

/// Represents a single message in the AI chat conversation.
class ChatMessage {
  final String content;
  final bool isUser;
  final DateTime timestamp;
  final String? intent;
  final bool isError;
  final bool isLoading;

  const ChatMessage({
    required this.content,
    required this.isUser,
    required this.timestamp,
    this.intent,
    this.isError = false,
    this.isLoading = false,
  });

  ChatMessage copyWith({
    String? content,
    bool? isUser,
    DateTime? timestamp,
    String? intent,
    bool? isError,
    bool? isLoading,
  }) {
    return ChatMessage(
      content: content ?? this.content,
      isUser: isUser ?? this.isUser,
      timestamp: timestamp ?? this.timestamp,
      intent: intent ?? this.intent,
      isError: isError ?? this.isError,
      isLoading: isLoading ?? this.isLoading,
    );
  }
}

/// Response model for the POST /chat/sync endpoint.
class AiChatResponse {
  final String sessionId;
  final String intent;
  final double confidence;
  final String finalResponse;

  const AiChatResponse({
    required this.sessionId,
    required this.intent,
    required this.confidence,
    required this.finalResponse,
  });

  factory AiChatResponse.fromJson(Map<String, dynamic> json) {
    return AiChatResponse(
      sessionId: json['session_id'] as String? ?? '',
      intent: json['intent'] as String? ?? 'chat',
      confidence: (json['confidence'] as num?)?.toDouble() ?? 0.0,
      finalResponse: json['final_response'] as String? ?? '',
    );
  }
}

/// Service that communicates with the FastAPI AI assistant backend.
class AiService {
  // Android emulator must use 10.0.2.2 to reach the host machine's localhost.
  // Update to your server's IP if running on a real device.
  static const String _baseUrl = 'http://localhost:8000';

  static const Duration _timeout = Duration(seconds: 120);

  /// Creates a new session on the backend and returns its ID.
  static Future<String> newSession() async {
    try {
      final response = await http
          .post(
            Uri.parse('$_baseUrl/session/new'),
            headers: {'Content-Type': 'application/json'},
          )
          .timeout(_timeout);

      if (response.statusCode >= 200 && response.statusCode < 300) {
        final data = jsonDecode(response.body) as Map<String, dynamic>;
        return data['session_id'] as String? ?? _generateLocalId();
      }

      return _generateLocalId();
    } catch (_) {
      return _generateLocalId();
    }
  }

  /// Sends [message] to the AI backend and returns the assistant's reply.
  ///
  /// Throws an [AiServiceException] with a human-readable message on failure.
  static Future<AiChatResponse> sendMessage({
    required String userId,
    required String sessionId,
    required String message,
  }) async {
    final uri = Uri.parse('$_baseUrl/chat/sync');

    final body = jsonEncode({
      'user_id': userId,
      'session_id': sessionId,
      'message': message,
      'stream': false,
    });

    try {
      final response = await http
          .post(uri, headers: {'Content-Type': 'application/json'}, body: body)
          .timeout(_timeout);

      if (response.statusCode >= 200 && response.statusCode < 300) {
        final data = jsonDecode(response.body) as Map<String, dynamic>;
        return AiChatResponse.fromJson(data);
      }

      // Parse backend error detail
      String detail = 'An unknown error occurred';
      try {
        final err = jsonDecode(response.body) as Map<String, dynamic>;
        detail = err['detail'] as String? ?? detail;
      } catch (_) {}

      throw AiServiceException(
        'Server error (${response.statusCode}): $detail',
      );
    } on AiServiceException {
      rethrow;
    } catch (e) {
      throw AiServiceException(
        'Could not reach the AI assistant. '
        'Make sure the backend server is running.\n($e)',
      );
    }
  }

  static String _generateLocalId() {
    return DateTime.now().millisecondsSinceEpoch.toString();
  }
}

/// Thrown when the AI service encounters a recoverable error.
class AiServiceException implements Exception {
  final String message;
  const AiServiceException(this.message);

  @override
  String toString() => message;
}
