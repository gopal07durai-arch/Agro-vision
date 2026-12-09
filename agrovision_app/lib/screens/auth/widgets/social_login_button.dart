import 'package:flutter/material.dart';
import '../../../core/theme/app_theme.dart';

enum SocialProviderType { google, facebook, apple }

class SocialLoginButton extends StatelessWidget {
  final SocialProviderType providerType;
  final String label;
  final VoidCallback? onPressed;
  final bool isLoading;

  const SocialLoginButton({
    super.key,
    required this.providerType,
    required this.label,
    required this.onPressed,
    this.isLoading = false,
  });

  @override
  Widget build(BuildContext context) {
    final isDark = Theme.of(context).brightness == Brightness.dark;

    return SizedBox(
      width: double.infinity,
      height: 52,
      child: OutlinedButton(
        onPressed: isLoading ? null : onPressed,
        style: OutlinedButton.styleFrom(
          backgroundColor: isDark ? const Color(0xFF0F172A) : Colors.white,
          side: BorderSide(
            color: isDark ? const Color(0xFF334155) : const Color(0xFFE2E8F0),
            width: 1.2,
          ),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(14),
          ),
          padding: const EdgeInsets.symmetric(horizontal: 16),
        ),
        child: isLoading
            ? const SizedBox(
                width: 20,
                height: 20,
                child: CircularProgressIndicator(strokeWidth: 2, color: AppTheme.emeraldGreen),
              )
            : Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  _buildProviderIcon(),
                  const SizedBox(width: 12),
                  Text(
                    label,
                    style: TextStyle(
                      fontFamily: 'Poppins',
                      fontWeight: FontWeight.w600,
                      fontSize: 14,
                      color: isDark ? Colors.white : const Color(0xFF1E293B),
                    ),
                  ),
                ],
              ),
      ),
    );
  }

  Widget _buildProviderIcon() {
    switch (providerType) {
      case SocialProviderType.google:
        return _GoogleGIcon();
      case SocialProviderType.facebook:
        return const Icon(
          Icons.facebook_rounded,
          color: Color(0xFF1877F2),
          size: 24,
        );
      case SocialProviderType.apple:
        return const Icon(
          Icons.apple,
          color: Colors.white,
          size: 24,
        );
    }
  }
}

class _GoogleGIcon extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    return Container(
      width: 22,
      height: 22,
      decoration: const BoxDecoration(shape: BoxShape.circle),
      child: CustomPaint(
        painter: _GoogleLogoPainter(),
      ),
    );
  }
}

/// Custom painter for crisp, vector Google 'G' icon
class _GoogleLogoPainter extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    final w = size.width;
    final h = size.height;
    final center = Offset(w / 2, h / 2);

    // Blue paint
    final blue = Paint()..color = const Color(0xFF4285F4);
    // Red paint
    final red = Paint()..color = const Color(0xFFEA4335);
    // Yellow paint
    final yellow = Paint()..color = const Color(0xFFFBBC05);
    // Green paint
    final green = Paint()..color = const Color(0xFF34A853);

    final rect = Rect.fromCircle(center: center, radius: w / 2);

    // Blue (Right arc)
    final bluePath = Path()
      ..moveTo(center.dx, center.dy)
      ..arcTo(rect, -0.6, 1.2, false)
      ..close();
    canvas.drawPath(bluePath, blue);

    // Green (Bottom arc)
    final greenPath = Path()
      ..moveTo(center.dx, center.dy)
      ..arcTo(rect, 0.6, 1.4, false)
      ..close();
    canvas.drawPath(greenPath, green);

    // Yellow (Bottom-left arc)
    final yellowPath = Path()
      ..moveTo(center.dx, center.dy)
      ..arcTo(rect, 2.0, 1.2, false)
      ..close();
    canvas.drawPath(yellowPath, yellow);

    // Red (Top arc)
    final redPath = Path()
      ..moveTo(center.dx, center.dy)
      ..arcTo(rect, 3.2, 1.5, false)
      ..close();
    canvas.drawPath(redPath, red);

    // Center white cutout
    final whitePaint = Paint()..color = Colors.white;
    canvas.drawCircle(center, w * 0.28, whitePaint);

    // Blue cross bar
    final barPaint = Paint()..color = const Color(0xFF4285F4);
    canvas.drawRect(
      Rect.fromLTWH(center.dx - 1, center.dy - w * 0.12, w * 0.5, w * 0.24),
      barPaint,
    );
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}
