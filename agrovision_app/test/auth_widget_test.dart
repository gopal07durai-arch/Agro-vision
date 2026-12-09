import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:provider/provider.dart';
import 'package:agrovision_app/core/providers/app_provider.dart';
import 'package:agrovision_app/core/l10n/app_localizations.dart';
import 'package:agrovision_app/screens/auth/sign_in_screen.dart';
import 'package:agrovision_app/screens/auth/sign_up_screen.dart';
import 'package:agrovision_app/screens/auth/reset_password_screen.dart';

Widget _createTestApp(Widget child) {
  return ChangeNotifierProvider(
    create: (_) => AppProvider(),
    child: MaterialApp(
      locale: const Locale('en'),
      supportedLocales: const [Locale('en')],
      localizationsDelegates: const [
        AppLocalizations.delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      home: child,
    ),
  );
}

void _setPhoneViewport(WidgetTester tester) {
  tester.view.physicalSize = const Size(1080, 2400);
  tester.view.devicePixelRatio = 2.0;
  addTearDown(() {
    tester.view.resetPhysicalSize();
    tester.view.resetDevicePixelRatio();
  });
}

void main() {
  group('SignInScreen Widget Tests', () {
    testWidgets('renders all sign-in fields, social login buttons, and guest option',
        (WidgetTester tester) async {
      _setPhoneViewport(tester);
      await tester.pumpWidget(_createTestApp(const SignInScreen()));
      await tester.pumpAndSettle();

      expect(find.byIcon(Icons.eco_rounded), findsOneWidget);
      expect(find.text('Smart Agriculture Platform'), findsOneWidget);
      expect(find.text('Sign In'), findsNWidgets(2)); // Header title and button
      expect(find.text('Email Address'), findsOneWidget);
      expect(find.text('Password'), findsOneWidget);
      expect(find.text('Forgot Password?'), findsOneWidget);
      expect(find.text('Continue with Google'), findsOneWidget);
      expect(find.text('Continue with Facebook'), findsOneWidget);
      expect(find.text('Continue as Guest'), findsOneWidget);
    });

    testWidgets('displays validation errors when submitting empty fields',
        (WidgetTester tester) async {
      _setPhoneViewport(tester);
      await tester.pumpWidget(_createTestApp(const SignInScreen()));
      await tester.pumpAndSettle();

      final signInButton = find.widgetWithText(ElevatedButton, 'Sign In');
      await tester.ensureVisible(signInButton);
      await tester.tap(signInButton);
      await tester.pumpAndSettle();

      expect(find.text('Please enter your email address'), findsOneWidget);
      expect(find.text('Please enter your password'), findsOneWidget);
    });

    testWidgets('validates invalid email format', (WidgetTester tester) async {
      _setPhoneViewport(tester);
      await tester.pumpWidget(_createTestApp(const SignInScreen()));
      await tester.pumpAndSettle();

      final textFields = find.byType(TextFormField);
      await tester.enterText(textFields.first, 'notanemail');
      await tester.enterText(textFields.last, 'password123');

      final signInButton = find.widgetWithText(ElevatedButton, 'Sign In');
      await tester.ensureVisible(signInButton);
      await tester.tap(signInButton);
      await tester.pumpAndSettle();

      expect(find.text('Please enter a valid email address'), findsOneWidget);
    });

    testWidgets('toggles password visibility on eye icon tap',
        (WidgetTester tester) async {
      _setPhoneViewport(tester);
      await tester.pumpWidget(_createTestApp(const SignInScreen()));
      await tester.pumpAndSettle();

      final visibilityBtn = find.byIcon(Icons.visibility_outlined);
      expect(visibilityBtn, findsOneWidget);

      await tester.tap(visibilityBtn);
      await tester.pumpAndSettle();

      expect(find.byIcon(Icons.visibility_off_outlined), findsOneWidget);
    });
  });

  group('SignUpScreen Widget Tests', () {
    testWidgets('renders all sign-up fields, social signup buttons, and headers',
        (WidgetTester tester) async {
      _setPhoneViewport(tester);
      await tester.pumpWidget(_createTestApp(const SignUpScreen()));
      await tester.pumpAndSettle();

      expect(find.text('Join AgroVision AI'), findsOneWidget);
      expect(find.text('Create Account'), findsNWidgets(2)); // Title and button
      expect(find.text('Full Name'), findsOneWidget);
      expect(find.text('Email Address'), findsOneWidget);
      expect(find.text('Password'), findsOneWidget);
      expect(find.text('Confirm Password'), findsOneWidget);
      expect(find.text('Continue with Google'), findsOneWidget);
      expect(find.text('Continue with Facebook'), findsOneWidget);
    });

    testWidgets('validates empty fields on sign up', (WidgetTester tester) async {
      _setPhoneViewport(tester);
      await tester.pumpWidget(_createTestApp(const SignUpScreen()));
      await tester.pumpAndSettle();

      final createBtn = find.widgetWithText(ElevatedButton, 'Create Account');
      await tester.ensureVisible(createBtn);
      await tester.tap(createBtn);
      await tester.pumpAndSettle();

      expect(find.text('Please enter your full name'), findsOneWidget);
      expect(find.text('Please enter your email address'), findsOneWidget);
      expect(find.text('Please enter your password'), findsOneWidget);
    });

    testWidgets('rejects password confirmation mismatch',
        (WidgetTester tester) async {
      _setPhoneViewport(tester);
      await tester.pumpWidget(_createTestApp(const SignUpScreen()));
      await tester.pumpAndSettle();

      final textFields = find.byType(TextFormField);
      await tester.enterText(textFields.at(0), 'Farmer Ramesh');
      await tester.enterText(textFields.at(1), 'ramesh@agrovision.org');
      await tester.enterText(textFields.at(2), 'secret123');
      await tester.enterText(textFields.at(3), 'secret999'); // Mismatched

      final createBtn = find.widgetWithText(ElevatedButton, 'Create Account');
      await tester.ensureVisible(createBtn);
      await tester.tap(createBtn);
      await tester.pumpAndSettle();

      expect(find.text('Passwords do not match'), findsOneWidget);
    });

    testWidgets('rejects weak password (< 6 chars)', (WidgetTester tester) async {
      _setPhoneViewport(tester);
      await tester.pumpWidget(_createTestApp(const SignUpScreen()));
      await tester.pumpAndSettle();

      final textFields = find.byType(TextFormField);
      await tester.enterText(textFields.at(0), 'Farmer Ramesh');
      await tester.enterText(textFields.at(1), 'ramesh@agrovision.org');
      await tester.enterText(textFields.at(2), '12345');
      await tester.enterText(textFields.at(3), '12345');

      final createBtn = find.widgetWithText(ElevatedButton, 'Create Account');
      await tester.ensureVisible(createBtn);
      await tester.tap(createBtn);
      await tester.pumpAndSettle();

      expect(find.text('Password must be at least 6 characters'), findsOneWidget);
    });
  });

  group('ResetPasswordScreen Widget Tests', () {
    testWidgets('renders reset password form and validates fields',
        (WidgetTester tester) async {
      _setPhoneViewport(tester);
      await tester.pumpWidget(_createTestApp(const ResetPasswordScreen()));
      await tester.pumpAndSettle();

      expect(find.text('Reset Your Password'), findsOneWidget);
      expect(find.text('New Password'), findsOneWidget);
      expect(find.text('Confirm New Password'), findsOneWidget);
      expect(find.text('Update Password'), findsOneWidget);

      final updateBtn = find.widgetWithText(ElevatedButton, 'Update Password');
      await tester.ensureVisible(updateBtn);
      await tester.tap(updateBtn);
      await tester.pumpAndSettle();

      expect(find.text('Please enter your password'), findsOneWidget);
    });
  });
}
