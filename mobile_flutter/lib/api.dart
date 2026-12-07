import 'dart:convert';

import 'package:http/http.dart' as http;
import 'package:latlong2/latlong.dart';

class Api {
  Api(this.base);

  final String base;

  Future<dynamic> _get(String path) async {
    final res = await http.get(Uri.parse('$base$path')).timeout(const Duration(seconds: 15));
    if (res.statusCode != 200) {
      throw Exception('HTTP ${res.statusCode}');
    }
    // Decode as UTF-8 explicitly: names may contain non-Latin text (e.g. Tamil).
    return jsonDecode(utf8.decode(res.bodyBytes));
  }

  Future<List<dynamic>> colleges() async => (await _get('/api/colleges')) as List<dynamic>;

  Future<List<dynamic>> searchColleges(String q) async =>
      (await _get('/api/search?q=${Uri.encodeQueryComponent(q)}')) as List<dynamic>;

  Future<Campus> campus(String id) async =>
      Campus.fromJson((await _get('/api/campuses/${Uri.encodeComponent(id)}')) as Map<String, dynamic>);
}

LatLng _point(dynamic p) => LatLng((p[0] as num).toDouble(), (p[1] as num).toDouble());

List<LatLng> _ring(dynamic ring) => (ring as List<dynamic>).map(_point).toList();

class Place {
  Place({
    required this.id,
    required this.name,
    required this.category,
    required this.description,
    required this.aliases,
    required this.point,
  });

  factory Place.fromJson(Map<String, dynamic> j) => Place(
        id: j['id'] as String,
        name: j['name'] as String,
        category: (j['category'] as String?) ?? 'other',
        description: (j['description'] as String?) ?? '',
        aliases: ((j['aliases'] as List<dynamic>?) ?? const []).cast<String>(),
        point: LatLng((j['latitude'] as num).toDouble(), (j['longitude'] as num).toDouble()),
      );

  final String id;
  final String name;
  final String category;
  final String description;
  final List<String> aliases;
  final LatLng point;

  bool matches(String query) {
    final q = query.toLowerCase();
    return [name, category, ...aliases].any((s) => s.toLowerCase().contains(q));
  }

  Uri get walkingDirections => Uri.parse(
      'https://www.google.com/maps/dir/?api=1&destination=${point.latitude},${point.longitude}&travelmode=walking');
}

class Building {
  Building(this.name, this.outline);

  final String name;
  final List<LatLng> outline;
}

class Campus {
  Campus({
    required this.id,
    required this.name,
    required this.city,
    required this.center,
    required this.zoom,
    required this.verified,
    required this.notes,
    required this.attribution,
    required this.boundary,
    required this.buildings,
    required this.places,
  });

  factory Campus.fromJson(Map<String, dynamic> j) {
    final center = j['center'] as Map<String, dynamic>;
    return Campus(
      id: j['id'] as String,
      name: j['name'] as String,
      city: (j['city'] as String?) ?? '',
      center: LatLng((center['latitude'] as num).toDouble(), (center['longitude'] as num).toDouble()),
      zoom: ((j['zoom'] as num?) ?? 16).toDouble(),
      verified: (j['verified'] as bool?) ?? false,
      notes: (j['notes'] as String?) ?? '',
      attribution: (j['attribution'] as String?) ?? '',
      boundary: ((j['boundary'] as List<dynamic>?) ?? const []).map(_ring).toList(),
      buildings: ((j['buildings'] as List<dynamic>?) ?? const [])
          .map((b) => Building((b['name'] as String?) ?? '', _ring(b['outline'])))
          .toList(),
      places: ((j['places'] as List<dynamic>?) ?? const [])
          .map((p) => Place.fromJson(p as Map<String, dynamic>))
          .toList(),
    );
  }

  final String id;
  final String name;
  final String city;
  final LatLng center;
  final double zoom;
  final bool verified;
  final String notes;
  final String attribution;
  final List<List<LatLng>> boundary;
  final List<Building> buildings;
  final List<Place> places;
}
