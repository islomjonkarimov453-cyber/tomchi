/// API manzili bilan ishlash.
///
/// Standart manzil — ishlab chiqarishdagi PythonAnywhere backend:
/// `https://tomchi.pythonanywhere.com/api`.
/// Boshqa serverga ulanish uchun build vaqtida `--dart-define=API_BASE_URL=...`
/// berish yoki ilova sozlamalarida manzilni o'zgartirish mumkin.
class ApiConfig {
  static const String defaultBaseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'https://tomchi.pythonanywhere.com/api',
  );

  static String baseUrl = defaultBaseUrl;

  /// `http://host:port` ko'rinishidagi manba (rasm URL'lari uchun).
  static String get origin {
    final uri = Uri.tryParse(baseUrl);
    if (uri == null || uri.host.isEmpty) {
      return '';
    }
    final buffer = StringBuffer('${uri.scheme}://${uri.host}');
    if (uri.hasPort) {
      buffer.write(':${uri.port}');
    }
    return buffer.toString();
  }

  /// Backend qaytargan nisbiy rasm yo'lini to'liq URL'ga aylantiradi.
  static String mediaUrl(String? path) {
    if (path == null || path.isEmpty) {
      return '';
    }
    if (path.startsWith('http://') || path.startsWith('https://')) {
      return path;
    }
    final clean = path.startsWith('/') ? path : '/$path';
    return '$origin$clean';
  }
}
