import 'package:flutter_test/flutter_test.dart';
import 'package:agrovision_app/services/auth_service.dart';

void main() {
  group('AuthService Validation & Error Handling Tests', () {
    test('signUp rejects empty full name', () async {
      final res = await AuthService().signUp(
        email: 'test@example.com',
        password: 'password123',
        fullName: '   ',
      );
      expect(res.isSuccess, isFalse);
      expect(res.error, contains('full name'));
    });

    test('signUp rejects invalid email format without @ or dot', () async {
      final res1 = await AuthService().signUp(
        email: 'invalidemail',
        password: 'password123',
        fullName: 'Farmer John',
      );
      expect(res1.isSuccess, isFalse);
      expect(res1.error, contains('valid email'));

      final res2 = await AuthService().signUp(
        email: 'test@noextension',
        password: 'password123',
        fullName: 'Farmer John',
      );
      expect(res2.isSuccess, isFalse);
      expect(res2.error, contains('valid email'));
    });

    test('signUp rejects weak password (< 6 characters)', () async {
      final res = await AuthService().signUp(
        email: 'test@example.com',
        password: '12345',
        fullName: 'Farmer John',
      );
      expect(res.isSuccess, isFalse);
      expect(res.error, contains('at least 6 characters'));
    });

    test('signIn rejects empty email', () async {
      final res = await AuthService().signIn(
        email: '  ',
        password: 'password123',
      );
      expect(res.isSuccess, isFalse);
      expect(res.error, contains('valid email'));
    });

    test('signIn rejects empty password', () async {
      final res = await AuthService().signIn(
        email: 'test@example.com',
        password: '',
      );
      expect(res.isSuccess, isFalse);
      expect(res.error, contains('password'));
    });

    test('signIn rejects invalid email format without @', () async {
      final res = await AuthService().signIn(
        email: 'notanemailaddress',
        password: 'validPassword123',
      );
      expect(res.isSuccess, isFalse);
      expect(res.error, contains('valid email'));
    });

    test('resetPassword rejects invalid email', () async {
      final res = await AuthService().resetPassword('not-an-email');
      expect(res.isSuccess, isFalse);
      expect(res.error, contains('valid email'));
    });

    test('resetPassword rejects empty email', () async {
      final res = await AuthService().resetPassword('   ');
      expect(res.isSuccess, isFalse);
      expect(res.error, contains('valid email'));
    });

    test('updatePassword rejects password less than 6 characters', () async {
      final res = await AuthService().updatePassword(newPassword: 'short');
      expect(res.isSuccess, isFalse);
      expect(res.error, contains('at least 6 characters'));
    });

    test('updatePassword rejects empty password', () async {
      final res = await AuthService().updatePassword(newPassword: '   ');
      expect(res.isSuccess, isFalse);
      expect(res.error, contains('at least 6 characters'));
    });

    test('resendVerificationEmail rejects invalid email', () async {
      final res = await AuthService().resendVerificationEmail('bad');
      expect(res.isSuccess, isFalse);
      expect(res.error, contains('valid email'));
    });

    test('resendVerificationEmail rejects empty email', () async {
      final res = await AuthService().resendVerificationEmail(' ');
      expect(res.isSuccess, isFalse);
      expect(res.error, contains('valid email'));
    });

    test('checkSupabaseConnectivity does not throw uncaught exception when uninitialized', () async {
      final reachable = await AuthService().checkSupabaseConnectivity();
      expect(reachable, isFalse);
    });

    test('OAuth signIn handles uninitialized client gracefully', () async {
      final googleRes = await AuthService().signInWithGoogle();
      expect(googleRes.isSuccess, isFalse);
      expect(googleRes.error, contains('not available'));

      final fbRes = await AuthService().signInWithFacebook();
      expect(fbRes.isSuccess, isFalse);
      expect(fbRes.error, contains('not available'));

      final appleRes = await AuthService().signInWithApple();
      expect(appleRes.isSuccess, isFalse);
      expect(appleRes.error, contains('not available'));
    });

    test('refreshSession handles uninitialized client gracefully', () async {
      final res = await AuthService().refreshSession();
      expect(res.isSuccess, isFalse);
      expect(res.error, contains('not available'));
    });
  });

  group('AuthResult Factory Tests', () {
    test('AuthResult.failure creates failed result with error string', () {
      final res = AuthResult.failure('Something went wrong');
      expect(res.isSuccess, isFalse);
      expect(res.error, 'Something went wrong');
      expect(res.isCancelled, isFalse);
      expect(res.requiresEmailVerification, isFalse);
    });

    test('AuthResult.successMessage creates message result', () {
      final res = AuthResult.successMessage('Check your email');
      expect(res.isSuccess, isTrue);
      expect(res.message, 'Check your email');
      expect(res.error, isNull);
    });

    test('AuthResult.cancelled creates cancelled result', () {
      final res = AuthResult.cancelled();
      expect(res.isSuccess, isFalse);
      expect(res.isCancelled, isTrue);
      expect(res.error, contains('cancelled'));
    });

    test('AuthResult.requiresVerification creates verification required result', () {
      final res = AuthResult.requiresVerification(
        null as dynamic,
        'Please verify your email',
      );
      expect(res.isSuccess, isTrue);
      expect(res.requiresEmailVerification, isTrue);
      expect(res.message, 'Please verify your email');
    });
  });

  group('Default User State Tests', () {
    test('currentUser is null when unauthenticated', () {
      expect(AuthService().currentUser, isNull);
    });

    test('isLoggedIn is false when unauthenticated', () {
      expect(AuthService().isLoggedIn, isFalse);
    });

    test('currentUserName defaults to Farmer when unauthenticated', () {
      expect(AuthService().currentUserName, 'Farmer');
    });

    test('currentUserEmail defaults to empty when unauthenticated', () {
      expect(AuthService().currentUserEmail, isEmpty);
    });

    test('currentSession defaults to null when unauthenticated', () {
      expect(AuthService().currentSession, isNull);
    });
  });
}
