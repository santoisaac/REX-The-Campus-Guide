import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_dotenv/flutter_dotenv.dart';
import 'package:google_maps_flutter/google_maps_flutter.dart';
import 'package:http/http.dart' as http;

// API_BASE is read from mobile_flutter/.env. Defaults by target:
// Android emulator: http://10.0.2.2:8000
// iOS Simulator: http://localhost:8000
// Physical device: your machine LAN IP (e.g. http://192.168.x.x:8000)
late final String apiBase;

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  try {
    await dotenv.load();
  } catch (e) {
    debugPrint('No .env found, using defaults: $e');
  }
  apiBase = (dotenv.isInitialized ? dotenv.maybeGet('API_BASE') : null) ?? 'http://10.0.2.2:8000';
  runApp(const RexApp());
}

class RexApp extends StatelessWidget {
  const RexApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'REX Campus Guide',
      theme: ThemeData(colorSchemeSeed: Colors.deepPurple, useMaterial3: true),
      home: const HomePage(),
    );
  }
}

class HomePage extends StatefulWidget {
  const HomePage({super.key});

  @override
  State<HomePage> createState() => _HomePageState();
}

class _HomePageState extends State<HomePage> {
  int _tabIndex = 0;
  List<dynamic> colleges = [];
  bool loading = false;
  String? error;
  final TextEditingController _queryController = TextEditingController();
  Set<Marker> _markers = {};

  @override
  void initState() {
    super.initState();
    _load('$apiBase/api/colleges');
  }

  @override
  void dispose() {
    _queryController.dispose();
    super.dispose();
  }

  Future<void> _load(String url) async {
    setState(() {
      loading = true;
      error = null;
    });
    try {
      final res = await http.get(Uri.parse(url));
      if (res.statusCode != 200) {
        throw Exception('HTTP ${res.statusCode}');
      }
      final data = jsonDecode(res.body) as List<dynamic>;
      if (!mounted) return;
      setState(() {
        colleges = data;
        _markers = _buildMarkers(data);
      });
    } catch (e) {
      debugPrint('fetch error: $e');
      if (!mounted) return;
      setState(() => error = 'Could not reach the REX server at $apiBase');
    } finally {
      if (mounted) setState(() => loading = false);
    }
  }

  Set<Marker> _buildMarkers(List<dynamic> items) {
    final markers = <Marker>{};
    for (final c in items) {
      final lat = (c['latitude'] ?? 0).toDouble();
      final lon = (c['longitude'] ?? 0).toDouble();
      if (lat == 0 && lon == 0) continue;
      markers.add(Marker(
        markerId: MarkerId(c['id'].toString()),
        position: LatLng(lat, lon),
        infoWindow: InfoWindow(title: c['name'], snippet: c['website']),
      ));
    }
    return markers;
  }

  void doSearch() {
    final query = _queryController.text.trim();
    final url = query.isEmpty
        ? '$apiBase/api/colleges'
        : '$apiBase/api/search?q=${Uri.encodeQueryComponent(query)}';
    _load(url);
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('REX Campus Guide')),
      body: _tabIndex == 0 ? _buildListView() : _buildMapView(),
      bottomNavigationBar: BottomNavigationBar(
        currentIndex: _tabIndex,
        onTap: (i) => setState(() => _tabIndex = i),
        items: const [
          BottomNavigationBarItem(icon: Icon(Icons.list), label: 'List'),
          BottomNavigationBarItem(icon: Icon(Icons.map), label: 'Map'),
        ],
      ),
    );
  }

  Widget _buildListView() {
    return Padding(
      padding: const EdgeInsets.all(12.0),
      child: Column(
        children: [
          Row(
            children: [
              Expanded(
                child: TextField(
                  controller: _queryController,
                  decoration: const InputDecoration(hintText: 'Search colleges'),
                  textInputAction: TextInputAction.search,
                  onSubmitted: (_) => doSearch(),
                ),
              ),
              const SizedBox(width: 8),
              ElevatedButton(onPressed: doSearch, child: const Text('Search')),
            ],
          ),
          const SizedBox(height: 12),
          if (loading) const LinearProgressIndicator(),
          if (error != null)
            Padding(
              padding: const EdgeInsets.symmetric(vertical: 8),
              child: Text(error!, style: TextStyle(color: Theme.of(context).colorScheme.error)),
            ),
          if (!loading && error == null && colleges.isEmpty)
            const Padding(
              padding: EdgeInsets.all(16),
              child: Text('No colleges found.'),
            ),
          Expanded(
            child: RefreshIndicator(
              onRefresh: () => _load('$apiBase/api/colleges'),
              child: ListView.builder(
                itemCount: colleges.length,
                itemBuilder: (context, index) {
                  final c = colleges[index];
                  return ListTile(
                    title: Text(c['name'] ?? 'Unnamed'),
                    subtitle: Text('${c['website'] ?? ''} • ${c['phone'] ?? ''}'),
                    trailing: c['distance_km'] != null ? Text('${c['distance_km']} km') : null,
                  );
                },
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildMapView() {
    const bangalore = CameraPosition(target: LatLng(12.97, 77.59), zoom: 11);
    return GoogleMap(
      initialCameraPosition: bangalore,
      markers: _markers,
      myLocationEnabled: false,
    );
  }
}
