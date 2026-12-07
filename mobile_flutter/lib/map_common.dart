import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:url_launcher/url_launcher.dart';

// Marker colors for campus place categories; keep in sync with
// frontend/src/campusCategories.js.
const Map<String, Color> categoryColors = {
  'academic': Color(0xFF6D28D9),
  'admin': Color(0xFF475569),
  'library': Color(0xFF0E7490),
  'hostel': Color(0xFFB45309),
  'dining': Color(0xFFC2410C),
  'sports': Color(0xFF15803D),
  'medical': Color(0xFFDC2626),
  'worship': Color(0xFFA21CAF),
  'gate': Color(0xFF1D4ED8),
  'parking': Color(0xFF64748B),
  'transport': Color(0xFF0369A1),
  'other': Color(0xFF71717A),
};

Color categoryColor(String category) => categoryColors[category] ?? categoryColors['other']!;

/// Free OpenStreetMap tiles. The OSM tile policy requires an identifying user agent.
TileLayer osmTileLayer() => TileLayer(
      urlTemplate: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
      userAgentPackageName: 'com.rex.rex_campus_flutter',
      maxZoom: 19,
    );

Widget osmAttribution() => RichAttributionWidget(
      attributions: [
        TextSourceAttribution(
          'OpenStreetMap contributors',
          onTap: () => launchUrl(Uri.parse('https://www.openstreetmap.org/copyright')),
        ),
      ],
    );

Widget dotMarker(Color color, {double size = 18, bool selected = false}) => Container(
      width: size,
      height: size,
      decoration: BoxDecoration(
        color: color,
        shape: BoxShape.circle,
        border: Border.all(color: selected ? Colors.black : Colors.white, width: selected ? 3 : 2),
        boxShadow: const [BoxShadow(color: Color(0x44000000), blurRadius: 3, offset: Offset(0, 1))],
      ),
    );
