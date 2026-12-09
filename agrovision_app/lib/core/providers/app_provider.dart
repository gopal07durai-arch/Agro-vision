import 'package:flutter/foundation.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:supabase_flutter/supabase_flutter.dart';
import '../constants/api_config.dart';
import '../constants/app_config.dart';
import '../../services/auth_service.dart';

/// Central state management via ChangeNotifier / Provider
class AppProvider extends ChangeNotifier {
  bool _darkMode = false;
  String _languageCode = 'en';
  String _sessionId = '';
  String _apiBaseUrl = '';

  AppProvider() {
    _loadPreferences();
    _listenToAuthChanges();
  }

  bool get darkMode => _darkMode;
  String get languageCode => _languageCode;
  String get sessionId => _sessionId;
  String get apiBaseUrl =>
      _apiBaseUrl.isNotEmpty ? _apiBaseUrl : ApiConfig.baseUrl;

  bool get isLoggedIn => AuthService().isLoggedIn;
  String get currentUserName => AuthService().currentUserName;

  void _listenToAuthChanges() {
    try {
      Supabase.instance.client.auth.onAuthStateChange.listen((_) {
        notifyListeners();
      });
    } catch (_) {}
  }

  Future<void> _loadPreferences() async {
    final prefs = await SharedPreferences.getInstance();
    _darkMode = prefs.getBool('dark_mode') ?? false;
    _languageCode = prefs.getString('language_code') ?? 'en';
    _sessionId = prefs.getString('session_id') ?? _generateSessionId();
    await prefs.setString('session_id', _sessionId);

    final storedUrl = prefs.getString('api_base_url') ?? '';
    if (storedUrl.isNotEmpty) {
      _apiBaseUrl = storedUrl;
    } else {
      _apiBaseUrl = ApiConfig.baseUrl;
    }

    AppConfig.setCustomApiBaseUrl(_apiBaseUrl);
    notifyListeners();
  }

  Future<void> setDarkMode(bool value) async {
    _darkMode = value;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setBool('dark_mode', value);
    notifyListeners();
  }

  Future<void> setLanguage(String code) async {
    _languageCode = code;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString('language_code', code);
    notifyListeners();
  }

  Future<void> setApiBaseUrl(String url) async {
    _apiBaseUrl = url.trim().replaceAll(RegExp(r'/+$'), '');
    AppConfig.setCustomApiBaseUrl(_apiBaseUrl);
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString('api_base_url', _apiBaseUrl);
    notifyListeners();
  }

  String _generateSessionId() {
    final ts = DateTime.now().millisecondsSinceEpoch;
    final rand = (ts * 1234567 % 999999).toString();
    return 'session-$ts-$rand';
  }

  int _historyVersion = 0;
  int get historyVersion => _historyVersion;

  void notifyHistoryChanged() {
    _historyVersion++;
    notifyListeners();
  }

  static const List<Map<String, String>> supportedLanguages = [
    {'code': 'en', 'name': 'English', 'native': 'English'},
    {'code': 'ta', 'name': 'Tamil', 'native': 'தமிழ்'},
    {'code': 'hi', 'name': 'Hindi', 'native': 'हिन्दी'},
    {'code': 'ml', 'name': 'Malayalam', 'native': 'മലയാളം'},
  ];
}

