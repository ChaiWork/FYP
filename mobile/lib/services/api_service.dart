import 'dart:convert';
import 'dart:io';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:http/http.dart' as http;

class ApiException implements Exception {
  final String message;
  final int statusCode;
  ApiException(this.message, this.statusCode);
  @override
  String toString() => message;
}

class ApiService {
  static const String _defaultBaseUrl = String.fromEnvironment(
    'CAREBEACON_API_URL',
    defaultValue: 'http://10.0.2.2:8000',
  );

  final FlutterSecureStorage _storage = const FlutterSecureStorage();
  String baseUrl = _defaultBaseUrl;

  Future<String?> getAccessToken() => _storage.read(key: 'cb_access_token');
  Future<String?> getRefreshToken() => _storage.read(key: 'cb_refresh_token');

  Future<void> saveTokens(String access, String refresh) async {
    await _storage.write(key: 'cb_access_token', value: access);
    await _storage.write(key: 'cb_refresh_token', value: refresh);
  }

  Future<void> clearTokens() async {
    await _storage.delete(key: 'cb_access_token');
    await _storage.delete(key: 'cb_refresh_token');
  }

  Future<bool> _refreshSession() async {
    final refresh = await getRefreshToken();
    if (refresh == null) return false;
    try {
      final res = await http.post(
        Uri.parse('$baseUrl/api/v1/auth/refresh'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({'refresh_token': refresh}),
      );
      if (res.statusCode != 200) return false;
      final data = jsonDecode(res.body) as Map<String, dynamic>;
      await saveTokens(data['access_token'] as String, data['refresh_token'] as String);
      return true;
    } catch (_) {
      return false;
    }
  }

  Future<dynamic> request(
    String method,
    String path, {
    Map<String, dynamic>? body,
    bool auth = true,
  }) async {
    final headers = <String, String>{'Content-Type': 'application/json'};
    if (auth) {
      final token = await getAccessToken();
      if (token != null) headers['Authorization'] = 'Bearer $token';
    }

    final uri = Uri.parse('$baseUrl$path');
    http.Response res;
    switch (method.toUpperCase()) {
      case 'GET':
        res = await http.get(uri, headers: headers).timeout(const Duration(seconds: 15));
        break;
      case 'POST':
        res = await http.post(uri, headers: headers, body: body != null ? jsonEncode(body) : null).timeout(const Duration(seconds: 20));
        break;
      case 'PUT':
        res = await http.put(uri, headers: headers, body: body != null ? jsonEncode(body) : null).timeout(const Duration(seconds: 15));
        break;
      case 'PATCH':
        res = await http.patch(uri, headers: headers, body: body != null ? jsonEncode(body) : null).timeout(const Duration(seconds: 15));
        break;
      case 'DELETE':
        res = await http.delete(uri, headers: headers).timeout(const Duration(seconds: 15));
        break;
      default:
        throw ApiException('Unsupported HTTP method', 400);
    }

    if (res.statusCode == 401 && auth && await _refreshSession()) {
      return request(method, path, body: body, auth: true);
    }

    if (res.statusCode < 200 || res.statusCode >= 300) {
      String detail = res.reasonPhrase ?? 'Request failed';
      try {
        final decoded = jsonDecode(res.body);
        if (decoded is Map && decoded['detail'] != null) {
          detail = decoded['detail'].toString();
        }
      } catch (_) {}
      throw ApiException(detail, res.statusCode);
    }

    if (res.body.isEmpty) return {};
    return jsonDecode(res.body);
  }

  Future<List<int>> downloadPdfBytes(String reportId) async {
    final token = await getAccessToken();
    final res = await http.get(
      Uri.parse('$baseUrl/api/v1/reports/$reportId/download'),
      headers: token != null ? {HttpHeaders.authorizationHeader: 'Bearer $token'} : {},
    );
    if (res.statusCode != 200) {
      throw ApiException('Failed to download report PDF', res.statusCode);
    }
    return res.bodyBytes;
  }
}
