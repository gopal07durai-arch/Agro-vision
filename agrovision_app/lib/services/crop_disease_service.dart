import 'dart:async';
import 'dart:convert';
import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import '../core/constants/api_config.dart';
import '../core/l10n/agricultural_localizations.dart';

class CropDiseaseResult {
  final bool success;
  final String crop;
  final String disease;
  final String overview;
  final String symptoms;
  final String fertilizer;
  final String treatment;
  final String dosage;
  final String timing;
  final String prevention;
  final String precautions;
  final String response;
  final String language;
  final String? source;
  final String? errorCode;
  final String? errorMessage;

  const CropDiseaseResult({
    required this.success,
    required this.crop,
    required this.disease,
    this.overview = '',
    this.symptoms = '',
    this.fertilizer = '',
    this.treatment = '',
    this.dosage = '',
    this.timing = '',
    this.prevention = '',
    this.precautions = '',
    this.response = '',
    this.language = 'en',
    this.source,
    this.errorCode,
    this.errorMessage,
  });

  factory CropDiseaseResult.fromJson(Map<String, dynamic> json) {
    return CropDiseaseResult(
      success: json['success'] as bool? ?? false,
      crop: json['crop'] as String? ?? '',
      disease: json['disease'] as String? ?? '',
      overview: json['overview'] as String? ?? '',
      symptoms: json['symptoms'] as String? ?? '',
      fertilizer: json['fertilizer'] as String? ?? '',
      treatment: json['treatment'] as String? ?? '',
      dosage: json['dosage'] as String? ?? '',
      timing: json['timing'] as String? ?? '',
      prevention: json['prevention'] as String? ?? '',
      precautions: json['precautions'] as String? ?? '',
      response: json['response'] as String? ?? '',
      language: json['language'] as String? ?? 'en',
      source: json['source'] as String?,
      errorCode: json['error_code'] as String?,
      errorMessage: json['message'] as String?,
    );
  }

  factory CropDiseaseResult.error(String code, String message) {
    return CropDiseaseResult(
      success: false,
      crop: '',
      disease: '',
      errorCode: code,
      errorMessage: message,
    );
  }
}

class CropDiseaseService {
  static final CropDiseaseService _instance = CropDiseaseService._internal();
  factory CropDiseaseService() => _instance;
  CropDiseaseService._internal();

  static const Duration _timeout = Duration(seconds: 45);

  List<String> get _candidateUrls {
    final configured = ApiConfig.baseUrl;
    final list = <String>[];
    if (configured.isNotEmpty) {
      list.add(configured);
    }
    final devUrl = ApiConfig.developmentBaseUrl;
    if (devUrl.isNotEmpty && !list.contains(devUrl)) {
      list.add(devUrl);
    }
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
    }
    if (!list.contains(ApiConfig.productionBaseUrl)) {
      list.add(ApiConfig.productionBaseUrl);
    }
    return list;
  }

  Future<CropDiseaseResult> getRecommendation({
    required String crop,
    required String disease,
    required String language,
  }) async {
    final cleanCrop = crop.trim();
    final cleanDisease = disease.trim();
    final cleanLang = language.trim();

    final body = {
      'crop': cleanCrop,
      'disease': cleanDisease,
      'language': cleanLang,
    };

    // Try cloud / local API first
    for (final base in _candidateUrls) {
      final uri = Uri.parse('$base/api/ai/crop-disease');
      debugPrint('[CropDiseaseService] Requesting $uri');

      try {
        final response = await http
            .post(
              uri,
              headers: {
                'Content-Type': 'application/json',
                'Accept': 'application/json',
              },
              body: jsonEncode(body),
            )
            .timeout(_timeout);

        debugPrint('[CropDiseaseService] Response status: ${response.statusCode}');

        if (response.statusCode == 200) {
          final parsed = _parseJson(response.body);
          if (parsed.isNotEmpty) {
            return CropDiseaseResult.fromJson(parsed);
          }
        }

        // Retry next URL if 502/503 (Render cold start)
        if (response.statusCode >= 500 &&
            _candidateUrls.length > 1 &&
            base != _candidateUrls.last) {
          continue;
        }
      } catch (e) {
        debugPrint('[CropDiseaseService] Network issue on $base: $e');
        if (base != _candidateUrls.last) continue;
      }
    }

    // ── Resilient On-Device Agricultural Fallback ──────────────────────────────
    // If backend is waking up or offline, retrieve directly from on-device dataset
    final offlineRes = _getOfflineFallback(cleanCrop, cleanDisease, cleanLang);
    if (offlineRes.success) {
      return offlineRes;
    }

    return CropDiseaseResult.error(
      'NOT_FOUND',
      'Recommendation is currently unavailable for this crop and disease.',
    );
  }

  CropDiseaseResult _getOfflineFallback(String crop, String disease, String lang) {
    try {
      final rec = AgriculturalLocalizations.getLocalizedRecommendation(crop, disease, null, lang);
      if (rec != null) {
        final fert = rec.fertilizerSection;
        final fertStr = fert != null
            ? '${fert.name} (${fert.dosage ?? ''}) - ${fert.applicationMethod ?? ''}'
            : (rec.productName ?? '');
        return CropDiseaseResult(
          success: true,
          crop: crop,
          disease: disease,
          overview: rec.purpose ?? 'Care recommendation for $crop affected by $disease.',
          symptoms: 'Identified symptoms of $disease on $crop leaf and foliage.',
          treatment: '${rec.productName ?? ''} (${rec.activeIngredient ?? ''}) - ${rec.formulation ?? ''}. ${rec.organicAlternative != null ? "Organic: ${rec.organicAlternative!}" : ""}',
          fertilizer: fertStr,
          dosage: rec.dosage ?? fert?.dosage ?? 'Apply according to package label.',
          timing: rec.applicationTiming ?? fert?.growthStage ?? 'Apply upon first symptom appearance.',
          prevention: rec.prevention ?? 'Maintain proper sanitation and crop rotation.',
          precautions: rec.precautions ?? rec.safetyNotes ?? 'Wear protective gloves and apply in cool hours of the day.',
          language: lang,
        );
      }
    } catch (e) {
      debugPrint('[CropDiseaseService] Offline fallback lookup error: $e');
    }
    return CropDiseaseResult.error(
      'NOT_FOUND',
      'Recommendation is currently unavailable for this crop and disease.',
    );
  }

  Map<String, dynamic> _parseJson(String body) {
    try {
      final d = jsonDecode(body);
      if (d is Map<String, dynamic>) return d;
    } catch (_) {}
    return {};
  }
}
