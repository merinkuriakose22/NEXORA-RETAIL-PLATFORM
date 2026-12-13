
import React, { useEffect, useMemo, useState } from "react";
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
type Store = {
  id: number;
  name: string;
  city?: string;
};

type Variant = {
  id: number;
  product_id?: number;
  product_name?: string;
  name?: string;
  size?: string;
  colour?: string;
  color?: string;
};

function getRows(response: any): any[] {
  if (Array.isArray(response)) return response;
  if (Array.isArray(response?.results)) return response.results;
  if (Array.isArray(response?.items)) return response.items;
  if (Array.isArray(response?.stores)) return response.stores;
  if (Array.isArray(response?.variants)) return response.variants;
  if (Array.isArray(response?.data?.results)) return response.data.results;
  if (Array.isArray(response?.data)) return response.data;
  return [];
}

function getVariantLabel(variant: Variant): string {
  const product =
    variant.product_name || variant.name || `Variant ${variant.id}`;

  const details = [
    variant.size,
    variant.colour || variant.color,
  ].filter(Boolean);

  return `${product}${details.length ? ` - ${details.join(" / ")}` : ""} (ID: ${variant.id})`;
}

export default function ExchangeScreen() {
  const [orderCode, setOrderCode] = useState("");
  const [stores, setStores] = useState<Store[]>([]);
  const [variants, setVariants] = useState<Variant[]>([]);

  const [storeId, setStoreId] = useState<number | null>(null);
  const [originalVariantId, setOriginalVariantId] = useState<number | null>(null);
  const [replacementVariantId, setReplacementVariantId] = useState<number | null>(null);

  const [quantity, setQuantity] = useState("1");
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [message, setMessage] = useState("");
  const [qrToken, setQrToken] = useState("");

  useEffect(() => {
    loadReferenceData();
  }, []);

  async function loadReferenceData() {
    setLoading(true);
    setMessage("");

    try {
      const [storeResponse, variantResponse] = await Promise.all([
        api.stores(),
        api.variants(),
      ]);

      const storeRows = getRows(storeResponse);
      const variantRows = getRows(variantResponse);

      const parsedStores: Store[] = storeRows
        .map((item: any) => ({
          id: Number(item.id ?? item.store_id),
          name: String(
            item.name ?? item.store_name ?? item.city ?? "Store"
          ),
          city: item.city,
        }))
        .filter((item: Store) => Number.isFinite(item.id));

      const parsedVariants: Variant[] = variantRows
        .map((item: any) => ({
          id: Number(item.id ?? item.variant_id),
          product_id: item.product_id,
          product_name:
            item.product_name ??
            item.product?.name ??
            item.product?.title,
          name: item.name,
          size: item.size,
          colour: item.colour,
          color: item.color,
        }))
        .filter((item: Variant) => Number.isFinite(item.id));

      setStores(parsedStores);
      setVariants(parsedVariants);

      if (parsedStores.length > 0) {
        setStoreId(parsedStores[0].id);
      }

      if (parsedVariants.length === 0) {
        setMessage("No product variants were returned by the backend.");
      }
    } catch (error: any) {
      setMessage(
        error?.message || "Unable to load stores and product variants."
      );
    } finally {
      setLoading(false);
    }
  }

  const originalVariant = useMemo(
    () => variants.find((item) => item.id === originalVariantId),
    [variants, originalVariantId]
  );

  const replacementOptions = useMemo(() => {
    if (!originalVariant) return variants;

    // Prefer variants of the same product when product_id is available.
    if (originalVariant.product_id != null) {
      return variants.filter(
        (item) =>
          item.product_id === originalVariant.product_id &&
          item.id !== originalVariant.id
      );
    }

    return variants.filter((item) => item.id !== originalVariant.id);
  }, [variants, originalVariant]);

  async function submitExchange() {
    setMessage("");
    setQrToken("");

    if (!orderCode.trim()) {
      setMessage("Enter the original order code.");
      return;
    }

    if (!storeId) {
      setMessage("Select a replacement store.");
      return;
    }

    if (!originalVariantId || !replacementVariantId) {
      setMessage("Select both the original and replacement variants.");
      return;
    }

    if (originalVariantId === replacementVariantId) {
      setMessage("The replacement variant must be different.");
      return;
    }

    const requestedQuantity = Number(quantity);

    if (
      !Number.isInteger(requestedQuantity) ||
      requestedQuantity < 1 ||
      requestedQuantity > 20
    ) {
      setMessage("Quantity must be between 1 and 20.");
      return;
    }

    setSubmitting(true);

    try {
      // Uses the authenticated customer session.
      // No mobile number, OTP, or verification token is required.
      const response: any = await api.createExchange({
        order_code: orderCode.trim(),
        replacement_store_id: storeId,
        items: [
          {
            original_variant_id: originalVariantId,
            replacement_variant_id: replacementVariantId,
            quantity: requestedQuantity,
          },
        ],
      });

      const data = response?.data ?? response;

      const token =
        data?.qr_token ??
        data?.exchange?.qr_token ??
        "";

      setQrToken(token);

      setMessage(
        "Exchange request submitted successfully. The request is awaiting the next exchange workflow step."
      );

      Alert.alert(
        "Exchange Request Submitted",
        "Your exchange request has been created."
      );
    } catch (error: any) {
      setMessage(
        error?.message || "Unable to submit the exchange request."
      );
    } finally {
      setSubmitting(false);
    }
  }

  function selectVariant(id: number, type: "original" | "replacement") {
    if (type === "original") {
      setOriginalVariantId(id);
      setReplacementVariantId(null);
    } else {
      setReplacementVariantId(id);
    }
  }

  if (loading) {
    return (
      <View style={styles.center}>
        <ActivityIndicator size="large" color="#2563EB" />
        <Text style={styles.loadingText}>
          Loading exchange information...
        </Text>
      </View>
    );
  }

  return (
    <ScrollView
      style={styles.container}
      contentContainerStyle={styles.content}
    >
      <Text style={styles.eyebrow}>NEXORA / CUSTOMER SERVICES</Text>

      <Text style={styles.heading}>Product Exchange</Text>

      <Text style={styles.subtitle}>
        Submit an exchange request using your authenticated customer account.
        Store staff will handle inspection and exchange approval.
      </Text>

      <Text style={styles.label}>Original Order Code</Text>
      <TextInput
        style={styles.input}
        placeholder="Enter your order code"
        value={orderCode}
        onChangeText={setOrderCode}
        autoCapitalize="characters"
      />

      <Text style={styles.label}>Replacement Store</Text>

      {stores.length === 0 ? (
        <Text style={styles.warning}>
          No stores are available. Check the backend stores endpoint.
        </Text>
      ) : (
        stores.map((store) => (
          <TouchableOpacity
            key={store.id}
            style={[
              styles.option,
              storeId === store.id && styles.selectedOption,
            ]}
            onPress={() => setStoreId(store.id)}
          >
            <Text style={styles.optionTitle}>{store.name}</Text>
            {store.city ? (
              <Text style={styles.optionDetail}>{store.city}</Text>
            ) : null}
            <Text style={styles.optionDetail}>
              Store ID: {store.id}
            </Text>
          </TouchableOpacity>
        ))
      )}

      <Text style={styles.label}>Original Product Variant</Text>

      {variants.length === 0 ? (
        <Text style={styles.warning}>
          No product variants are available.
        </Text>
      ) : (
        variants.map((variant) => (
          <TouchableOpacity
            key={variant.id}
            style={[
              styles.option,
              originalVariantId === variant.id && styles.selectedOption,
            ]}
            onPress={() => selectVariant(variant.id, "original")}
          >
            <Text style={styles.optionTitle}>
              {getVariantLabel(variant)}
            </Text>
            {originalVariantId === variant.id ? (
              <Text style={styles.selectedText}>Selected original item</Text>
            ) : null}
          </TouchableOpacity>
        ))
      )}

      <Text style={styles.label}>Replacement Product Variant</Text>

      {!originalVariantId ? (
        <Text style={styles.helper}>
          Select the original product first.
        </Text>
      ) : replacementOptions.length === 0 ? (
        <Text style={styles.warning}>
          No alternative variants were found for this product.
        </Text>
      ) : (
        replacementOptions.map((variant) => (
          <TouchableOpacity
            key={variant.id}
            style={[
              styles.option,
              replacementVariantId === variant.id && styles.selectedOption,
            ]}
            onPress={() => selectVariant(variant.id, "replacement")}
          >
            <Text style={styles.optionTitle}>
              {getVariantLabel(variant)}
            </Text>
            {replacementVariantId === variant.id ? (
              <Text style={styles.selectedText}>
                Selected replacement
              </Text>
            ) : null}
          </TouchableOpacity>
        ))
      )}

      <Text style={styles.label}>Quantity</Text>
      <TextInput
        style={styles.input}
        value={quantity}
        onChangeText={setQuantity}
        keyboardType="number-pad"
        placeholder="1"
      />

      <TouchableOpacity
        style={[
          styles.submitButton,
          submitting && styles.disabledButton,
        ]}
        disabled={submitting || stores.length === 0 || variants.length === 0}
        onPress={submitExchange}
      >
        {submitting ? (
          <ActivityIndicator color="#FFFFFF" />
        ) : (
          <Text style={styles.submitText}>Submit Exchange Request</Text>
        )}
      </TouchableOpacity>

      {message ? (
        <View style={styles.messageBox}>
          <Text style={styles.messageText}>{message}</Text>
        </View>
      ) : null}

      {qrToken ? (
        <View style={styles.qrBox}>
          <Text style={styles.qrTitle}>Exchange Reference Token</Text>
          <Text selectable style={styles.token}>
            {qrToken}
          </Text>
          <Text style={styles.helper}>
            This is a reference token, not a rendered QR code.
            Present it only through the authorised store exchange process.
          </Text>
        </View>
      ) : null}

      <TouchableOpacity
        style={styles.refreshButton}
        onPress={loadReferenceData}
      >
        <Text style={styles.refreshText}>Refresh Stores and Variants</Text>
      </TouchableOpacity>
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
    paddingBottom: 45,
  },
  center: {
    flex: 1,
    justifyContent: "center",
    alignItems: "center",
    backgroundColor: "#F5F7FB",
  },
  loadingText: {
    marginTop: 12,
    color: "#64748B",
  },
  eyebrow: {
    color: "#0D9488",
    fontSize: 11,
    fontWeight: "bold",
    letterSpacing: 1.2,
    marginBottom: 8,
  },
  heading: {
    fontSize: 27,
    fontWeight: "bold",
    color: "#172554",
    marginBottom: 8,
  },
  subtitle: {
    fontSize: 14,
    color: "#64748B",
    lineHeight: 21,
    marginBottom: 22,
  },
  label: {
    fontSize: 15,
    fontWeight: "bold",
    color: "#1E293B",
    marginTop: 16,
    marginBottom: 8,
  },
  input: {
    backgroundColor: "#FFFFFF",
    borderWidth: 1,
    borderColor: "#CBD5E1",
    borderRadius: 9,
    padding: 13,
    fontSize: 15,
  },
  option: {
    backgroundColor: "#FFFFFF",
    borderWidth: 1,
    borderColor: "#E2E8F0",
    borderRadius: 9,
    padding: 13,
    marginBottom: 8,
  },
  selectedOption: {
    borderColor: "#2563EB",
    backgroundColor: "#EFF6FF",
    borderWidth: 2,
  },
  optionTitle: {
    color: "#1E293B",
    fontWeight: "600",
    fontSize: 14,
  },
  optionDetail: {
    color: "#64748B",
    fontSize: 12,
    marginTop: 4,
  },
  selectedText: {
    color: "#2563EB",
    fontSize: 12,
    fontWeight: "bold",
    marginTop: 6,
  },
  helper: {
    color: "#64748B",
    fontSize: 12,
    lineHeight: 18,
    marginTop: 7,
  },
  warning: {
    color: "#B45309",
    backgroundColor: "#FEF3C7",
    padding: 12,
    borderRadius: 8,
    marginBottom: 8,
  },
  submitButton: {
    backgroundColor: "#2563EB",
    padding: 16,
    borderRadius: 10,
    alignItems: "center",
    marginTop: 24,
  },
  submitText: {
    color: "#FFFFFF",
    fontSize: 15,
    fontWeight: "bold",
  },
  disabledButton: {
    opacity: 0.55,
  },
  messageBox: {
    backgroundColor: "#E0F2FE",
    borderRadius: 9,
    padding: 13,
    marginTop: 15,
  },
  messageText: {
    color: "#075985",
    lineHeight: 20,
  },
  qrBox: {
    backgroundColor: "#FFFFFF",
    borderRadius: 10,
    padding: 16,
    marginTop: 15,
    borderWidth: 1,
    borderColor: "#CBD5E1",
  },
  qrTitle: {
    color: "#172554",
    fontSize: 16,
    fontWeight: "bold",
    marginBottom: 10,
  },
  token: {
    color: "#0F172A",
    fontSize: 14,
    marginBottom: 8,
  },
  refreshButton: {
    alignItems: "center",
    padding: 14,
    marginTop: 10,
  },
  refreshText: {
    color: "#2563EB",
    fontWeight: "bold",
  },
});
