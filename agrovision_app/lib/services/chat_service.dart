import 'dart:async';
import 'dart:convert';
import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import '../core/constants/api_config.dart';
import '../models/chat_message.dart';
import '../models/chat_conversation.dart';

class ChatError {
  final String code;
  final String message;
  const ChatError({required this.code, required this.message});

  bool get isNetworkError => code == 'NETWORK_ERROR' || code == 'TIMEOUT';
  bool get isAiError => code == 'AI_SERVICE_UNAVAILABLE' || code == 'RATE_LIMIT_EXCEEDED';

  @override
  String toString() => 'ChatError[$code]: $message';
}

class ChatService {
  static final ChatService _instance = ChatService._internal();
  factory ChatService() => _instance;
  ChatService._internal();

  static const Duration _timeout = Duration(seconds: 45);

  List<String> get _candidateUrls {
    final configured = ApiConfig.baseUrl;
    final list = <String>[];
    if (configured.isNotEmpty) {
      list.add(configured);
    }
    // Check developmentBaseUrl
    final devUrl = ApiConfig.developmentBaseUrl;
    if (devUrl.isNotEmpty && !list.contains(devUrl)) {
      list.add(devUrl);
    }
    // Current WiFi LAN IP
    if (!list.contains('http://10.190.74.46:8000')) {
      list.add('http://10.190.74.46:8000');
    }
    if (!list.contains('http://10.14.51.46:8000')) {
      list.add('http://10.14.51.46:8000');
    }
    if (!ApiConfig.isProduction) {
      if (!list.contains('http://10.0.2.2:8000')) {
        list.add('http://10.0.2.2:8000');
      }
      if (!list.contains('http://localhost:8000')) {
        list.add('http://localhost:8000');
      }
      if (!list.contains('http://127.0.0.1:8000')) {
        list.add('http://127.0.0.1:8000');
      }
    }
    // Cloud backend fallback
    if (!list.contains(ApiConfig.productionBaseUrl)) {
      list.add(ApiConfig.productionBaseUrl);
    }
    return list;
  }

  Future<Map<String, dynamic>> sendMessage({
    required String message,
    required String language,
    String? conversationId,
    List<ChatMessage> history = const [],
    ScanContext? scanContext,
  }) async {
    // Filter out errors and avoid duplicate if current message is already in history
    final historyJson = history
        .where((m) => !m.isError)
        .toList();
    if (historyJson.isNotEmpty && historyJson.last.content == message) {
      historyJson.removeLast();
    }

    final formattedHistory = historyJson
        .map((m) => {'role': m.role, 'content': m.content})
        .toList();

    final body = <String, dynamic>{
      'message': message,
      'language': language,
      if (conversationId != null) 'conversation_id': conversationId,
      if (formattedHistory.isNotEmpty) 'history': formattedHistory,
      if (scanContext != null) 'scan_context': scanContext.toJson(),
    };

    String? lastServerErrorMessage;

    // 1. Try Cloud / Local API endpoints
    for (final base in _candidateUrls) {
      for (final path in ['/api/ai/chat', '/api/chat']) {
        final uri = Uri.parse('$base$path');
        debugPrint('[ChatService] Sending message to $uri');

        try {
          final response = await http
              .post(
                uri,
                headers: {'Content-Type': 'application/json', 'Accept': 'application/json'},
                body: jsonEncode(body),
              )
              .timeout(const Duration(seconds: 15));

          debugPrint('[ChatService] Status: ${response.statusCode}');
          final data = _parseJson(response.body);

          if (response.statusCode == 200 && data['success'] == true) {
            final ans = (data['answer'] ?? data['response']) as String? ?? '';
            final rawSources = data['sources'];
            final sources = (rawSources is List)
                ? rawSources
                    .whereType<Map>()
                    .map((s) => {'title': s['title'] ?? '', 'url': s['url'] ?? ''})
                    .where((s) => (s['title'] as String).isNotEmpty || (s['url'] as String).isNotEmpty)
                    .toList()
                : <Map<String, String>>[];
            return {
              'success': true,
              'conversation_id': data['conversation_id'] as String? ?? conversationId ?? '',
              'answer': ans,
              'response': ans,
              'language': data['language'] as String? ?? language,
              'sources': sources,
            };
          }

          if (response.statusCode == 404 && path == '/api/ai/chat') {
            continue;
          }

          if (data['message'] != null && (data['message'] as String).isNotEmpty) {
            lastServerErrorMessage = data['message'] as String;
          }

          if (response.statusCode >= 500 && _candidateUrls.length > 1 && base != _candidateUrls.last) {
            debugPrint('[ChatService] Server returned ${response.statusCode}, trying next URL...');
            break;
          }

        } catch (e) {
          debugPrint('[ChatService] Error connecting to $base$path: $e');
          if (base != _candidateUrls.last) break;
        }
      }
    }

    // 2. High-availability Direct Gemini Fallback (if backend is offline or unreachable)
    debugPrint('[ChatService] Backend endpoints offline/unreachable. Attempting direct Gemini fallback...');
    final directRes = await _callGeminiDirect(
      message: message,
      language: language,
      history: formattedHistory,
      scanContext: scanContext,
    );
    if (directRes != null) {
      debugPrint('[ChatService] Direct Gemini fallback succeeded!');
      return directRes;
    }

    // 3. Return localized diagnostic error
    debugPrint('[ChatService] All AI endpoints and direct fallback failed. Returning error.');
    return {
      'success': false,
      'error_code': 'AI_SERVICE_UNAVAILABLE',
      'message': lastServerErrorMessage ?? _getLocalizedErrorMessage(language),
    };
  }

  Future<Map<String, dynamic>?> _callGeminiDirect({
    required String message,
    required String language,
    required List<Map<String, dynamic>> history,
    ScanContext? scanContext,
  }) async {
    final apiKey = ApiConfig.geminiApiKey;
    if (apiKey.isEmpty) return null;

    final modelsToTry = [
      ApiConfig.geminiModel,
      'gemini-flash-lite-latest',
      'gemini-flash-latest',
      'gemini-3.8-flash',
    ];

    final sysPrompt = _buildSystemPrompt(language, scanContext);

    // Build Gemini contents
    final contents = <Map<String, dynamic>>[];
    for (final h in history) {
      final role = (h['role'] == 'assistant' || h['role'] == 'model') ? 'model' : 'user';
      final text = (h['content'] as String?) ?? '';
      if (text.isNotEmpty) {
        contents.add({
          'role': role,
          'parts': [{'text': text}],
        });
      }
    }
    contents.add({
      'role': 'user',
      'parts': [{'text': message}],
    });

    for (final model in modelsToTry) {
      final uri = Uri.parse('https://generativelanguage.googleapis.com/v1beta/models/$model:generateContent?key=$apiKey');
      try {
        final body = {
          'system_instruction': {
            'parts': [{'text': sysPrompt}],
          },
          'contents': contents,
          'generationConfig': {
            'temperature': 0.7,
            'topP': 0.9,
            'maxOutputTokens': 1500,
          },
        };

        final resp = await http.post(
          uri,
          headers: {'Content-Type': 'application/json'},
          body: jsonEncode(body),
        ).timeout(const Duration(seconds: 25));

        if (resp.statusCode == 200) {
          final data = _parseJson(resp.body);
          final candidates = data['candidates'] as List?;
          if (candidates != null && candidates.isNotEmpty) {
            final content = candidates[0]['content'] as Map?;
            final parts = content?['parts'] as List?;
            if (parts != null && parts.isNotEmpty) {
              final text = parts[0]['text'] as String?;
              if (text != null && text.trim().isNotEmpty) {
                return {
                  'success': true,
                  'conversation_id': 'direct-${DateTime.now().millisecondsSinceEpoch}',
                  'answer': text.trim(),
                  'response': text.trim(),
                  'language': language,
                  'sources': <Map<String, String>>[],
                };
              }
            }
          }
        }
      } catch (e) {
        debugPrint('[ChatService] Direct Gemini ($model) failed: $e');
      }
    }
    return null;
  }

  String _buildSystemPrompt(String language, ScanContext? scanContext) {
    const langNames = {
      'en': 'English',
      'ta': 'Tamil (தமிழ்)',
      'hi': 'Hindi (हिन्दी)',
      'ml': 'Malayalam (മലയാളം)',
      'te': 'Telugu (తెలుగు)',
      'kn': 'Kannada (ಕನ್ನಡ)',
      'bn': 'Bengali (বাংলা)',
      'gu': 'Gujarati (ગુજરાતી)',
      'mr': 'Marathi (मराठी)',
      'pa': 'Punjabi (ਪੰਜਾਬੀ)',
      'ur': 'Urdu (اردو)',
    };
    final langName = langNames[language] ?? 'English';
    var prompt = '''
You are AgroVision AI, an intelligent, helpful agricultural AI assistant and farmer companion.
You provide expert advice on crop care, plant diseases, fertilizers, IPM, organic farming, and Indian agriculture.
You also politely and warmly answer greetings (Hi, Hello, Vanakkam, Namaste), general education, science, and coding questions.
Always respond naturally and fluently in $langName.
''';
    if (scanContext != null) {
      prompt += '''

=== VERIFIED ML SCAN RESULT ===
Crop: ${scanContext.crop}
Condition: ${scanContext.disease}
Severity: ${scanContext.severity}
Please base your agronomic advice on this confirmed diagnosis.
''';
    }
    return prompt.trim();
  }


  String _getLocalizedErrorMessage(String lang) {
    if (lang == 'ta') {
      return 'AgroVision AI சேவையைத் தொடர்புகொள்ள முடியவில்லை. உங்கள் இணைய இணைப்பைச் சரிபார்த்து மீண்டும் முயற்சிக்கவும்.';
    }
    if (lang == 'hi') {
      return 'AgroVision AI सेवा से संपर्क नहीं हो सका। कृपया अपना नेटवर्क कनेक्शन जांचें और पुनः प्रयास करें।';
    }
    if (lang == 'ml') {
      return 'AgroVision AI സേവനവുമായി ബന്ധപ്പെടാൻ കഴിഞ്ഞില്ല. ദയവായി നെറ്റ്‌വർക്ക് കണക്ഷൻ പരിശോധിച്ച് വീണ്ടും ശ്രമിക്കുക.';
    }
    if (lang == 'te') {
      return 'AgroVision AI సేవను సంప్రదించలేకపోయాము. దయచేసి మీ నెట్‌వర్క్ కనెక్షన్‌ని తనిఖీ చేసి, మళ్లీ ప్రయత్నించండి.';
    }
    return 'AgroVision AI assistant is currently unable to reach the server. Please check your network connection and tap Retry.';
  }



  Future<bool> checkChatHealth() async {
    for (final base in _candidateUrls) {
      for (final path in ['/api/ai/health', '/api/chat/health']) {
        try {
          final response = await http
              .get(Uri.parse('$base$path'))
              .timeout(const Duration(seconds: 5));
          if (response.statusCode == 200) {
            final data = _parseJson(response.body);
            return data['chat_configured'] as bool? ?? false;
          }
        } catch (_) {}
      }
    }
    return true;
  }

  Map<String, dynamic> _parseJson(String body) {
    try {
      final d = jsonDecode(body);
      if (d is Map<String, dynamic>) return d;
    } catch (_) {}
    return {};
  }
}
