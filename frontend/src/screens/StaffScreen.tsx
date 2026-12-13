
import React, { useEffect, useState } from "react";
import {
  View,
  Text,
  TextInput,
  FlatList,
  StyleSheet,
} from "react-native";

import { api } from "../api";
import PrimaryButton from "../components/PrimaryButton";

export default function StaffScreen() {
  const [pickups, setPickups] = useState<any[]>([]);
  const [staffId, setStaffId] = useState("STAFF-001");
  const [orderCode, setOrderCode] = useState("");
  const [barcodes, setBarcodes] = useState("");
  const [message, setMessage] = useState("");
  const [exchangeQr, setExchangeQr] = useState("");
  const [exchangeId, setExchangeId] = useState("");

  async function loadPickups() {
    try {
      const response: any = await api.activePickups();

      setPickups(
        response.data || response || []
      );
    } catch (err: any) {
      setMessage(err.message);
    }
  }

  useEffect(() => {
    loadPickups();
  }, []);

  async function scanItems() {
    try {
      const items = barcodes
        .split(",")
        .map((value) => value.trim())
        .filter(Boolean)
        .map((barcode) => ({ barcode }));

      const response: any = await api.scanPickup(
        orderCode,
        {
          staff_id: staffId,
          items,
        }
      );

      const data = response.data || response;

      setMessage(data.message || "Scan completed.");
    } catch (err: any) {
      setMessage(err.message);
    }
  }

  async function scanExchange() {
    try {
      const result: any = await api.scanExchange({ qr_token: exchangeQr, staff_id: staffId });
      setExchangeId(String(result.id));
      setMessage(`Exchange ${result.exchange_code} scanned. Complete item inspection.`);
    } catch (err: any) { setMessage(err.message); }
  }

  async function inspectExchange() {
    try {
      const result: any = await api.inspectExchange(Number(exchangeId), {
        staff_id: staffId, accepted: true, inspection_notes: "Item inspected by staff",
      });
      setMessage(`Exchange inspection: ${result.status}`);
    } catch (err: any) { setMessage(err.message); }
  }

  async function completeExchange() {
    try {
      const result: any = await api.completeExchange(Number(exchangeId), {
        staff_id: staffId, confirmed: true,
      });
      setMessage(`Exchange completed: ${result.exchange_code}`);
    } catch (err: any) { setMessage(err.message); }
  }

  async function completeHandoff() {
    try {
      const response: any = await api.completePickup(
        orderCode,
        {
          staff_id: staffId,
          customer_confirmed: true,
          staff_confirmed_physical_handoff: true,
        }
      );

      setMessage(
        response.message || "Handoff completed."
      );

      await loadPickups();
    } catch (err: any) {
      setMessage(err.message);
    }
  }

  return (
    <View style={styles.container}>
      <Text style={styles.heading}>
        Store Staff Dashboard
      </Text>

      <PrimaryButton
        title="Refresh Active Arrivals"
        onPress={loadPickups}
      />

      <FlatList
        data={pickups}
        keyExtractor={(item) => String(item.id)}
        renderItem={({ item }) => (
          <View style={styles.card}>
            <Text style={styles.order}>
              {item.order_code}
            </Text>

            <Text>Bay: {item.parking_bay}</Text>
            <Text>Status: {item.status}</Text>
          </View>
        )}
      />

      <TextInput
        style={styles.input}
        placeholder="Staff ID"
        value={staffId}
        onChangeText={setStaffId}
      />

      <TextInput
        style={styles.input}
        placeholder="Order code"
        value={orderCode}
        onChangeText={setOrderCode}
      />

      <TextInput
        style={styles.input}
        placeholder="Scanned barcodes, separated by commas"
        value={barcodes}
        onChangeText={setBarcodes}
      />

      <PrimaryButton
        title="Verify Scanned Items"
        onPress={scanItems}
      />

      <PrimaryButton
        title="Confirm Physical Handoff"
        onPress={completeHandoff}
      />

      <Text style={styles.order}>Exchange processing</Text>
      <TextInput
        style={styles.input}
        placeholder="Exchange QR token"
        value={exchangeQr}
        onChangeText={setExchangeQr}
        autoCapitalize="none"
      />
      <PrimaryButton title="Scan Exchange QR" onPress={scanExchange} />
      {!!exchangeId && <Text>Exchange ID: {exchangeId}</Text>}
      <PrimaryButton title="Accept Inspected Item" onPress={inspectExchange} />
      <PrimaryButton title="Complete Exchange" onPress={completeExchange} />

      <Text>{message}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    padding: 20,
    backgroundColor: "#f8fafc",
  },
  heading: {
    fontSize: 24,
    fontWeight: "bold",
    marginBottom: 15,
  },
  card: {
    padding: 15,
    backgroundColor: "white",
    marginVertical: 5,
    borderRadius: 8,
  },
  order: {
    fontWeight: "bold",
  },
  input: {
    padding: 13,
    borderWidth: 1,
    borderColor: "#cbd5e1",
    borderRadius: 8,
    backgroundColor: "white",
    marginVertical: 6,
  },
});
