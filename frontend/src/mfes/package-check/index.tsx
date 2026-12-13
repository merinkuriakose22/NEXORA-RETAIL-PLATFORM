
import React, { useState } from "react";
import {
  View, Text, TextInput, Pressable, ScrollView,
  Image, ActivityIndicator, StyleSheet, Platform,
} from "react-native";
import * as ImagePicker from "expo-image-picker";
import { api } from "../../api";

type Unit = {
  key: string;
  orderLineId: number;
  unitIndex: number;
  sku: string;
  expectedBarcode: string;
  scannedBarcode: string;
  status: string;
  photoFilename: string;
  photoUri: string;
};

type PhotoFile = {
  uri: string;
  file?: File;
  fileName?: string | null;
  mimeType?: string | null;
};

export default function PackageCheckMFE() {
  const [orderCode, setOrderCode] = useState("DEMO-PACK-001");
  const [staffName, setStaffName] = useState("Demo Staff");
  const [units, setUnits] = useState<Unit[]>([]);
  const [barcodes, setBarcodes] = useState<Record<string, string>>({});
  const [photos, setPhotos] = useState<Record<string, PhotoFile>>({});
  const [loading, setLoading] = useState(false);
  const [busyUnit, setBusyUnit] = useState<string | null>(null);
  const [approving, setApproving] = useState(false);
  const [loaded, setLoaded] = useState(false);
  const [approved, setApproved] = useState(false);
  const [allVerified, setAllVerified] = useState(false);
  const [message, setMessage] = useState("");
  const [messageType, setMessageType] = useState<"success" | "error" | "info">("info");

  const verifiedCount = units.filter(
    u => u.status === "verified" && !!u.photoFilename
  ).length;

  const canApprove =
    loaded &&
    units.length > 0 &&
    allVerified &&
    verifiedCount === units.length &&
    !approved;

  function notify(text: string, type: "success" | "error" | "info" = "info") {
    setMessage(text);
    setMessageType(type);
  }

  function updateUnit(key: string, changes: Partial<Unit>) {
    setUnits(old =>
      old.map(u => u.key === key ? { ...u, ...changes } : u)
    );
  }

  function normalizeOrder(response: any) {
    const items: any[] = response.items ?? response.lines ?? [];
    const result: Unit[] = [];

    for (const item of items) {
      const lineId = Number(item.order_line_id ?? item.id);
      const quantity = Number(item.quantity ?? 0);
      const sku = String(item.sku ?? item.expected_sku ?? "");
      const barcode = String(item.barcode ?? item.expected_barcode ?? "");

      if (!lineId || quantity < 1) continue;

      for (let index = 1; index <= quantity; index++) {
        const saved = (item.units ?? []).find(
          (u: any) => Number(u.unit_index) === index
        );

        const photoUrl = saved?.photo_url ?? "";
        const filename = saved?.photo_filename ?? "";

        result.push({
          key: `${lineId}-${index}`,
          orderLineId: lineId,
          unitIndex: index,
          sku,
          expectedBarcode: barcode,
          scannedBarcode: saved?.scanned_barcode ?? "",
          status: saved?.status ?? "pending",
          photoFilename: filename || (photoUrl ? "saved" : ""),
          photoUri: photoUrl
            ? photoUrl.startsWith("http")
              ? photoUrl
              : `http://127.0.0.1:8000${photoUrl}`
            : filename
              ? api.prepackEvidence(filename)
              : "",
        });
      }
    }

    return {
      units: result,
      allVerified: response.all_verified === true,
      approved: response.approved === true,
    };
  }

  async function loadOrder() {
    if (!orderCode.trim()) {
      notify("Enter an order code.", "error");
      return;
    }

    setLoading(true);
    setLoaded(false);
    setUnits([]);
    setPhotos({});
    setBarcodes({});
    setApproved(false);
    setAllVerified(false);
    notify("Loading order...", "info");

    try {
      const response: any = await api.prepackOrder(orderCode.trim());
      const normalized = normalizeOrder(response);

      if (!normalized.units.length) {
        throw new Error("No order units were returned by the backend.");
      }

      setUnits(normalized.units);

      const values: Record<string, string> = {};
      normalized.units.forEach(u => {
        values[u.key] = u.scannedBarcode;
      });

      setBarcodes(values);
      setAllVerified(normalized.allVerified);
      setApproved(normalized.approved);
      setLoaded(true);

      notify(
        `Loaded ${response.order_code}: ${normalized.units.length} individual units.`,
        "success"
      );
    } catch (e: any) {
      notify(e.message || "Unable to load order.", "error");
    } finally {
      setLoading(false);
    }
  }

  async function refreshOrder() {
    const response: any = await api.prepackOrder(orderCode.trim());
    const normalized = normalizeOrder(response);

    setUnits(normalized.units);
    setAllVerified(normalized.allVerified);
    setApproved(normalized.approved);
  }

  async function capturePhoto(unit: Unit) {
    try {
      if (Platform.OS === "web") {
        const input = document.createElement("input");
        input.type = "file";
        input.accept = "image/*";
        input.setAttribute("capture", "environment");

        input.onchange = () => {
          const file = input.files?.[0];
          if (!file) return;

          const uri = URL.createObjectURL(file);

          setPhotos(old => ({
            ...old,
            [unit.key]: {
              uri,
              file,
              fileName: file.name,
              mimeType: file.type || "image/jpeg",
            },
          }));

          updateUnit(unit.key, {
            photoUri: uri,
            photoFilename: "",
            status: "pending",
          });

          setAllVerified(false);
          notify(`Photo selected for ${unit.sku}, unit ${unit.unitIndex}.`, "success");
        };

        input.click();
        return;
      }

      const permission =
        await ImagePicker.requestCameraPermissionsAsync();

      if (!permission.granted) {
        notify("Camera permission denied.", "error");
        return;
      }

      const result = await ImagePicker.launchCameraAsync({
        mediaTypes: ["images"],
        quality: 0.75,
        allowsEditing: false,
      });

      if (result.canceled || !result.assets?.length) return;

      const asset = result.assets[0];

      setPhotos(old => ({
        ...old,
        [unit.key]: {
          uri: asset.uri,
          fileName: asset.fileName,
          mimeType: asset.mimeType,
        },
      }));

      updateUnit(unit.key, {
        photoUri: asset.uri,
        photoFilename: "",
        status: "pending",
      });

      setAllVerified(false);
      notify(`Photo captured for ${unit.sku}, unit ${unit.unitIndex}.`, "success");
    } catch (e: any) {
      notify(e.message || "Photo capture failed.", "error");
    }
  }

  async function verifyUnit(unit: Unit) {
    const barcode = (barcodes[unit.key] ?? "").trim();
    const photo = photos[unit.key];

    if (!barcode) {
      notify("Enter or scan the barcode first.", "error");
      return;
    }

    if (!photo) {
      notify("Capture or select an individual item photo first.", "error");
      return;
    }

    setBusyUnit(unit.key);
    notify("Submitting item verification...", "info");

    try {
      const form = new FormData();

      form.append("order_line_id", String(unit.orderLineId));
      form.append("unit_index", String(unit.unitIndex));
      form.append("scanned_barcode", barcode);

      if (Platform.OS === "web") {
        if (photo.file) {
          form.append("photo", photo.file, photo.file.name);
        } else {
          const blob = await fetch(photo.uri).then(r => r.blob());
          form.append(
            "photo",
            blob,
            `item-${unit.orderLineId}-${unit.unitIndex}.jpg`
          );
        }
      } else {
        form.append("photo", {
          uri: photo.uri,
          name: photo.fileName ||
            `item-${unit.orderLineId}-${unit.unitIndex}.jpg`,
          type: photo.mimeType || "image/jpeg",
        } as any);
      }

      const result: any = await api.verifyPrepackUnit(
        orderCode.trim(),
        form
      );

      await refreshOrder();

      if (result.status === "mismatch") {
        notify("BARCODE MISMATCH. This unit has failed verification.", "error");
        return;
      }

      notify(
        result.message || "Item verification completed. Backend status refreshed.",
        "success"
      );
    } catch (e: any) {
      notify(e.message || "Verification failed.", "error");
    } finally {
      setBusyUnit(null);
    }
  }

  async function approvePacking() {
    if (!canApprove) {
      notify(
        "Approval blocked. Every unit must be verified with saved photo evidence.",
        "error"
      );
      return;
    }

    if (!staffName.trim()) {
      notify("Enter the approving staff member's name.", "error");
      return;
    }

    setApproving(true);

    try {
      const result: any = await api.approvePrepack(
        orderCode.trim(),
        staffName.trim()
      );

      await refreshOrder();
      notify(result.message || "Packing approved successfully.", "success");
    } catch (e: any) {
      notify(e.message || "Approval failed.", "error");
      await refreshOrder().catch(() => {});
    } finally {
      setApproving(false);
    }
  }

  return (
    <ScrollView contentContainerStyle={styles.page}>
      <Text style={styles.eyebrow}>NEXORA / QUALITY CONTROL</Text>
      <Text style={styles.title}>Pre-Pack Verification</Text>
      <Text style={styles.subtitle}>
        Verify every ordered unit before packing approval.
      </Text>

      <View style={styles.card}>
        <Text style={styles.label}>ORDER CODE</Text>
        <TextInput
          value={orderCode}
          onChangeText={setOrderCode}
          style={styles.input}
          placeholder="DEMO-PACK-001"
          autoCapitalize="characters"
        />
        <Pressable
          style={[styles.button, loading && styles.disabled]}
          onPress={loadOrder}
          disabled={loading}
        >
          {loading
            ? <ActivityIndicator color="white" />
            : <Text style={styles.buttonText}>Load Order</Text>}
        </Pressable>
      </View>

      {!!message && (
        <View style={[
          styles.message,
          messageType === "success" ? styles.messageSuccess :
          messageType === "error" ? styles.messageError : styles.messageInfo
        ]}>
          <Text style={styles.messageText}>{message}</Text>
        </View>
      )}

      {loaded && (
        <>
          <View style={styles.card}>
            <Text style={styles.label}>VERIFICATION PROGRESS</Text>
            <Text style={styles.progressNumber}>
              {verifiedCount} / {units.length}
            </Text>
            <Text style={styles.muted}>Units verified with saved photo evidence</Text>
            <View style={styles.track}>
              <View style={[
                styles.progress,
                { width: `${units.length ? verifiedCount / units.length * 100 : 0}%` }
              ]} />
            </View>
            <Text style={styles.orderStatus}>
              {approved ? "PACKING APPROVED" :
                allVerified ? "ALL UNITS VERIFIED" : "VERIFICATION IN PROGRESS"}
            </Text>
          </View>

          <Text style={styles.section}>Individual items</Text>

          {units.map(unit => {
            const photo = photos[unit.key];
            const verified = unit.status === "verified";
            const mismatch = unit.status === "mismatch";

            return (
              <View key={unit.key} style={styles.card}>
                <View style={styles.row}>
                  <View style={{ flex: 1 }}>
                    <Text style={styles.sku}>{unit.sku}</Text>
                    <Text style={styles.muted}>
                      Line {unit.orderLineId} · Unit {unit.unitIndex}
                    </Text>
                    <Text style={styles.muted}>
                      Expected barcode: {unit.expectedBarcode}
                    </Text>
                  </View>
                  <Text style={[
                    styles.status,
                    verified ? styles.good :
                    mismatch ? styles.bad : styles.waiting
                  ]}>
                    {unit.status.toUpperCase()}
                  </Text>
                </View>

                <Text style={styles.label}>SCANNED BARCODE</Text>
                <TextInput
                  value={barcodes[unit.key] ?? ""}
                  onChangeText={value => {
                    setBarcodes(old => ({ ...old, [unit.key]: value }));
                    if (verified || mismatch) {
                      updateUnit(unit.key, { status: "pending" });
                      setAllVerified(false);
                    }
                  }}
                  style={styles.input}
                  placeholder="Scan or type barcode"
                  autoCapitalize="none"
                  editable={!approved}
                />

                <Pressable
                  style={styles.outlineButton}
                  onPress={() => capturePhoto(unit)}
                  disabled={approved}
                >
                  <Text style={styles.outlineText}>
                    {photo ? "Retake Item Photo" : "Capture / Upload Item Photo"}
                  </Text>
                </Pressable>

                {photo?.uri || unit.photoUri ? (
                  <Image
                    source={{ uri: photo?.uri || unit.photoUri }}
                    style={styles.photo}
                    resizeMode="cover"
                  />
                ) : (
                  <View style={styles.photoEmpty}>
                    <Text style={styles.muted}>No item photo uploaded</Text>
                  </View>
                )}

                <Pressable
                  style={[
                    styles.button,
                    (busyUnit !== null || approved) && styles.disabled
                  ]}
                  onPress={() => verifyUnit(unit)}
                  disabled={busyUnit !== null || approved}
                >
                  {busyUnit === unit.key
                    ? <ActivityIndicator color="white" />
                    : <Text style={styles.buttonText}>Verify This Unit</Text>}
                </Pressable>
              </View>
            );
          })}

          <View style={styles.card}>
            <Text style={styles.section}>Packing approval</Text>
            <Text style={styles.muted}>
              Every ordered unit must pass barcode verification and have a saved photo.
            </Text>

            <Text style={styles.label}>STAFF NAME</Text>
            <TextInput
              value={staffName}
              onChangeText={setStaffName}
              style={styles.input}
              placeholder="Staff name"
              editable={!approved}
            />

            <Pressable
              style={[
                styles.approveButton,
                (!canApprove || approving) && styles.disabled
              ]}
              onPress={approvePacking}
              disabled={!canApprove || approving}
            >
              {approving
                ? <ActivityIndicator color="white" />
                : <Text style={styles.buttonText}>
                    {approved ? "PACKING APPROVED" : "APPROVE PACKING"}
                  </Text>}
            </Pressable>

            {!canApprove && !approved && (
              <Text style={styles.locked}>
                Approval locked until all units are verified.
              </Text>
            )}

            {approved && (
              <Text style={styles.success}>
                Backend has recorded packing approval.
              </Text>
            )}
          </View>
        </>
      )}

      <Text style={styles.footer}>
        Barcode matching determines verification. Photos are supporting evidence,
        not independent proof of item identity.
      </Text>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  page: { padding: 20, paddingBottom: 50, backgroundColor: "#f3f6fa" },
  eyebrow: { color: "#0f766e", fontSize: 11, fontWeight: "900", letterSpacing: 1.5 },
  title: { color: "#10243b", fontSize: 28, fontWeight: "900", marginTop: 8 },
  subtitle: { color: "#64748b", marginTop: 8, marginBottom: 20, lineHeight: 21 },
  card: { backgroundColor: "white", borderRadius: 15, padding: 17, marginBottom: 14, borderWidth: 1, borderColor: "#e2e8f0" },
  label: { color: "#64748b", fontSize: 10, fontWeight: "900", letterSpacing: 1, marginTop: 12, marginBottom: 7 },
  input: { backgroundColor: "#f8fafc", borderWidth: 1, borderColor: "#dbe3ed", borderRadius: 10, padding: 12, color: "#10243b" },
  button: { backgroundColor: "#0f766e", padding: 14, borderRadius: 10, alignItems: "center", marginTop: 13 },
  buttonText: { color: "white", fontWeight: "900", fontSize: 13 },
  disabled: { opacity: 0.4 },
  message: { padding: 13, borderRadius: 10, marginBottom: 14 },
  messageSuccess: { backgroundColor: "#dcfce7" },
  messageError: { backgroundColor: "#fee2e2" },
  messageInfo: { backgroundColor: "#e0f2fe" },
  messageText: { color: "#10243b", fontWeight: "700", lineHeight: 20 },
  progressNumber: { fontSize: 32, fontWeight: "900", color: "#10243b", marginTop: 6 },
  muted: { color: "#64748b", fontSize: 12, lineHeight: 19, marginTop: 5 },
  track: { height: 8, backgroundColor: "#e2e8f0", borderRadius: 8, overflow: "hidden", marginTop: 15 },
  progress: { height: 8, backgroundColor: "#0f766e" },
  orderStatus: { color: "#0f766e", fontWeight: "900", fontSize: 11, marginTop: 13 },
  section: { color: "#10243b", fontSize: 19, fontWeight: "900", marginBottom: 8 },
  row: { flexDirection: "row", alignItems: "center", justifyContent: "space-between" },
  sku: { color: "#10243b", fontWeight: "900", fontSize: 15 },
  status: { fontSize: 10, fontWeight: "900", padding: 7, overflow: "hidden", borderRadius: 20 },
  good: { backgroundColor: "#dcfce7", color: "#166534" },
  bad: { backgroundColor: "#fee2e2", color: "#b91c1c" },
  waiting: { backgroundColor: "#f1f5f9", color: "#475569" },
  outlineButton: { borderWidth: 1, borderColor: "#0f766e", borderRadius: 10, padding: 12, alignItems: "center", marginTop: 12 },
  outlineText: { color: "#0f766e", fontWeight: "900" },
  photo: { height: 190, width: "100%", borderRadius: 10, marginTop: 12, backgroundColor: "#e2e8f0" },
  photoEmpty: { height: 75, justifyContent: "center", alignItems: "center", backgroundColor: "#f1f5f9", borderRadius: 10, marginTop: 12 },
  approveButton: { backgroundColor: "#10243b", padding: 15, borderRadius: 10, alignItems: "center", marginTop: 15 },
  locked: { color: "#b45309", fontSize: 11, fontWeight: "700", marginTop: 12 },
  success: { color: "#15803d", fontWeight: "800", marginTop: 12 },
  footer: { color: "#94a3b8", fontSize: 11, lineHeight: 17, marginTop: 15 },
});
