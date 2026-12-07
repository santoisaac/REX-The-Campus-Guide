import 'package:flutter/material.dart';
import 'package:flutter_dotenv/flutter_dotenv.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';

import 'api.dart';
import 'campus_page.dart';
import 'map_common.dart';

// API_BASE is read from mobile_flutter/.env. Defaults by target:
// Android emulator: http://10.0.2.2:8000
// iOS Simulator: http://localhost:8000
// Physical device: your machine LAN IP (e.g. http://192.168.x.x:8000)
late final Api api;

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  try {
    await dotenv.load();
  } catch (e) {
    debugPrint('No .env found, using defaults: $e');
  }
  final base = (dotenv.isInitialized ? dotenv.maybeGet('API_BASE') : null) ?? 'http://10.0.2.2:8000';
  api = Api(base);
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

  @override
  void initState() {
    super.initState();
    _load(api.colleges);
  }

  @override
  void dispose() {
    _queryController.dispose();
    super.dispose();
  }

  Future<void> _load(Future<List<dynamic>> Function() request) async {
    setState(() {
      loading = true;
      error = null;
    });
    try {
      final data = await request();
      if (!mounted) return;
      setState(() => colleges = data);
    } catch (e) {
      debugPrint('fetch error: $e');
      if (!mounted) return;
      setState(() => error = 'Could not reach the REX server at ${api.base}');
    } finally {
      if (mounted) setState(() => loading = false);
    }
  }

  void doSearch() {
    final query = _queryController.text.trim();
    _load(query.isEmpty ? api.colleges : () => api.searchColleges(query));
  }

  void _openCampus(dynamic college) {
    Navigator.push(
      context,
      MaterialPageRoute<void>(
        builder: (_) => CampusPage(api: api, campusId: college['campus_id'] as String, title: college['name'] as String),
      ),
    );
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
              onRefresh: () => _load(api.colleges),
              child: ListView.builder(
                itemCount: colleges.length,
                itemBuilder: (context, index) {
                  final c = colleges[index];
                  final hasCampus = c['campus_id'] != null;
                  return ListTile(
                    title: Text(c['name'] ?? 'Unnamed'),
                    subtitle: Text([c['location'], c['website'], c['phone']]
                        .where((s) => s != null && s.toString().isNotEmpty)
                        .join(' • ')),
                    trailing: hasCampus
                        ? IconButton(
                            icon: const Icon(Icons.map_outlined),
                            tooltip: 'Campus map',
                            onPressed: () => _openCampus(c),
                          )
                        : (c['distance_km'] != null ? Text('${c['distance_km']} km') : null),
                    onTap: hasCampus ? () => _openCampus(c) : null,
                  );
                },
              ),
            ),
          ),
        ],
      ),
    );
  }

  void _showCollege(dynamic c) {
    showModalBottomSheet<void>(
      context: context,
      showDragHandle: true,
      builder: (context) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(c['name'] ?? '', style: Theme.of(context).textTheme.titleLarge),
              const SizedBox(height: 4),
              Text([c['location'], c['website'], c['phone']]
                  .where((s) => s != null && s.toString().isNotEmpty)
                  .join(' • ')),
              if (c['campus_id'] != null) ...[
                const SizedBox(height: 12),
                FilledButton.icon(
                  onPressed: () {
                    Navigator.pop(context);
                    _openCampus(c);
                  },
                  icon: const Icon(Icons.map),
                  label: const Text('Open campus map'),
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildMapView() {
    final located = colleges.where((c) {
      final lat = (c['latitude'] ?? 0) as num;
      final lon = (c['longitude'] ?? 0) as num;
      return lat != 0 || lon != 0;
    }).toList();
    final points = [
      for (final c in located) LatLng((c['latitude'] as num).toDouble(), (c['longitude'] as num).toDouble()),
    ];
    return FlutterMap(
      // Rebuild when the result set changes so the camera re-fits to it.
      key: ValueKey(points.length),
      options: MapOptions(
        initialCenter: points.length == 1 ? points.first : const LatLng(12.97, 77.59),
        initialZoom: points.length == 1 ? 15 : 11,
        initialCameraFit: points.length > 1
            ? CameraFit.coordinates(coordinates: points, padding: const EdgeInsets.all(40), maxZoom: 15)
            : null,
      ),
      children: [
        osmTileLayer(),
        MarkerLayer(
          markers: [
            for (var i = 0; i < located.length; i++)
              Marker(
                point: points[i],
                width: 28,
                height: 28,
                child: GestureDetector(
                  onTap: () => _showCollege(located[i]),
                  child: Center(child: dotMarker(Theme.of(context).colorScheme.primary, size: 20)),
                ),
              ),
          ],
        ),
        osmAttribution(),
      ],
    );
  }
}
