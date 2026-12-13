
import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
  ActivityIndicator,
  Alert,
  ScrollView,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
} from "react-native";
import { api } from "../api";

type AnyRecord = Record<string, any>;

type ReservationResult = {
  order_number?: string | number;
  order_id?: string | number;
  reservation_code?: string | number;
  reservation_id?: string | number;
  id?: string | number;
  status?: string;
  expires_at?: string;
  expiry?: string;
  [key: string]: any;
};

function records(data: any): AnyRecord[] {
  if (Array.isArray(data)) return data;

  const candidates = [
    data?.results,
    data?.items,
    data?.stores,
    data?.products,
    data?.variants,
    data?.inventory,
    data?.data?.results,
    data?.data?.items,
    data?.data,
  ];

  for (const candidate of candidates) {
    if (Array.isArray(candidate)) return candidate;
  }

  return [];
}

function getId(item: AnyRecord): number {
  return Number(item?.id ?? item?.store_id ?? item?.variant_id ?? 0);
}

function getStock(item: AnyRecord): number {
  return Number(
    item?.quantity_available ??
      item?.available_quantity ??
      item?.available ??
      item?.stock ??
      0
  );
}

function getReference(result: ReservationResult): string {
  const value =
    result?.order_number ??
    result?.reservation_code ??
    result?.order_id ??
    result?.reservation_id ??
    result?.id;

  return value === undefined || value === null || value === ""
    ? "Reference not returned by server"
    : String(value);
}

function formatDate(value?: string): string {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString();
}

export default function ReservationScreen() {
  const [stores, setStores] = useState<AnyRecord[]>([]);
  const [products, setProducts] = useState<AnyRecord[]>([]);
  const [variants, setVariants] = useState<AnyRecord[]>([]);
  const [inventory, setInventory] = useState<AnyRecord[]>([]);

  const [selectedStoreId, setSelectedStoreId] = useState<number | null>(null);
  const [selectedProductId, setSelectedProductId] = useState<number | null>(
    null
  );
  const [selectedVariantId, setSelectedVariantId] = useState<number | null>(
    null
  );
  const [quantity, setQuantity] = useState(1);

  const [loading, setLoading] = useState(true);
  const [inventoryLoading, setInventoryLoading] = useState(false);
  const [booking, setBooking] = useState(false);
  const [error, setError] = useState("");

  const [reservation, setReservation] =
    useState<ReservationResult | null>(null);

  const loadCatalog = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const [storeResponse, productResponse, variantResponse] =
        await Promise.all([
          api.stores(),
          api.products(),
          api.variants(),
        ]);

      setStores(records(storeResponse));
      setProducts(records(productResponse));
      setVariants(records(variantResponse));
    } catch (err: any) {
      setError(
        err?.message || "Unable to load stores and product catalog."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  const loadInventory = useCallback(
    async (variantId: number) => {
      setInventoryLoading(true);
      setError("");

      try {
        const response = await api.inventory(variantId);
        const rows = records(response);

        const filtered = rows.filter(
          (item) =>
            !item?.variant_id ||
            Number(item.variant_id) === Number(variantId)
        );

        setInventory(filtered);

        // Do not clear the reservation confirmation here.
      } catch (err: any) {
        setInventory([]);
        setError(err?.message || "Unable to load available stock.");
      } finally {
        setInventoryLoading(false);
      }
    },
    []
  );

  useEffect(() => {
    loadCatalog();
  }, [loadCatalog]);

  useEffect(() => {
    if (selectedVariantId !== null) {
      loadInventory(selectedVariantId);
    } else {
      setInventory([]);
    }
  }, [selectedVariantId, loadInventory]);

  const selectedProduct = useMemo(
    () => products.find((p) => getId(p) === selectedProductId),
    [products, selectedProductId]
  );

  const productVariants = useMemo(() => {
    if (selectedProductId === null) return [];

    return variants.filter(
      (v) => Number(v.product_id) === Number(selectedProductId)
    );
  }, [variants, selectedProductId]);

  const selectedVariant = useMemo(
    () => variants.find((v) => getId(v) === selectedVariantId),
    [variants, selectedVariantId]
  );

  const selectedStore = useMemo(
    () => stores.find((s) => getId(s) === selectedStoreId),
    [stores, selectedStoreId]
  );

  const selectedStoreInventory = useMemo(() => {
    if (selectedStoreId === null) return null;

    return inventory.find(
      (item) => Number(item.store_id) === Number(selectedStoreId)
    );
  }, [inventory, selectedStoreId]);

  const availableStock = selectedStoreInventory
    ? getStock(selectedStoreInventory)
    : 0;

  const canReserve =
    selectedStoreId !== null &&
    selectedVariantId !== null &&
    availableStock > 0 &&
    quantity > 0 &&
    quantity <= availableStock &&
    !booking;

  const chooseProduct = (productId: number) => {
    setSelectedProductId(productId);
    setSelectedVariantId(null);
    setSelectedStoreId(null);
    setInventory([]);
    setReservation(null);
    setQuantity(1);
    setError("");
  };

  const chooseVariant = (variantId: number) => {
    setSelectedVariantId(variantId);
    setSelectedStoreId(null);
    setReservation(null);
    setQuantity(1);
    setError("");
  };

  const chooseStore = (storeId: number) => {
    setSelectedStoreId(storeId);
    setReservation(null);
    setQuantity(1);
    setError("");
  };

  const changeQuantity = (value: number) => {
    if (value < 1 || value > availableStock) return;
    setQuantity(value);
  };

  const submitReservation = async () => {
    if (!selectedStoreId || !selectedVariantId) {
      Alert.alert("Selection required", "Select a store and product variant.");
      return;
    }

    if (availableStock <= 0) {
      Alert.alert("Out of stock", "No stock is available at this store.");
      return;
    }

    if (quantity < 1 || quantity > availableStock) {
      Alert.alert(
        "Invalid quantity",
        `Available stock is ${availableStock}.`
      );
      return;
    }

    setBooking(true);
    setError("");
    setReservation(null);

    try {
      const response = await api.reserve({
        store_id: selectedStoreId,
        variant_id: selectedVariantId,
        quantity,
      });

      if (!response || response?.success === false) {
        throw new Error(
          response?.message || "The reservation could not be completed."
        );
      }

      const result: ReservationResult =
        response?.data && typeof response.data === "object"
          ? response.data
          : response;

      setReservation(result);

      // Refresh stock without clearing the successful confirmation.
      try {
        const refreshed = await api.inventory(selectedVariantId);
        const rows = records(refreshed);

        setInventory(
          rows.filter(
            (item) =>
              !item?.variant_id ||
              Number(item.variant_id) === Number(selectedVariantId)
          )
        );
      } catch {
        // The reservation succeeded; a refresh failure must not erase it.
      }

      Alert.alert(
        "Reservation successful",
        `Reference: ${getReference(result)}`
      );
    } catch (err: any) {
      const message =
        err?.message || "Unable to reserve stock. Please try again.";

      setError(message);

      Alert.alert("Reservation failed", message);
    } finally {
      setBooking(false);
    }
  };

  if (loading) {
    return (
      <View style={styles.center}>
        <ActivityIndicator size="large" color="#2563EB" />
        <Text style={styles.loadingText}>Loading store catalog...</Text>
      </View>
    );
  }

  return (
    <ScrollView
      style={styles.container}
      contentContainerStyle={styles.content}
    >
      <Text style={styles.heading}>Temporary Stock Reservation</Text>
      <Text style={styles.subtitle}>
        Select a store, product, size and colour to reserve available stock.
      </Text>

      {error ? <Text style={styles.error}>{error}</Text> : null}

      <Text style={styles.sectionTitle}>1. Select Store</Text>

      {stores.map((store) => {
        const id = getId(store);
        const selected = selectedStoreId === id;

        return (
          <TouchableOpacity
            key={id}
            style={[styles.option, selected && styles.selectedOption]}
            onPress={() => chooseStore(id)}
          >
            <Text style={styles.optionTitle}>
              {store.name || store.store_name || `Store ${id}`}
            </Text>
            <Text style={styles.optionSubtitle}>
              {store.city || store.location || ""}
            </Text>
          </TouchableOpacity>
        );
      })}

      <Text style={styles.sectionTitle}>2. Select Product</Text>

      {products.map((product) => {
        const id = getId(product);
        const selected = selectedProductId === id;

        return (
          <TouchableOpacity
            key={id}
            style={[styles.option, selected && styles.selectedOption]}
            onPress={() => chooseProduct(id)}
          >
            <Text style={styles.optionTitle}>
              {product.name || product.product_name || `Product ${id}`}
            </Text>
            <Text style={styles.optionSubtitle}>
              {product.brand || ""}
            </Text>
          </TouchableOpacity>
        );
      })}

      {selectedProduct && (
        <>
          <Text style={styles.sectionTitle}>3. Select Size and Colour</Text>

          {productVariants.length === 0 ? (
            <Text style={styles.muted}>
              No variants found for this product.
            </Text>
          ) : (
            productVariants.map((variant) => {
              const id = getId(variant);
              const selected = selectedVariantId === id;

              return (
                <TouchableOpacity
                  key={id}
                  style={[styles.option, selected && styles.selectedOption]}
                  onPress={() => chooseVariant(id)}
                >
                  <Text style={styles.optionTitle}>
                    Size: {variant.size || "N/A"} | Colour:{" "}
                    {variant.colour || variant.color || "N/A"}
                  </Text>
                </TouchableOpacity>
              );
            })
          )}
        </>
      )}

      {selectedVariantId !== null && (
        <>
          <Text style={styles.sectionTitle}>4. Available Stock</Text>

          {inventoryLoading ? (
            <ActivityIndicator color="#2563EB" />
          ) : inventory.length === 0 ? (
            <Text style={styles.muted}>
              No inventory records found for this variant.
            </Text>
          ) : (
            inventory.map((item, index) => {
              const storeId = Number(item.store_id);
              const stock = getStock(item);
              const selected = selectedStoreId === storeId;

              return (
                <TouchableOpacity
                  key={`${storeId}-${index}`}
                  style={[
                    styles.stockOption,
                    selected && styles.selectedOption,
                    stock <= 0 && styles.disabledOption,
                  ]}
                  disabled={stock <= 0}
                  onPress={() => chooseStore(storeId)}
                >
                  <View style={styles.stockRow}>
                    <View style={{ flex: 1 }}>
                      <Text style={styles.optionTitle}>
                        {item.store_name || `Store ${storeId}`}
                      </Text>
                      <Text style={styles.optionSubtitle}>
                        {item.city || ""}
                      </Text>
                    </View>

                    <Text
                      style={[
                        styles.stockCount,
                        stock <= 0 && styles.outOfStock,
                      ]}
                    >
                      {stock} available
                    </Text>
                  </View>
                </TouchableOpacity>
              );
            })
          )}
        </>
      )}

      {selectedStoreId !== null &&
        selectedVariantId !== null &&
        availableStock > 0 && (
          <>
            <Text style={styles.sectionTitle}>5. Select Quantity</Text>

            <View style={styles.quantityContainer}>
              <TouchableOpacity
                style={styles.quantityButton}
                onPress={() => changeQuantity(quantity - 1)}
                disabled={quantity <= 1}
              >
                <Text style={styles.quantityButtonText}>−</Text>
              </TouchableOpacity>

              <Text style={styles.quantityValue}>{quantity}</Text>

              <TouchableOpacity
                style={styles.quantityButton}
                onPress={() => changeQuantity(quantity + 1)}
                disabled={quantity >= availableStock}
              >
                <Text style={styles.quantityButtonText}>+</Text>
              </TouchableOpacity>
            </View>

            <Text style={styles.stockInfo}>
              Available: {availableStock} units
            </Text>

            <TouchableOpacity
              style={[
                styles.reserveButton,
                !canReserve && styles.disabledButton,
              ]}
              onPress={submitReservation}
              disabled={!canReserve}
            >
              {booking ? (
                <ActivityIndicator color="#FFFFFF" />
              ) : (
                <Text style={styles.reserveButtonText}>
                  Reserve Stock
                </Text>
              )}
            </TouchableOpacity>
          </>
        )}

      {selectedStoreId !== null &&
        selectedVariantId !== null &&
        !inventoryLoading &&
        availableStock <= 0 && (
          <Text style={styles.outOfStockMessage}>
            No available stock at the selected store.
          </Text>
        )}

      {reservation && (
        <View style={styles.confirmationCard}>
          <Text style={styles.successTitle}>
            Reservation Successful
          </Text>

          <Text style={styles.confirmationLabel}>
            Reservation / Order Reference
          </Text>

          <Text style={styles.orderNumber}>
            {getReference(reservation)}
          </Text>

          <Text style={styles.statusText}>
            Status: {reservation.status || "Temporarily Reserved"}
          </Text>

          {selectedProduct && (
            <Text style={styles.confirmationDetail}>
              Product: {selectedProduct.name || selectedProduct.product_name}
            </Text>
          )}

          {selectedVariant && (
            <Text style={styles.confirmationDetail}>
              Size: {selectedVariant.size || "N/A"} | Colour:{" "}
              {selectedVariant.colour || selectedVariant.color || "N/A"}
            </Text>
          )}

          <Text style={styles.confirmationDetail}>
            Store:{" "}
            {selectedStore?.name ||
              selectedStore?.store_name ||
              selectedStoreId}
          </Text>

          <Text style={styles.confirmationDetail}>
            Quantity: {quantity}
          </Text>

          {(reservation.expires_at || reservation.expiry) && (
            <Text style={styles.expiryText}>
              Reservation expires:{" "}
              {formatDate(
                reservation.expires_at || reservation.expiry
              )}
            </Text>
          )}
        </View>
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
    color: "#555",
  },
  heading: {
    fontSize: 24,
    fontWeight: "bold",
    color: "#172554",
    marginBottom: 8,
  },
  subtitle: {
    fontSize: 14,
    color: "#64748B",
    marginBottom: 20,
    lineHeight: 21,
  },
  sectionTitle: {
    fontSize: 17,
    fontWeight: "bold",
    color: "#1E293B",
    marginTop: 22,
    marginBottom: 10,
  },
  option: {
    backgroundColor: "#FFFFFF",
    borderWidth: 1,
    borderColor: "#E2E8F0",
    borderRadius: 10,
    padding: 14,
    marginBottom: 9,
  },
  selectedOption: {
    borderColor: "#2563EB",
    borderWidth: 2,
    backgroundColor: "#EFF6FF",
  },
  disabledOption: {
    opacity: 0.5,
  },
  optionTitle: {
    fontSize: 15,
    fontWeight: "600",
    color: "#1E293B",
  },
  optionSubtitle: {
    fontSize: 12,
    color: "#64748B",
    marginTop: 4,
  },
  stockOption: {
    backgroundColor: "#FFFFFF",
    borderWidth: 1,
    borderColor: "#E2E8F0",
    borderRadius: 10,
    padding: 14,
    marginBottom: 9,
  },
  stockRow: {
    flexDirection: "row",
    alignItems: "center",
  },
  stockCount: {
    fontWeight: "bold",
    color: "#15803D",
  },
  outOfStock: {
    color: "#DC2626",
  },
  quantityContainer: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 24,
    padding: 12,
  },
  quantityButton: {
    width: 44,
    height: 44,
    borderRadius: 10,
    backgroundColor: "#2563EB",
    justifyContent: "center",
    alignItems: "center",
  },
  quantityButtonText: {
    color: "#FFFFFF",
    fontSize: 25,
    fontWeight: "bold",
  },
  quantityValue: {
    fontSize: 24,
    fontWeight: "bold",
    color: "#172554",
    minWidth: 35,
    textAlign: "center",
  },
  stockInfo: {
    textAlign: "center",
    color: "#64748B",
    marginBottom: 15,
  },
  reserveButton: {
    backgroundColor: "#2563EB",
    padding: 16,
    borderRadius: 10,
    alignItems: "center",
    marginTop: 8,
  },
  disabledButton: {
    opacity: 0.45,
  },
  reserveButtonText: {
    color: "#FFFFFF",
    fontSize: 16,
    fontWeight: "bold",
  },
  confirmationCard: {
    backgroundColor: "#EAF8EF",
    borderRadius: 12,
    padding: 18,
    marginTop: 24,
    borderWidth: 1,
    borderColor: "#A7DDB8",
  },
  successTitle: {
    fontSize: 19,
    fontWeight: "bold",
    color: "#167A3E",
    marginBottom: 14,
  },
  confirmationLabel: {
    fontSize: 13,
    color: "#555555",
  },
  orderNumber: {
    fontSize: 21,
    fontWeight: "bold",
    color: "#174D2D",
    marginVertical: 8,
  },
  statusText: {
    fontSize: 14,
    color: "#167A3E",
    marginTop: 5,
    marginBottom: 12,
  },
  confirmationDetail: {
    fontSize: 13,
    color: "#334155",
    marginTop: 5,
  },
  expiryText: {
    fontSize: 13,
    color: "#92400E",
    marginTop: 12,
  },
  error: {
    backgroundColor: "#FEE2E2",
    color: "#B91C1C",
    padding: 12,
    borderRadius: 8,
    marginBottom: 12,
  },
  muted: {
    color: "#64748B",
    marginVertical: 8,
  },
  outOfStockMessage: {
    color: "#DC2626",
    fontWeight: "600",
    marginTop: 14,
  },
});
