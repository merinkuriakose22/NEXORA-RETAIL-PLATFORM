
import React, { useCallback, useEffect, useState } from "react";
import {
  ActivityIndicator,
  Alert,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from "react-native";
import { api } from "../api";

type PickupOrder = {
  id: number;
  order_code: string;
  order_status: string;
  status: string;
  store_id: number;
  store_name?: string;
  pickup_status?: string | null;
  verification_passed: boolean;
  customer_confirmed: boolean;
  items: {
    variant_id: number;
    sku: string;
    quantity: number;
  }[];
};

export default function CurbsidePickupScreen() {
  const [orders, setOrders] = useState<PickupOrder[]>([]);
  const [selectedOrder, setSelectedOrder] =
    useState<PickupOrder | null>(null);

  const [parkingBay, setParkingBay] = useState("");
  const [vehicleMake, setVehicleMake] = useState("");
  const [vehicleModel, setVehicleModel] = useState("");
  const [vehicleColour, setVehicleColour] = useState("");
  const [vehicleRegistration, setVehicleRegistration] = useState("");

  const [loading, setLoading] = useState(true);
  const [confirming, setConfirming] = useState(false);
  const [error, setError] = useState("");
  const [successMessage, setSuccessMessage] = useState("");

  const loadOrders = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const response = await api.pickupOrders();

      const rows: PickupOrder[] = Array.isArray(response?.results)
        ? response.results
        : [];

      const eligible = rows.filter(
        (order) =>
          order.order_status === "ready_for_pickup" &&
          !order.customer_confirmed
      );

      setOrders(eligible);

      setSelectedOrder((current) => {
        if (!current) return null;

        return (
          eligible.find(
            (order) => order.order_code === current.order_code
          ) || null
        );
      });
    } catch (err: any) {
      console.error("PICKUP ORDERS ERROR:", err);
      setError(err?.message || "Unable to load pickup orders.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadOrders();
  }, [loadOrders]);

  const confirmPickup = async () => {
    if (confirming) return;

    if (!selectedOrder) {
      Alert.alert("Select Order", "Please select a pickup order.");
      return;
    }

    const bay = parkingBay.trim();

    if (!bay) {
      Alert.alert(
        "Parking Bay Required",
        "Please enter your parking bay number before registering arrival."
      );
      return;
    }

    setConfirming(true);
    setError("");
    setSuccessMessage("");

    const orderCode = selectedOrder.order_code;

    try {
      // STEP 1: Register customer arrival.
      console.log("STEP 1: REGISTERING ARRIVAL", orderCode);

      await api.arrive({
        order_code: orderCode,
        parking_bay: bay,
        vehicle_make: vehicleMake.trim() || undefined,
        vehicle_model: vehicleModel.trim() || undefined,
        vehicle_colour: vehicleColour.trim() || undefined,
        vehicle_registration:
          vehicleRegistration.trim() || undefined,
      });

      console.log("ARRIVAL REGISTERED SUCCESSFULLY");

      // STEP 2: Confirm customer receipt.
      console.log("STEP 2: CONFIRMING PICKUP", orderCode);

      const response = await api.confirmPickupReceipt(orderCode);

      console.log(
        "PICKUP CONFIRMATION RESPONSE:",
        JSON.stringify(response)
      );

      if (response?.success === false) {
        throw new Error(
          response?.message || "Pickup confirmation was rejected."
        );
      }

      // STEP 3: Update the screen.
      setSuccessMessage(
        `Pickup successfully confirmed for ${orderCode}.`
      );

      setSelectedOrder(null);
      setParkingBay("");
      setVehicleMake("");
      setVehicleModel("");
      setVehicleColour("");
      setVehicleRegistration("");

      Alert.alert(
        "Pickup Confirmed",
        `Your pickup for order ${orderCode} has been confirmed.`
      );

      await loadOrders();
    } catch (err: any) {
      console.error("PICKUP WORKFLOW ERROR:", err);

      const message =
        err?.message || "Unable to complete pickup.";

      setError(message);

      Alert.alert("Pickup Failed", message);
    } finally {
      setConfirming(false);
    }
  };

  if (loading) {
    return (
      <View style={styles.center}>
        <ActivityIndicator size="large" color="#2563EB" />
        <Text style={styles.loadingText}>
          Loading pickup orders...
        </Text>
      </View>
    );
  }

  return (
    <ScrollView
      style={styles.container}
      contentContainerStyle={styles.content}
      keyboardShouldPersistTaps="handled"
    >
      <Text style={styles.heading}>Curbside Pickup</Text>

      <Text style={styles.subtitle}>
        Select your order, register your arrival, and confirm
        receipt when you collect your items.
      </Text>

      {error ? (
        <Text style={styles.error}>{error}</Text>
      ) : null}

      {successMessage ? (
        <Text style={styles.success}>{successMessage}</Text>
      ) : null}

      {orders.length === 0 ? (
        <View style={styles.emptyCard}>
          <Text style={styles.emptyTitle}>
            No Pickup Orders Available
          </Text>

          <Text style={styles.emptyText}>
            Eligible pickup orders will appear here.
          </Text>

          <TouchableOpacity
            style={styles.refreshButton}
            onPress={loadOrders}
          >
            <Text style={styles.refreshText}>Refresh Orders</Text>
          </TouchableOpacity>
        </View>
      ) : (
        <>
          <Text style={styles.sectionTitle}>
            Your Pickup Orders
          </Text>

          {orders.map((order) => {
            const selected =
              selectedOrder?.order_code === order.order_code;

            return (
              <TouchableOpacity
                key={order.order_code}
                style={[
                  styles.orderCard,
                  selected && styles.selectedCard,
                ]}
                onPress={() => {
                  if (!confirming) {
                    setSelectedOrder(order);
                    setError("");
                    setSuccessMessage("");
                  }
                }}
                disabled={confirming}
              >
                <View style={styles.orderHeader}>
                  <Text style={styles.orderNumber}>
                    Order #{order.order_code}
                  </Text>

                  <Text style={styles.status}>
                    Ready for pickup
                  </Text>
                </View>

                <Text style={styles.detail}>
                  Store:{" "}
                  {order.store_name || `Store ${order.store_id}`}
                </Text>

                <Text style={styles.detail}>
                  Items: {order.items?.length || 0}
                </Text>

                {order.items?.map((item, index) => (
                  <Text
                    key={`${item.variant_id}-${index}`}
                    style={styles.detail}
                  >
                    {item.sku} × {item.quantity}
                  </Text>
                ))}

                <Text style={styles.selectHint}>
                  {selected ? "✓ Selected" : "Tap to select"}
                </Text>
              </TouchableOpacity>
            );
          })}

          {selectedOrder && (
            <View style={styles.confirmCard}>
              <Text style={styles.confirmTitle}>
                Register Pickup Arrival
              </Text>

              <Text style={styles.detail}>
                Order: #{selectedOrder.order_code}
              </Text>

              <Text style={styles.detail}>
                Store:{" "}
                {selectedOrder.store_name ||
                  `Store ${selectedOrder.store_id}`}
              </Text>

              <Text style={styles.label}>
                Parking Bay *
              </Text>

              <TextInput
                style={styles.input}
                placeholder="Enter parking bay (e.g. B2)"
                value={parkingBay}
                onChangeText={setParkingBay}
                editable={!confirming}
                autoCapitalize="characters"
              />

              <Text style={styles.label}>
                Vehicle Make (Optional)
              </Text>

              <TextInput
                style={styles.input}
                placeholder="e.g. Hyundai"
                value={vehicleMake}
                onChangeText={setVehicleMake}
                editable={!confirming}
              />

              <Text style={styles.label}>
                Vehicle Model (Optional)
              </Text>

              <TextInput
                style={styles.input}
                placeholder="e.g. Creta"
                value={vehicleModel}
                onChangeText={setVehicleModel}
                editable={!confirming}
              />

              <Text style={styles.label}>
                Vehicle Colour (Optional)
              </Text>

              <TextInput
                style={styles.input}
                placeholder="e.g. White"
                value={vehicleColour}
                onChangeText={setVehicleColour}
                editable={!confirming}
              />

              <Text style={styles.label}>
                Vehicle Registration (Optional)
              </Text>

              <TextInput
                style={styles.input}
                placeholder="Vehicle registration number"
                value={vehicleRegistration}
                onChangeText={setVehicleRegistration}
                editable={!confirming}
                autoCapitalize="characters"
              />

              <Text style={styles.note}>
                Register your arrival and confirm receipt only
                when you are collecting your order.
              </Text>

              <TouchableOpacity
                style={[
                  styles.confirmButton,
                  confirming && styles.disabledButton,
                ]}
                disabled={confirming}
                onPress={confirmPickup}
              >
                {confirming ? (
                  <View style={styles.buttonContent}>
                    <ActivityIndicator color="#FFFFFF" />
                    <Text style={styles.confirmButtonText}>
                      Processing Pickup...
                    </Text>
                  </View>
                ) : (
                  <Text style={styles.confirmButtonText}>
                    Register Arrival & Confirm Pickup
                  </Text>
                )}
              </TouchableOpacity>
            </View>
          )}
        </>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: "#F5F7FB",
  },
  content: {
    padding: 18,
    paddingBottom: 40,
  },
  center: {
    flex: 1,
    justifyContent: "center",
    alignItems: "center",
  },
  loadingText: {
    marginTop: 12,
    color: "#64748B",
  },
  heading: {
    fontSize: 25,
    fontWeight: "bold",
    color: "#172554",
    marginBottom: 8,
  },
  subtitle: {
    fontSize: 14,
    color: "#64748B",
    lineHeight: 21,
    marginBottom: 20,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: "bold",
    color: "#1E293B",
    marginBottom: 12,
  },
  orderCard: {
    backgroundColor: "#FFFFFF",
    padding: 16,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: "#E2E8F0",
    marginBottom: 12,
  },
  selectedCard: {
    borderColor: "#2563EB",
    borderWidth: 2,
    backgroundColor: "#EFF6FF",
  },
  orderHeader: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    flexWrap: "wrap",
    marginBottom: 12,
  },
  orderNumber: {
    fontSize: 16,
    fontWeight: "bold",
    color: "#172554",
  },
  status: {
    fontSize: 12,
    fontWeight: "bold",
    color: "#15803D",
    backgroundColor: "#DCFCE7",
    paddingHorizontal: 9,
    paddingVertical: 5,
    borderRadius: 20,
  },
  detail: {
    fontSize: 14,
    color: "#475569",
    marginBottom: 7,
  },
  selectHint: {
    color: "#2563EB",
    fontSize: 12,
    fontWeight: "600",
    marginTop: 8,
  },
  confirmCard: {
    backgroundColor: "#FFFFFF",
    padding: 18,
    borderRadius: 12,
    marginTop: 12,
    borderWidth: 1,
    borderColor: "#BFDBFE",
  },
  confirmTitle: {
    fontSize: 18,
    fontWeight: "bold",
    color: "#172554",
    marginBottom: 14,
  },
  label: {
    fontSize: 13,
    fontWeight: "600",
    color: "#334155",
    marginTop: 12,
    marginBottom: 6,
  },
  input: {
    backgroundColor: "#F8FAFC",
    borderWidth: 1,
    borderColor: "#CBD5E1",
    borderRadius: 9,
    padding: 12,
    fontSize: 14,
    color: "#1E293B",
  },
  note: {
    fontSize: 12,
    color: "#64748B",
    lineHeight: 18,
    marginTop: 14,
  },
  confirmButton: {
    backgroundColor: "#2563EB",
    padding: 16,
    borderRadius: 10,
    alignItems: "center",
    marginTop: 18,
    minHeight: 52,
    justifyContent: "center",
  },
  buttonContent: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
  },
  confirmButtonText: {
    color: "#FFFFFF",
    fontSize: 15,
    fontWeight: "bold",
    textAlign: "center",
  },
  disabledButton: {
    opacity: 0.6,
  },
  emptyCard: {
    backgroundColor: "#FFFFFF",
    padding: 22,
    borderRadius: 12,
    alignItems: "center",
  },
  emptyTitle: {
    fontSize: 17,
    fontWeight: "bold",
    color: "#1E293B",
    marginBottom: 8,
  },
  emptyText: {
    color: "#64748B",
    textAlign: "center",
  },
  refreshButton: {
    backgroundColor: "#2563EB",
    padding: 12,
    borderRadius: 8,
    marginTop: 16,
  },
  refreshText: {
    color: "#FFFFFF",
    fontWeight: "bold",
  },
  error: {
    backgroundColor: "#FEE2E2",
    color: "#B91C1C",
    padding: 12,
    borderRadius: 8,
    marginBottom: 14,
  },
  success: {
    backgroundColor: "#DCFCE7",
    color: "#166534",
    padding: 12,
    borderRadius: 8,
    marginBottom: 14,
  },
});
