import 'dart:async';
import 'dart:io';
import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import 'package:supabase_flutter/supabase_flutter.dart';
import '../core/constants/app_config.dart';

/// Wraps Supabase authentication with production-grade reliability,
/// precise error diagnostics, social logins (Google, Facebook, Apple),
/// password recovery, session persistence, and profile synchronization.
class AuthService {
  static final AuthService _instance = AuthService._internal();
  factory AuthService() => _instance;
  AuthService._internal();

  SupabaseClient? get _client {
    try {
      return Supabase.instance.client;
    } catch (_) {
      return null;
    }
  }

  User? get currentUser => _client?.auth.currentUser;
  bool get isLoggedIn => currentUser != null;

  String get currentUserName {
    final meta = currentUser?.userMetadata;
    if (meta != null &&
        meta['full_name'] != null &&
        meta['full_name'].toString().trim().isNotEmpty) {
      return meta['full_name'].toString().trim();
    }
    final email = currentUser?.email ?? '';
    if (email.contains('@')) {
      return email.split('@').first;
    }
    return 'Farmer';
  }

  String get currentUserEmail => currentUser?.email ?? '';

  Session? get currentSession => _client?.auth.currentSession;

  Stream<AuthState> get authStateStream {
    try {
      return Supabase.instance.client.auth.onAuthStateChange;
    } catch (_) {
      return const Stream.empty();
    }
  }

  // ── Diagnostic: Check if Supabase endpoint is reachable ───────────────────
  Future<bool> checkSupabaseConnectivity() async {
    final client = _client;
    if (client == null) return false;
    try {
      final url = Uri.parse(AppConfig.supabaseUrl);
      final socket = await Socket.connect(url.host, url.port == 0 ? 443 : url.port,
          timeout: const Duration(seconds: 4));
      socket.destroy();
      return true;
    } catch (e) {
      debugPrint('[AuthService] Supabase connectivity probe failed: $e');
      return false;
    }
  }

  // ── Sign Up ────────────────────────────────────────────────────────────────
  Future<AuthResult> signUp({
    required String email,
    required String password,
    required String fullName,
  }) async {
    final cleanEmail = email.trim();
    final cleanPass = password.trim();
    final cleanName = fullName.trim();

    // 1. Client-side input validation first
    if (cleanName.isEmpty) {
      return AuthResult.failure('Please enter your full name.');
    }
    if (cleanEmail.isEmpty || !cleanEmail.contains('@') || !cleanEmail.contains('.')) {
      return AuthResult.failure('Please enter a valid email address.');
    }
    if (cleanPass.length < 6) {
      return AuthResult.failure('Password must be at least 6 characters.');
    }

    final client = _client;
    if (client == null) {
      return AuthResult.failure(
        'Authentication service not initialized. Supabase configuration is missing or invalid.',
      );
    }

    try {
      final response = await client.auth.signUp(
        email: cleanEmail,
        password: cleanPass,
        data: {'full_name': cleanName},
      ).timeout(const Duration(seconds: 25));

      final user = response.user;
      if (user != null) {
        // Try creating/updating public profile record
        try {
          await client.from('profiles').upsert({
            'id': user.id,
            'full_name': cleanName,
            'email': cleanEmail,
            'updated_at': DateTime.now().toIso8601String(),
          }).timeout(const Duration(seconds: 5));
        } catch (dbErr) {
          debugPrint('[AuthService] Profile table upsert warning (non-fatal): $dbErr');
        }

        // If email confirmation is enabled in Supabase, session is null until verified
        if (response.session == null) {
          return AuthResult.requiresVerification(
            user,
            'Account created successfully! We have sent a verification link to $cleanEmail. Please verify your email before signing in.',
          );
        }

        return AuthResult.success(user);
      }

      return AuthResult.failure('Unable to complete registration. Please try again.');
    } on AuthException catch (e) {
      debugPrint('[AuthService] SignUp AuthException: ${e.message} (code: ${e.statusCode})');
      return AuthResult.failure(_translateAuthException(e));
    } on SocketException catch (e) {
      debugPrint('[AuthService] SignUp SocketException: $e');
      return AuthResult.failure(
        'Unable to connect to authentication server. Please check your internet connection or verify your Supabase project status in the Supabase Dashboard.',
      );
    } on http.ClientException catch (e) {
      debugPrint('[AuthService] SignUp ClientException: $e');
      return AuthResult.failure(_sanitizeErrorMessage(e.toString()));
    } on TimeoutException {
      return AuthResult.failure('Request timed out. The server took too long to respond. Please try again.');
    } catch (e) {
      debugPrint('[AuthService] SignUp unexpected error: $e');
      return AuthResult.failure(_sanitizeErrorMessage(e.toString()));
    }
  }

  // ── Sign In ────────────────────────────────────────────────────────────────
  Future<AuthResult> signIn({
    required String email,
    required String password,
  }) async {
    final cleanEmail = email.trim();
    final cleanPass = password.trim();

    // 1. Client-side input validation first
    if (cleanEmail.isEmpty || !cleanEmail.contains('@')) {
      return AuthResult.failure('Please enter a valid email address.');
    }
    if (cleanPass.isEmpty) {
      return AuthResult.failure('Please enter your password.');
    }

    final client = _client;
    if (client == null) {
      return AuthResult.failure(
        'Authentication service not initialized. Supabase configuration is missing or invalid.',
      );
    }

    try {
      final response = await client.auth.signInWithPassword(
        email: cleanEmail,
        password: cleanPass,
      ).timeout(const Duration(seconds: 25));

      final user = response.user;
      if (user != null) {
        return AuthResult.success(user);
      }
      return AuthResult.failure('Sign in failed. Please check your credentials.');
    } on AuthException catch (e) {
      debugPrint('[AuthService] SignIn AuthException: ${e.message} (code: ${e.statusCode})');
      return AuthResult.failure(_translateAuthException(e));
    } on SocketException catch (e) {
      debugPrint('[AuthService] SignIn SocketException: $e');
      return AuthResult.failure(
        'Unable to connect to authentication server. Please check your internet connection or verify your Supabase project status in the Supabase Dashboard.',
      );
    } on http.ClientException catch (e) {
      debugPrint('[AuthService] SignIn ClientException: $e');
      return AuthResult.failure(_sanitizeErrorMessage(e.toString()));
    } on TimeoutException {
      return AuthResult.failure('Sign in timed out. Please check your internet connection and try again.');
    } catch (e) {
      debugPrint('[AuthService] SignIn unexpected error: $e');
      return AuthResult.failure(_sanitizeErrorMessage(e.toString()));
    }
  }

  // ── Social Logins ──────────────────────────────────────────────────────────

  /// Google OAuth Sign In
  Future<AuthResult> signInWithGoogle() async {
    return _signInWithSocialProvider(
      provider: OAuthProvider.google,
      providerName: 'Google',
    );
  }

  /// Facebook OAuth Sign In
  Future<AuthResult> signInWithFacebook() async {
    return _signInWithSocialProvider(
      provider: OAuthProvider.facebook,
      providerName: 'Facebook',
    );
  }

  /// Apple OAuth Sign In
  Future<AuthResult> signInWithApple() async {
    return _signInWithSocialProvider(
      provider: OAuthProvider.apple,
      providerName: 'Apple',
    );
  }

  Future<AuthResult> _signInWithSocialProvider({
    required OAuthProvider provider,
    required String providerName,
  }) async {
    final client = _client;
    if (client == null) {
      return AuthResult.failure('Authentication service is not available.');
    }

    try {
      final success = await client.auth.signInWithOAuth(
        provider,
        redirectTo: kIsWeb ? null : 'agrovision://auth-callback',
        authScreenLaunchMode: LaunchMode.externalApplication,
      );

      if (!success) {
        return AuthResult.failure('$providerName sign-in could not be initiated.');
      }

      return AuthResult.successMessage('Redirecting to $providerName...');
    } on AuthException catch (e) {
      debugPrint('[AuthService] $providerName AuthException: ${e.message}');
      return AuthResult.failure(_translateAuthException(e, providerName: providerName));
    } on SocketException catch (e) {
      debugPrint('[AuthService] $providerName SocketException: $e');
      return AuthResult.failure(
        'Unable to connect to authentication server. Please check your internet connection or verify your Supabase project status.',
      );
    } on http.ClientException catch (e) {
      debugPrint('[AuthService] $providerName ClientException: $e');
      return AuthResult.failure(
        'Network connection error: Failed to reach the server. Please check your internet connection.',
      );
    } catch (e) {
      debugPrint('[AuthService] $providerName unexpected error: $e');
      final errLower = e.toString().toLowerCase();
      if (errLower.contains('cancel') ||
          errLower.contains('aborted') ||
          errLower.contains('user_cancelled')) {
        return AuthResult.cancelled();
      }
      return AuthResult.failure(_sanitizeErrorMessage(e.toString()));
    }
  }

  // ── Sign Out ───────────────────────────────────────────────────────────────
  Future<void> signOut() async {
    try {
      await _client?.auth.signOut();
    } catch (e) {
      debugPrint('[AuthService] SignOut error: $e');
    }
  }

  // ── Reset Password Request ─────────────────────────────────────────────────
  Future<AuthResult> resetPassword(String email) async {
    final cleanEmail = email.trim();
    if (cleanEmail.isEmpty || !cleanEmail.contains('@')) {
      return AuthResult.failure('Please enter a valid email address to reset password.');
    }

    final client = _client;
    if (client == null) {
      return AuthResult.failure('Authentication service not available.');
    }

    try {
      await client.auth.resetPasswordForEmail(
        cleanEmail,
        redirectTo: kIsWeb ? null : 'agrovision://auth-callback',
      ).timeout(const Duration(seconds: 20));
      return AuthResult.successMessage('Password reset email sent! Please check your inbox.');
    } on AuthException catch (e) {
      return AuthResult.failure(_translateAuthException(e));
    } on SocketException {
      return AuthResult.failure(
        'Unable to connect to authentication server. Please check your internet connection.',
      );
    } catch (e) {
      return AuthResult.failure(_sanitizeErrorMessage(e.toString()));
    }
  }

  // ── Update Password (After reset link clicked) ─────────────────────────────
  Future<AuthResult> updatePassword({required String newPassword}) async {
    final cleanPass = newPassword.trim();
    if (cleanPass.length < 6) {
      return AuthResult.failure('Password must be at least 6 characters.');
    }

    final client = _client;
    if (client == null) {
      return AuthResult.failure('Authentication service not available.');
    }

    try {
      final response = await client.auth.updateUser(
        UserAttributes(password: cleanPass),
      ).timeout(const Duration(seconds: 20));

      if (response.user != null) {
        return AuthResult.success(response.user!);
      }
      return AuthResult.failure('Unable to update password. Please try again.');
    } on AuthException catch (e) {
      return AuthResult.failure(_translateAuthException(e));
    } on SocketException {
      return AuthResult.failure(
        'Unable to connect to authentication server. Please check your internet connection.',
      );
    } catch (e) {
      return AuthResult.failure(_sanitizeErrorMessage(e.toString()));
    }
  }

  // ── Resend Verification Email ──────────────────────────────────────────────
  Future<AuthResult> resendVerificationEmail(String email) async {
    final cleanEmail = email.trim();
    if (cleanEmail.isEmpty || !cleanEmail.contains('@')) {
      return AuthResult.failure('Please enter a valid email address.');
    }

    final client = _client;
    if (client == null) return AuthResult.failure('Authentication service not available.');

    try {
      await client.auth.resend(
        type: OtpType.signup,
        email: cleanEmail,
      ).timeout(const Duration(seconds: 20));
      return AuthResult.successMessage(
        'Verification link resent to $cleanEmail. Please check your inbox.',
      );
    } on AuthException catch (e) {
      return AuthResult.failure(_translateAuthException(e));
    } catch (e) {
      return AuthResult.failure(_sanitizeErrorMessage(e.toString()));
    }
  }

  // ── Refresh Session ────────────────────────────────────────────────────────
  Future<AuthResult> refreshSession() async {
    final client = _client;
    if (client == null) return AuthResult.failure('Authentication service not available.');
    try {
      final response = await client.auth.refreshSession();
      if (response.session != null && response.user != null) {
        return AuthResult.success(response.user!);
      }
      return AuthResult.failure('Session could not be refreshed.');
    } on AuthException catch (e) {
      return AuthResult.failure(_translateAuthException(e));
    } catch (e) {
      return AuthResult.failure(_sanitizeErrorMessage(e.toString()));
    }
  }

  // ── Translate Supabase AuthException into human-friendly messages ───────────
  String _translateAuthException(AuthException e, {String? providerName}) {
    final msg = e.message.toLowerCase();

    // Provider disabled or not configured
    if (msg.contains('unsupported provider') ||
        msg.contains('not enabled') ||
        msg.contains('provider_disabled')) {
      final name = providerName ?? 'This';
      return '$name sign-in is not enabled yet in the Supabase Dashboard. Please enable the $name provider under Authentication → Providers.';
    }

    if (msg.contains('user already registered') ||
        msg.contains('already exists') ||
        msg.contains('duplicate') ||
        msg.contains('email already in use')) {
      return 'An account with this email already exists. Please sign in instead.';
    }
    if (msg.contains('email not confirmed') ||
        msg.contains('not confirmed') ||
        msg.contains('unconfirmed')) {
      return 'Please verify your email before signing in. Check your inbox for the verification link.';
    }
    if (msg.contains('invalid login credentials') ||
        msg.contains('invalid credentials') ||
        msg.contains('wrong password')) {
      return 'Incorrect email or password. Please try again.';
    }
    if (msg.contains('weak password') || msg.contains('password should be at least')) {
      return 'Password is too weak. Please use at least 6 characters.';
    }
    if (msg.contains('invalid email') || msg.contains('valid email')) {
      return 'Please enter a valid email address.';
    }
    if (msg.contains('rate limit') || msg.contains('too many requests') || e.statusCode == '429') {
      return 'Too many attempts. Please wait a few minutes and try again.';
    }
    if (msg.contains('network') || msg.contains('connection')) {
      return 'Network connection unavailable. Please check your internet connection.';
    }
    if (msg.contains('host lookup') || msg.contains('getaddrinfo') || msg.contains('dns')) {
      return 'Unable to reach authentication server. Please check your internet connection or verify your Supabase project status in the Supabase Dashboard.';
    }

    // Return the clean Supabase error message if readable and safe, otherwise fallback
    if (e.message.isNotEmpty && !e.message.startsWith('{') && !e.message.contains('http')) {
      return e.message;
    }
    return 'Authentication error (${e.statusCode ?? "400"}). Please check your details and try again.';
  }

  // ── Sanitize unexpected error strings ─────────────────────────────────────
  String _sanitizeErrorMessage(String raw) {
    final lower = raw.toLowerCase();
    if (lower.contains('host lookup') ||
        lower.contains('socketexception') ||
        lower.contains('no such host') ||
        lower.contains('errno = 11001') ||
        lower.contains('getaddrinfo') ||
        lower.contains('dns')) {
      return 'Unable to connect to the authentication server. Please check your internet connection or verify the Supabase project status in the Supabase Dashboard.';
    }
    if (lower.contains('timeout')) {
      return 'The connection timed out. Please check your internet connection and try again.';
    }
    if (lower.contains('connection refused')) {
      return 'Connection refused by server. Please check your network connection.';
    }

    // Strip internal Dart Exception prefix
    return raw
        .replaceAll('Exception:', '')
        .replaceAll('ClientException:', '')
        .replaceAll('AuthException:', '')
        .replaceAll(RegExp(r'https?://[^\s]+'), '[server]')
        .trim();
  }
}

// ── Result type ───────────────────────────────────────────────────────────────
class AuthResult {
  final bool isSuccess;
  final bool requiresEmailVerification;
  final bool isCancelled;
  final User? user;
  final String? message;
  final String? error;

  const AuthResult._({
    required this.isSuccess,
    this.requiresEmailVerification = false,
    this.isCancelled = false,
    this.user,
    this.message,
    this.error,
  });

  factory AuthResult.success(User user) => AuthResult._(isSuccess: true, user: user);
  factory AuthResult.requiresVerification(User? user, String msg) => AuthResult._(
        isSuccess: true,
        requiresEmailVerification: true,
        user: user,
        message: msg,
      );
  factory AuthResult.successMessage(String msg) => AuthResult._(isSuccess: true, message: msg);
  factory AuthResult.failure(String error) => AuthResult._(isSuccess: false, error: error);
  factory AuthResult.cancelled() => const AuthResult._(isSuccess: false, isCancelled: true, error: 'Sign-in was cancelled.');
}
