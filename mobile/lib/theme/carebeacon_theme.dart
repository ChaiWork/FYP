import 'package:flutter/material.dart';

class CareBeaconColors {
  static const canvas = Color(0xFFF6F7F4);
  static const surface = Color(0xFFFFFFFF);
  static const subtle = Color(0xFFEEF1EC);
  static const border = Color(0xFFE2E6DF);
  static const navy = Color(0xFF10233E);
  static const navyLight = Color(0xFF1A355B);
  static const textPrimary = Color(0xFF1A2433);
  static const textSecondary = Color(0xFF526072);

  static const riskLowInk = Color(0xFF1B7A6E);
  static const riskLowBg = Color(0xFFE8F5F1);
  static const riskLowBorder = Color(0xFF99D5C9);

  static const riskModInk = Color(0xFF9A4D08);
  static const riskModBg = Color(0xFFFEF3C7);
  static const riskModBorder = Color(0xFFF59E0B);

  static const riskHighInk = Color(0xFFB91C1C);
  static const riskHighBg = Color(0xFFFEE2E2);
  static const riskHighBorder = Color(0xFFDC2626);
}

ThemeData buildCareBeaconTheme() {
  return ThemeData(
    useMaterial3: true,
    scaffoldBackgroundColor: CareBeaconColors.canvas,
    colorScheme: const ColorScheme.light(
      primary: CareBeaconColors.navy,
      secondary: CareBeaconColors.riskLowInk,
      surface: CareBeaconColors.surface,
      error: CareBeaconColors.riskHighInk,
      onPrimary: Colors.white,
      onSurface: CareBeaconColors.textPrimary,
    ),
    appBarTheme: const AppBarTheme(
      backgroundColor: CareBeaconColors.navy,
      foregroundColor: Colors.white,
      elevation: 0,
      centerTitle: false,
    ),
    cardTheme: CardThemeData(
      color: CareBeaconColors.surface,
      elevation: 0,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(14),
        side: const BorderSide(color: CareBeaconColors.border),
      ),
    ),
    elevatedButtonTheme: ElevatedButtonThemeData(
      style: ElevatedButton.styleFrom(
        backgroundColor: CareBeaconColors.navy,
        foregroundColor: Colors.white,
        minimumSize: const Size(48, 52),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
        textStyle: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600),
      ),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        foregroundColor: CareBeaconColors.navy,
        minimumSize: const Size(48, 48),
        side: const BorderSide(color: CareBeaconColors.border),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
      ),
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: Colors.white,
      border: OutlineInputBorder(
        borderRadius: BorderRadius.circular(12),
        borderSide: const BorderSide(color: CareBeaconColors.border),
      ),
      enabledBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(12),
        borderSide: const BorderSide(color: CareBeaconColors.border),
      ),
      contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
    ),
    textTheme: const TextTheme(
      headlineSmall: TextStyle(fontSize: 22, fontWeight: FontWeight.w700, color: CareBeaconColors.textPrimary),
      titleMedium: TextStyle(fontSize: 17, fontWeight: FontWeight.w600, color: CareBeaconColors.textPrimary),
      bodyLarge: TextStyle(fontSize: 16, color: CareBeaconColors.textPrimary),
      bodyMedium: TextStyle(fontSize: 14, color: CareBeaconColors.textSecondary),
    ),
  );
}
