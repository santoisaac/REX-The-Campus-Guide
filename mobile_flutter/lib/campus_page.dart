import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:geolocator/geolocator.dart';
import 'package:latlong2/latlong.dart';
import 'package:url_launcher/url_launcher.dart';

import 'api.dart';
import 'map_common.dart';

class CampusPage extends StatefulWidget {
  const CampusPage({super.key, required this.api, required this.campusId, required this.title});

  final Api api;
  final String campusId;
  final String title;

  @override
  State<CampusPage> createState() => _CampusPageState();
}

class _CampusPageState extends State<CampusPage> {
  final MapController _mapController = MapController();
  final TextEditingController _searchController = TextEditingController();

  Campus? _campus;
  String? _error;
  String _query = '';
  String? _category;
  Place? _selected;
  LatLng? _userPosition;
  StreamSubscription<Position>? _positionSub;

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _positionSub?.cancel();
    _searchController.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    setState(() => _error = null);
    try {
      final campus = await widget.api.campus(widget.campusId);
      if (mounted) setState(() => _campus = campus);
    } catch (e) {
      debugPrint('campus load error: $e');
      if (mounted) setState(() => _error = 'Could not load the campus map.');
    }
  }

  List<Place> get _visiblePlaces {
    final places = _campus?.places ?? const <Place>[];
    return places
        .where((p) => (_category == null || p.category == _category) && (_query.isEmpty || p.matches(_query)))
        .toList();
  }

  void _select(Place place) {
    setState(() => _selected = place);
    final zoom = _mapController.camera.zoom < 18 ? 18.0 : _mapController.camera.zoom;
    _mapController.move(place.point, zoom);
  }

  void _showMessage(String text) {
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(text)));
  }

  Future<void> _toggleTracking() async {
    if (_positionSub != null) {
      await _positionSub!.cancel();
      setState(() {
        _positionSub = null;
        _userPosition = null;
      });
      return;
    }
    if (!await Geolocator.isLocationServiceEnabled()) {
      _showMessage('Turn on location services to see where you are.');
      return;
    }
    var permission = await Geolocator.checkPermission();
    if (permission == LocationPermission.denied) {
      permission = await Geolocator.requestPermission();
    }
    if (permission == LocationPermission.denied || permission == LocationPermission.deniedForever) {
      _showMessage('Location permission was denied.');
      return;
    }
    var first = true;
    final sub = Geolocator.getPositionStream(
      locationSettings: const LocationSettings(accuracy: LocationAccuracy.high, distanceFilter: 3),
    ).listen(
      (pos) {
        if (!mounted) return;
        final point = LatLng(pos.latitude, pos.longitude);
        setState(() => _userPosition = point);
        if (first) {
          first = false;
          _mapController.move(point, _mapController.camera.zoom);
        }
      },
      onError: (Object e) => _showMessage('Could not get your location.'),
    );
    setState(() => _positionSub = sub);
  }

  Future<void> _walkTo(Place place) async {
    final ok = await launchUrl(place.walkingDirections, mode: LaunchMode.externalApplication);
    if (!ok && mounted) _showMessage('Could not open Google Maps.');
  }

  void _showPlaceList() {
    final places = _visiblePlaces;
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      builder: (context) => DraggableScrollableSheet(
        expand: false,
        initialChildSize: 0.6,
        maxChildSize: 0.9,
        builder: (context, scrollController) => places.isEmpty
            ? const Center(child: Text('No places match.'))
            : ListView.builder(
                controller: scrollController,
                itemCount: places.length,
                itemBuilder: (context, i) {
                  final p = places[i];
                  return ListTile(
                    leading: dotMarker(categoryColor(p.category)),
                    title: Text(p.name),
                    subtitle: Text([p.category, ...p.aliases].join(' · ')),
                    onTap: () {
                      Navigator.pop(context);
                      _select(p);
                    },
                  );
                },
              ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final campus = _campus;
    return Scaffold(
      appBar: AppBar(
        title: Text(campus?.name ?? widget.title, overflow: TextOverflow.ellipsis),
        actions: [
          if (campus != null) ...[
            IconButton(
              icon: Icon(_positionSub == null ? Icons.my_location : Icons.location_disabled),
              tooltip: _positionSub == null ? 'Show my location' : 'Hide my location',
              onPressed: _toggleTracking,
            ),
            IconButton(icon: const Icon(Icons.list), tooltip: 'All places', onPressed: _showPlaceList),
          ],
        ],
      ),
      body: _error != null
          ? Center(
              child: Column(mainAxisSize: MainAxisSize.min, children: [
                Text(_error!),
                const SizedBox(height: 8),
                ElevatedButton(onPressed: _load, child: const Text('Retry')),
              ]),
            )
          : campus == null
              ? const Center(child: CircularProgressIndicator())
              : _buildBody(context, campus),
    );
  }

  Widget _buildBody(BuildContext context, Campus campus) {
    final places = _visiblePlaces;
    final categories = campus.places.map((p) => p.category).toSet().toList()..sort();
    final boundaryPoints = campus.boundary.expand((r) => r).toList();

    return Column(
      children: [
        if (!campus.verified)
          Container(
            width: double.infinity,
            color: const Color(0xFFFFFBEB),
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
            child: Text(
              '⚠️ This campus map hasn\'t been verified yet. ${campus.notes}',
              style: const TextStyle(color: Color(0xFF92400E), fontSize: 13),
            ),
          ),
        Padding(
          padding: const EdgeInsets.fromLTRB(12, 8, 12, 0),
          child: TextField(
            controller: _searchController,
            decoration: InputDecoration(
              hintText: 'Find a building, hostel, canteen…',
              prefixIcon: const Icon(Icons.search),
              isDense: true,
              border: const OutlineInputBorder(),
              suffixIcon: _query.isEmpty
                  ? null
                  : IconButton(
                      icon: const Icon(Icons.clear),
                      onPressed: () {
                        _searchController.clear();
                        setState(() => _query = '');
                      },
                    ),
            ),
            textInputAction: TextInputAction.search,
            onChanged: (v) => setState(() => _query = v.trim()),
            onSubmitted: (_) {
              if (places.isNotEmpty) _select(places.first);
            },
          ),
        ),
        SizedBox(
          height: 48,
          child: ListView(
            scrollDirection: Axis.horizontal,
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
            children: [
              for (final c in categories)
                Padding(
                  padding: const EdgeInsets.only(right: 6),
                  child: FilterChip(
                    label: Text(c),
                    selected: _category == c,
                    avatar: CircleAvatar(backgroundColor: categoryColor(c), radius: 6),
                    onSelected: (on) => setState(() => _category = on ? c : null),
                  ),
                ),
            ],
          ),
        ),
        Expanded(
          child: FlutterMap(
            mapController: _mapController,
            options: MapOptions(
              initialCenter: campus.center,
              initialZoom: campus.zoom,
              initialCameraFit: boundaryPoints.length > 2
                  ? CameraFit.coordinates(coordinates: boundaryPoints, padding: const EdgeInsets.all(16))
                  : null,
              maxZoom: 19,
              onTap: (_, __) => setState(() => _selected = null),
            ),
            children: [
              osmTileLayer(),
              PolygonLayer(
                polygons: [
                  for (final b in campus.buildings)
                    Polygon(
                      points: b.outline,
                      color: const Color(0x59A8A29E),
                      borderColor: const Color(0xFF78716C),
                      borderStrokeWidth: 1,
                    ),
                  for (final ring in campus.boundary)
                    Polygon(points: ring, borderColor: const Color(0xFF6D28D9), borderStrokeWidth: 2),
                ],
              ),
              MarkerLayer(
                markers: [
                  for (final p in places)
                    Marker(
                      point: p.point,
                      width: 28,
                      height: 28,
                      child: GestureDetector(
                        onTap: () => _select(p),
                        child: Center(
                          child: dotMarker(
                            categoryColor(p.category),
                            size: _selected?.id == p.id ? 26 : 18,
                            selected: _selected?.id == p.id,
                          ),
                        ),
                      ),
                    ),
                  if (_userPosition != null)
                    Marker(
                      point: _userPosition!,
                      width: 24,
                      height: 24,
                      child: dotMarker(const Color(0xFF2563EB), size: 20),
                    ),
                ],
              ),
              osmAttribution(),
            ],
          ),
        ),
        if (_selected != null) _PlaceCard(place: _selected!, onWalk: () => _walkTo(_selected!)),
      ],
    );
  }
}

class _PlaceCard extends StatelessWidget {
  const _PlaceCard({required this.place, required this.onWalk});

  final Place place;
  final VoidCallback onWalk;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Material(
      elevation: 8,
      child: SafeArea(
        top: false,
        child: Padding(
          padding: const EdgeInsets.fromLTRB(16, 12, 16, 12),
          child: Row(
            children: [
              dotMarker(categoryColor(place.category)),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Text(place.name, style: theme.textTheme.titleMedium),
                    Text(
                      [place.category, ...place.aliases].join(' · '),
                      style: theme.textTheme.bodySmall,
                    ),
                    if (place.description.isNotEmpty) Text(place.description, style: theme.textTheme.bodyMedium),
                  ],
                ),
              ),
              const SizedBox(width: 8),
              FilledButton.icon(
                onPressed: onWalk,
                icon: const Icon(Icons.directions_walk),
                label: const Text('Walk'),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
