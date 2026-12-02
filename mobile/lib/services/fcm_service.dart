import 'package:firebase_core/firebase_core.dart';
import 'package:firebase_messaging/firebase_messaging.dart';
import 'package:flutter/foundation.dart';
import 'api_service.dart';

class FcmService {
  final ApiService api;
  FcmService(this.api);

  Future<void> initializeAndRegisterToken() async {
    try {
      await Firebase.initializeApp();
      final messaging = FirebaseMessaging.instance;
      await messaging.requestPermission(alert: true, badge: true, sound: true);
      final token = await messaging.getToken();
      if (token != null && token.isNotEmpty) {
        await api.request('POST', '/api/v1/alerts/fcm-token', body: {
          'fcm_token': token,
          'platform': 'android',
        });
      }
      FirebaseMessaging.onMessage.listen((RemoteMessage message) {
        debugPrint('CareBeacon FCM foreground alert: ${message.notification?.title}');
      });
    } catch (e) {
      // Gracefully continue when google-services.json is not yet configured in local dev
      debugPrint('FCM initialization skipped (configure google-services.json for live push): $e');
    }
  }
}
