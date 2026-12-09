import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:provider/provider.dart';
import 'package:supabase_flutter/supabase_flutter.dart';
import 'core/theme/app_theme.dart';
import 'core/providers/app_provider.dart';
import 'core/l10n/app_localizations.dart';
import 'screens/splash/splash_screen.dart';
import 'screens/auth/reset_password_screen.dart';

class AgroVisionApp extends StatefulWidget {
  const AgroVisionApp({super.key});

  static final GlobalKey<NavigatorState> navigatorKey = GlobalKey<NavigatorState>();

  @override
  State<AgroVisionApp> createState() => _AgroVisionAppState();
}

class _AgroVisionAppState extends State<AgroVisionApp> {
  StreamSubscription<AuthState>? _authSubscription;

  @override
  void initState() {
    super.initState();
    _initAuthListener();
  }

  void _initAuthListener() {
    try {
      _authSubscription = Supabase.instance.client.auth.onAuthStateChange.listen((data) {
        final event = data.event;
        debugPrint('[App] AuthChangeEvent: $event');
        if (event == AuthChangeEvent.passwordRecovery) {
          AgroVisionApp.navigatorKey.currentState?.push(
            MaterialPageRoute(builder: (_) => const ResetPasswordScreen()),
          );
        }
      });
    } catch (e) {
      debugPrint('[App] Auth listener skipped (Supabase client not ready): $e');
    }
  }

  @override
  void dispose() {
    _authSubscription?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Consumer<AppProvider>(
      builder: (context, appProvider, _) {
        return MaterialApp(
          navigatorKey: AgroVisionApp.navigatorKey,
          title: 'AgroVision AI',
          debugShowCheckedModeBanner: false,
          theme: AppTheme.lightTheme,
          darkTheme: AppTheme.darkTheme,
          themeMode: appProvider.darkMode ? ThemeMode.dark : ThemeMode.light,
          locale: Locale(appProvider.languageCode),
          supportedLocales: const [
            Locale('en'),
            Locale('ta'),
            Locale('hi'),
            Locale('ml'),
          ],
          localizationsDelegates: const [
            AppLocalizations.delegate,
            GlobalMaterialLocalizations.delegate,
            GlobalWidgetsLocalizations.delegate,
            GlobalCupertinoLocalizations.delegate,
          ],
          home: const SplashScreen(),
        );
      },
    );
  }
}
