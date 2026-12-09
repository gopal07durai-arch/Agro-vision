import 'dart:async';
import 'dart:io';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import '../../../core/constants/app_config.dart';
import '../../../core/theme/app_theme.dart';

class DiagnosticCheckItem {
  final String title;
  final bool isSuccess;
  final String details;
  final String? actionRequired;

  const DiagnosticCheckItem({
    required this.title,
    required this.isSuccess,
    required this.details,
    this.actionRequired,
  });
}

class AuthDiagnosticDialog extends StatefulWidget {
  const AuthDiagnosticDialog({super.key});

  static Future<void> show(BuildContext context) {
    return showDialog(
      context: context,
      builder: (_) => const AuthDiagnosticDialog(),
    );
  }

  @override
  State<AuthDiagnosticDialog> createState() => _AuthDiagnosticDialogState();
}

class _AuthDiagnosticDialogState extends State<AuthDiagnosticDialog> {
  bool _isRunning = true;
  final List<DiagnosticCheckItem> _results = [];
  String _overallDiagnosis = '';
  String? _recommendation;

  @override
  void initState() {
    super.initState();
    _runDiagnostics();
  }

  Future<void> _runDiagnostics() async {
    setState(() {
      _isRunning = true;
      _results.clear();
      _overallDiagnosis = '';
      _recommendation = null;
    });

    final rawUrl = AppConfig.supabaseUrl.trim();
    final rawKey = AppConfig.supabaseAnonKey.trim();

    // ── 1. Configuration Check ──
    Uri? uri;
    try {
      uri = Uri.parse(rawUrl);
    } catch (_) {}

    final isUrlValid = uri != null && uri.hasScheme && uri.hasAuthority && uri.host.isNotEmpty;
    final isKeyValid = rawKey.isNotEmpty && rawKey.length > 20;

    if (!isUrlValid || !isKeyValid) {
      _results.add(const DiagnosticCheckItem(
        title: 'Layer 1: Configuration in .env',
        isSuccess: false,
        details: 'SUPABASE_URL or SUPABASE_ANON_KEY is missing, empty, or malformed.',
        actionRequired: 'Open agrovision_app/.env and configure valid SUPABASE_URL and SUPABASE_ANON_KEY.',
      ));
      setState(() {
        _isRunning = false;
        _overallDiagnosis = 'Configuration Error in .env';
        _recommendation = 'Please update agrovision_app/.env with a valid Supabase project URL and anon key.';
      });
      return;
    }

    final maskedHost = uri.host;
    _results.add(DiagnosticCheckItem(
      title: 'Layer 1: Configuration in .env',
      isSuccess: true,
      details: 'URL parsed: https://$maskedHost (Key length: ${rawKey.length} chars)',
    ));

    // ── 2. Device Internet Connectivity ──
    bool hasInternet = false;
    try {
      final googleLookup = await InternetAddress.lookup('google.com')
          .timeout(const Duration(seconds: 4));
      hasInternet = googleLookup.isNotEmpty && googleLookup[0].rawAddress.isNotEmpty;
    } catch (_) {
      try {
        final cfLookup = await InternetAddress.lookup('cloudflare.com')
            .timeout(const Duration(seconds: 4));
        hasInternet = cfLookup.isNotEmpty && cfLookup[0].rawAddress.isNotEmpty;
      } catch (_) {
        hasInternet = false;
      }
    }

    if (!hasInternet) {
      _results.add(const DiagnosticCheckItem(
        title: 'Layer 2: Device Internet Connectivity',
        isSuccess: false,
        details: 'Cannot resolve standard public domains (google.com / cloudflare.com).',
        actionRequired: 'Check your device Wi-Fi, cellular data, or Android emulator network bridge.',
      ));
      setState(() {
        _isRunning = false;
        _overallDiagnosis = 'Device Has No Internet Connection';
        _recommendation = 'Ensure your device or Android emulator has working internet access before testing authentication.';
      });
      return;
    }

    _results.add(const DiagnosticCheckItem(
      title: 'Layer 2: Device Internet Connectivity',
      isSuccess: true,
      details: 'Device internet is active (resolved external domains successfully).',
    ));

    // ── 3. Hostname DNS Resolution ──
    bool hostResolves = false;
    String hostIp = '';
    try {
      final lookup = await InternetAddress.lookup(uri.host)
          .timeout(const Duration(seconds: 5));
      if (lookup.isNotEmpty && lookup[0].rawAddress.isNotEmpty) {
        hostResolves = true;
        hostIp = lookup.map((e) => e.address).join(', ');
      }
    } on SocketException catch (e) {
      debugPrint('[Diag] DNS resolution failed: $e');
      hostResolves = false;
    } catch (e) {
      debugPrint('[Diag] DNS lookup error: $e');
      hostResolves = false;
    }

    if (!hostResolves) {
      _results.add(DiagnosticCheckItem(
        title: 'Layer 3: Supabase DNS Resolution',
        isSuccess: false,
        details: "Hostname '$maskedHost' does NOT exist in DNS (NXDOMAIN).",
        actionRequired: "1. The Supabase project is PAUSED (free projects pause after 7 days of inactivity).\n"
            "2. Or the project URL in .env has a typographical error.\n"
            "Fix: Go to https://supabase.com/dashboard, click 'Resume Project', or copy the exact URL under Settings -> API.",
      ));
      setState(() {
        _isRunning = false;
        _overallDiagnosis = 'Supabase Hostname Does Not Exist (DNS NXDOMAIN)';
        _recommendation = "Your project '$maskedHost' is paused or deleted in Supabase. Open https://supabase.com/dashboard and click 'Resume Project' to restore the DNS record.";
      });
      return;
    }

    _results.add(DiagnosticCheckItem(
      title: 'Layer 3: Supabase DNS Resolution',
      isSuccess: true,
      details: 'Host resolved to: $hostIp',
    ));

    // ── 4. HTTPS TCP Handshake (Port 443) ──
    bool tcpOk = false;
    try {
      final socket = await Socket.connect(uri.host, 443, timeout: const Duration(seconds: 4));
      socket.destroy();
      tcpOk = true;
    } catch (e) {
      debugPrint('[Diag] TCP connect failed: $e');
      tcpOk = false;
    }

    if (!tcpOk) {
      _results.add(const DiagnosticCheckItem(
        title: 'Layer 4: HTTPS Port 443 Connection',
        isSuccess: false,
        details: 'Cannot establish TCP connection on port 443.',
        actionRequired: 'Verify firewall, VPN, or private DNS settings allowing outbound TLS on port 443.',
      ));
      setState(() {
        _isRunning = false;
        _overallDiagnosis = 'Port 443 Connection Failed';
        _recommendation = 'A firewall or proxy is blocking outbound HTTPS connections to Supabase.';
      });
      return;
    }

    _results.add(const DiagnosticCheckItem(
      title: 'Layer 4: HTTPS Port 443 Connection',
      isSuccess: true,
      details: 'TCP port 443 handshake successful.',
    ));

    // ── 5. Supabase Auth Endpoint Probe ──
    bool authEndpointOk = false;
    int statusCode = 0;
    try {
      final healthUri = Uri.parse('${uri.origin}/auth/v1/health');
      final resp = await http.get(healthUri, headers: {
        'apikey': rawKey,
      }).timeout(const Duration(seconds: 5));
      statusCode = resp.statusCode;
      authEndpointOk = resp.statusCode == 200 || resp.statusCode == 401; // 401 still means reachable
    } catch (e) {
      debugPrint('[Diag] Auth probe error: $e');
    }

    if (authEndpointOk) {
      _results.add(DiagnosticCheckItem(
        title: 'Layer 5: Supabase Auth Endpoint',
        isSuccess: true,
        details: 'Supabase Auth service responded (HTTP $statusCode). Ready for signup/login.',
      ));
      setState(() {
        _isRunning = false;
        _overallDiagnosis = 'All Systems Operational';
        _recommendation = 'Supabase Auth is online, resolving, and ready for authentication requests.';
      });
    } else {
      _results.add(DiagnosticCheckItem(
        title: 'Layer 5: Supabase Auth Endpoint',
        isSuccess: false,
        details: 'Auth endpoint /auth/v1/health did not respond (HTTP $statusCode).',
        actionRequired: 'Verify that the anonymous key has permission to access the auth service.',
      ));
      setState(() {
        _isRunning = false;
        _overallDiagnosis = 'Auth Service Unreachable';
        _recommendation = 'Check project status and API keys in your Supabase Dashboard.';
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final isDark = Theme.of(context).brightness == Brightness.dark;
    return AlertDialog(
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(24)),
      contentPadding: const EdgeInsets.all(24),
      title: Row(
        children: [
          Container(
            padding: const EdgeInsets.all(8),
            decoration: BoxDecoration(
              color: AppTheme.emeraldGreen.withOpacity(0.12),
              borderRadius: BorderRadius.circular(12),
            ),
            child: const Icon(Icons.network_check_rounded, color: AppTheme.emeraldGreen, size: 24),
          ),
          const SizedBox(width: 12),
          const Expanded(
            child: Text(
              'Network & Auth Diagnostic',
              style: TextStyle(fontFamily: 'Poppins', fontWeight: FontWeight.w700, fontSize: 18),
            ),
          ),
        ],
      ),
      content: SizedBox(
        width: double.maxFinite,
        child: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              if (_isRunning) ...[
                const Center(
                  child: Padding(
                    padding: EdgeInsets.symmetric(vertical: 24),
                    child: Column(
                      children: [
                        CircularProgressIndicator(color: AppTheme.emeraldGreen),
                        SizedBox(height: 14),
                        Text(
                          'Probing Network & Supabase Layers...',
                          style: TextStyle(fontFamily: 'Poppins', fontSize: 13, color: Color(0xFF64748B)),
                        ),
                      ],
                    ),
                  ),
                ),
              ] else ...[
                // Overall Diagnosis Banner
                Container(
                  width: double.infinity,
                  padding: const EdgeInsets.all(14),
                  decoration: BoxDecoration(
                    color: _overallDiagnosis == 'All Systems Operational'
                        ? const Color(0xFFF0FDF4)
                        : const Color(0xFFFEF2F2),
                    borderRadius: BorderRadius.circular(14),
                    border: Border.all(
                      color: _overallDiagnosis == 'All Systems Operational'
                          ? const Color(0xFF86EFAC)
                          : const Color(0xFFFCA5A5),
                    ),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Icon(
                            _overallDiagnosis == 'All Systems Operational'
                                ? Icons.check_circle_rounded
                                : Icons.error_rounded,
                            color: _overallDiagnosis == 'All Systems Operational'
                                ? const Color(0xFF16A34A)
                                : const Color(0xFFDC2626),
                            size: 18,
                          ),
                          const SizedBox(width: 8),
                          Expanded(
                            child: Text(
                              _overallDiagnosis,
                              style: TextStyle(
                                fontFamily: 'Poppins',
                                fontWeight: FontWeight.w700,
                                fontSize: 13,
                                color: _overallDiagnosis == 'All Systems Operational'
                                    ? const Color(0xFF166534)
                                    : const Color(0xFF991B1B),
                              ),
                            ),
                          ),
                        ],
                      ),
                      if (_recommendation != null) ...[
                        const SizedBox(height: 6),
                        Text(
                          _recommendation!,
                          style: TextStyle(
                            fontFamily: 'Poppins',
                            fontSize: 12,
                            height: 1.4,
                            color: _overallDiagnosis == 'All Systems Operational'
                                ? const Color(0xFF15803D)
                                : const Color(0xFFB91C1C),
                          ),
                        ),
                      ],
                    ],
                  ),
                ),
                const SizedBox(height: 18),
                const Text(
                  'Layer-by-Layer Verification:',
                  style: TextStyle(fontFamily: 'Poppins', fontWeight: FontWeight.w600, fontSize: 13),
                ),
                const SizedBox(height: 10),
                ..._results.map((r) => _buildCheckTile(r, isDark)),
              ],
            ],
          ),
        ),
      ),
      actions: [
        if (!_isRunning)
          TextButton.icon(
            onPressed: _runDiagnostics,
            icon: const Icon(Icons.refresh_rounded, size: 16, color: AppTheme.emeraldGreen),
            label: const Text(
              'Re-run Test',
              style: TextStyle(fontFamily: 'Poppins', fontWeight: FontWeight.w600, color: AppTheme.emeraldGreen),
            ),
          ),
        ElevatedButton(
          onPressed: () => Navigator.of(context).pop(),
          style: ElevatedButton.styleFrom(
            backgroundColor: AppTheme.emeraldGreen,
            foregroundColor: Colors.white,
            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
          ),
          child: const Text('Close'),
        ),
      ],
    );
  }

  Widget _buildCheckTile(DiagnosticCheckItem item, bool isDark) {
    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: isDark ? const Color(0xFF0F172A) : const Color(0xFFF8FAFC),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(
          color: item.isSuccess
              ? const Color(0xFF86EFAC).withOpacity(0.5)
              : const Color(0xFFFCA5A5).withOpacity(0.5),
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(
                item.isSuccess ? Icons.check_circle_rounded : Icons.cancel_rounded,
                color: item.isSuccess ? const Color(0xFF16A34A) : const Color(0xFFDC2626),
                size: 16,
              ),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  item.title,
                  style: const TextStyle(fontFamily: 'Poppins', fontWeight: FontWeight.w600, fontSize: 12),
                ),
              ),
            ],
          ),
          const SizedBox(height: 4),
          Padding(
            padding: const EdgeInsets.only(left: 24),
            child: Text(
              item.details,
              style: TextStyle(
                fontFamily: 'Poppins',
                fontSize: 11,
                color: isDark ? Colors.white70 : const Color(0xFF64748B),
                height: 1.3,
              ),
            ),
          ),
          if (item.actionRequired != null) ...[
            const SizedBox(height: 6),
            Padding(
              padding: const EdgeInsets.only(left: 24),
              child: Container(
                padding: const EdgeInsets.all(8),
                decoration: BoxDecoration(
                  color: const Color(0xFFFFFBEB),
                  borderRadius: BorderRadius.circular(8),
                  border: Border.all(color: const Color(0xFFFDE68A)),
                ),
                child: Text(
                  item.actionRequired!,
                  style: const TextStyle(
                    fontFamily: 'Poppins',
                    fontSize: 11,
                    color: Color(0xFF92400E),
                    height: 1.3,
                  ),
                ),
              ),
            ),
          ],
        ],
      ),
    );
  }
}
