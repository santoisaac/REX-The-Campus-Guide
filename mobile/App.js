import React, { useEffect, useState } from 'react';
import { SafeAreaView, View, Text, FlatList, TextInput, Button, StyleSheet, ActivityIndicator } from 'react-native';
import { StatusBar } from 'expo-status-bar';

// Change this to your machine IP if testing on a physical device
const API_BASE = 'http://10.0.2.2:8000'; // Android emulator default

export default function App() {
  const [colleges, setColleges] = useState([]);
  const [q, setQ] = useState('');
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetchColleges();
  }, []);

  async function fetchColleges() {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/api/colleges`);
      const data = await res.json();
      setColleges(data);
    } catch (e) {
      console.warn('fetch error', e);
    } finally {
      setLoading(false);
    }
  }

  async function doSearch() {
    setLoading(true);
    try {
      const url = q ? `${API_BASE}/api/search?q=${encodeURIComponent(q)}` : `${API_BASE}/api/colleges`;
      const res = await fetch(url);
      const data = await res.json();
      setColleges(data);
    } catch (e) {
      console.warn(e);
    } finally {
      setLoading(false);
    }
  }

  return (
    <SafeAreaView style={styles.container}>
      <Text style={styles.title}>Rex Campus Guide</Text>

      <View style={styles.searchRow}>
        <TextInput
          value={q}
          onChangeText={setQ}
          placeholder="Search colleges"
          style={styles.input}
        />
        <Button title="Search" onPress={doSearch} />
      </View>

      {loading && <ActivityIndicator size="large" />}

      <FlatList
        data={colleges}
        keyExtractor={(item) => String(item.id)}
        renderItem={({ item }) => (
          <View style={styles.card}>
            <Text style={styles.name}>{item.name}</Text>
            {item.distance_km !== undefined && <Text style={styles.meta}>{item.distance_km} km</Text>}
            <Text style={styles.meta}>{item.website} • {item.phone}</Text>
          </View>
        )}
      />

      <StatusBar style="auto" />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, padding: 16, backgroundColor: '#fff' },
  title: { fontSize: 22, fontWeight: '600', marginBottom: 12 },
  searchRow: { flexDirection: 'row', marginBottom: 12 },
  input: { flex: 1, borderWidth: 1, borderColor: '#ddd', padding: 8, marginRight: 8, borderRadius: 6 },
  card: { padding: 12, borderBottomWidth: 1, borderBottomColor: '#eee' },
  name: { fontSize: 16, fontWeight: '600' },
  meta: { fontSize: 12, color: '#666' }
});
