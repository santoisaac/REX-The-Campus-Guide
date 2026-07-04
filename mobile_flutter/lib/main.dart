import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'dart:convert';

// Update this base URL depending on emulator/device:
// Android emulator: use 10.0.2.2
// iOS Simulator: use localhost
// Physical device: use your machine LAN IP (e.g. http://192.168.x.x:8000)
const String API_BASE = 'http://10.0.2.2:8000';

void main() {
  runApp(const RexApp());
}

class RexApp extends StatelessWidget {
  const RexApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'REX Campus Guide',
      theme: ThemeData(primarySwatch: Colors.blue),
      home: const CollegeListPage(),
    import 'package:flutter/material.dart';
    import 'package:http/http.dart' as http;
    import 'dart:convert';
    import 'package:flutter_dotenv/flutter_dotenv.dart';
    import 'package:google_maps_flutter/google_maps_flutter.dart';

    // Update this base URL depending on emulator/device:
    // Android emulator: use 10.0.2.2
    // iOS Simulator: use localhost
    // Physical device: use your machine LAN IP (e.g. http://192.168.x.x:8000)
    late final String API_BASE;

    Future<void> main() async {
      WidgetsFlutterBinding.ensureInitialized();
      await dotenv.load();
      API_BASE = dotenv.env['API_BASE'] ?? 'http://10.0.2.2:8000';
      runApp(const RexApp());
    }

    class RexApp extends StatelessWidget {
      const RexApp({super.key});

      @override
      Widget build(BuildContext context) {
        return MaterialApp(
          title: 'REX Campus Guide',
          theme: ThemeData(primarySwatch: Colors.blue),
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
      String query = '';
      GoogleMapController? _mapController;
      Set<Marker> _markers = {};

      @override
      void initState() {
        super.initState();
        fetchColleges();
      }

      Future<void> fetchColleges() async {
        setState(() {
          loading = true;
        });
        try {
          final res = await http.get(Uri.parse('$API_BASE/api/colleges'));
          final data = jsonDecode(res.body);
          setState(() {
            colleges = data;
            _setupMarkers();
          });
        } catch (e) {
          debugPrint('fetch error $e');
        } finally {
          setState(() {
            loading = false;
          });
        }
      }

      void _setupMarkers() {
        final markers = <Marker>{};
        for (var c in colleges) {
          final lat = (c['latitude'] ?? 0).toDouble();
          final lon = (c['longitude'] ?? 0).toDouble();
          if (lat == 0 && lon == 0) continue;
          markers.add(Marker(
            markerId: MarkerId(c['id'].toString()),
            position: LatLng(lat, lon),
            infoWindow: InfoWindow(title: c['name']),
          ));
        }
        setState(() {
          _markers = markers;
        });
      }

      Future<void> doSearch() async {
        setState(() {
          loading = true;
        });
        try {
          final url = query.trim().isEmpty ? '$API_BASE/api/colleges' : '$API_BASE/api/search?q=${Uri.encodeQueryComponent(query)}';
          final res = await http.get(Uri.parse(url));
          final data = jsonDecode(res.body);
          setState(() {
            colleges = data;
            _setupMarkers();
          });
        } catch (e) {
          debugPrint('search error: $e');
        } finally {
          setState(() {
            loading = false;
          });
        }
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
                      decoration: const InputDecoration(hintText: 'Search colleges'),
                      onChanged: (v) => query = v,
                    ),
                  ),
                  const SizedBox(width: 8),
                  ElevatedButton(onPressed: doSearch, child: const Text('Search')),
                ],
              ),
              const SizedBox(height: 12),
              if (loading) const CircularProgressIndicator(),
              Expanded(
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
            ],
          ),
        );
      }

      Widget _buildMapView() {
        final initial = _markers.isNotEmpty
            ? CameraPosition(target: _markers.first.position, zoom: 15)
            : const CameraPosition(target: LatLng(12.97, 77.59), zoom: 12);
        return GoogleMap(
          initialCameraPosition: initial,
          markers: _markers,
          onMapCreated: (c) => _mapController = c,
          myLocationEnabled: false,
        );
      }
    }
