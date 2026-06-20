import 'package:flutter/material.dart';

class ToolModel {
  final String id;
  final String name;
  final String slug;
  final String description;
  final String baseColor;
  final String provider;
  final String authType;
  final bool isActive;
  final String? connectionStatus;
  final String? providerAccountEmail;
  final String? lastSyncedAt;

  ToolModel({
    required this.id,
    required this.name,
    required this.slug,
    required this.description,
    required this.baseColor,
    required this.provider,
    required this.authType,
    required this.isActive,
    this.connectionStatus,
    this.providerAccountEmail,
    this.lastSyncedAt,
  });

  bool get isConnected => connectionStatus == 'connected';

  Color get color {
    try {
      String hex = baseColor.trim();

      if (hex.isEmpty) {
        return const Color(0xFF4F5AF7);
      }

      hex = hex.replaceAll('#', '');

      if (hex.length == 6) {
        hex = 'FF$hex';
      }

      return Color(int.parse(hex, radix: 16));
    } catch (_) {
      return const Color(0xFF4F5AF7);
    }
  }

  IconData get icon {
    switch (slug) {
      case 'google-sheets':
      case 'google_sheets':
      case 'excel':
        return Icons.table_chart_rounded;

      case 'google-drive':
      case 'google_drive':
        return Icons.add_to_drive_rounded;

      case 'slack':
      case 'discord':
      case 'microsoft-teams':
      case 'whatsapp-business':
      case 'telegram':
        return Icons.forum_rounded;

      case 'gmail':
      case 'outlook-mail':
      case 'sendgrid':
      case 'mailchimp':
        return Icons.mail_rounded;

      case 'google-calendar':
      case 'outlook-calendar':
      case 'calendly':
        return Icons.calendar_month_rounded;

      case 'onedrive':
      case 'dropbox':
      case 'box':
        return Icons.cloud_rounded;

      case 'notion':
        return Icons.note_rounded;

      case 'airtable':
        return Icons.storage_rounded;

      case 'hubspot':
      case 'salesforce':
      case 'zoho-crm':
      case 'pipedrive':
        return Icons.groups_rounded;

      case 'trello':
      case 'asana':
      case 'monday':
      case 'clickup':
      case 'jira':
      case 'linear':
        return Icons.task_alt_rounded;

      case 'stripe':
      case 'paypal':
      case 'quickbooks':
      case 'xero':
      case 'freshbooks':
        return Icons.payments_rounded;

      case 'shopify':
      case 'woocommerce':
      case 'amazon-seller-central':
        return Icons.shopping_bag_rounded;

      case 'github':
      case 'gitlab':
      case 'rest-api':
        return Icons.code_rounded;

      case 'zapier':
      case 'make':
      case 'webhook':
        return Icons.account_tree_rounded;

      case 'openai':
      case 'claude':
      case 'gemini':
        return Icons.smart_toy_rounded;

      default:
        return Icons.extension_rounded;
    }
  }

  factory ToolModel.fromJson(Map<String, dynamic> json) {
    return ToolModel(
      id: (json['id'] ?? '').toString(),
      name: (json['name'] ?? 'Unknown Tool').toString(),
      slug: (json['slug'] ?? '').toString(),
      description: (json['description'] ?? '').toString(),
      baseColor: (json['base_color'] ?? '#4F5AF7').toString(),
      provider: (json['provider'] ?? '').toString(),
      authType: (json['auth_type'] ?? 'none').toString(),
      isActive: json['is_active'] == true,
      connectionStatus: json['connection_status']?.toString(),
      providerAccountEmail: json['provider_account_email']?.toString(),
      lastSyncedAt: json['last_synced_at']?.toString(),
    );
  }
}
