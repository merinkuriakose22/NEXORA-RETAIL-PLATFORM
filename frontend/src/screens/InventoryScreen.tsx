
import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
  ActivityIndicator,
  FlatList,
  Pressable,
  RefreshControl,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";
import { api } from "../api";

type Product = {
  id: number;
  name: string;
  brand?: string;
};

type Variant = {
  id: number;
  product_id: number;
  size?: string;
  colour?: string;
};

type InventoryItem = {
  store_id: number;
  store_name: string;
  store_address?: string;
  product_name?: string;
  brand?: string;
  variant_id: number;
  size?: string;
  colour?: string;
  quantity_available: number;
};

function getArray(response: any): any[] {
  if (Array.isArray(response)) return response;
  if (Array.isArray(response?.value)) return response.value;
  if (Array.isArray(response?.data)) return response.data;
  if (Array.isArray(response?.results)) return response.results;
  return [];
}

export default function InventoryScreen() {
  const [products, setProducts] = useState<Product[]>([]);
  const [variants, setVariants] = useState<Variant[]>([]);
  const [inventory, setInventory] = useState<InventoryItem[]>([]);

  const [search, setSearch] = useState("");
  const [selectedProduct, setSelectedProduct] =
    useState<Product | null>(null);
  const [selectedVariant, setSelectedVariant] =
    useState<Variant | null>(null);

  const [loading, setLoading] = useState(true);
  const [stockLoading, setStockLoading] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");

  const loadCatalog = useCallback(async () => {
    setError("");

    try {
      const [productResponse, variantResponse] = await Promise.all([
        api.products(),
        api.variants(),
      ]);

      const productList = getArray(productResponse);
      const variantList = getArray(variantResponse);

      setProducts(productList);
      setVariants(variantList);
    } catch (err: any) {
      setError(err?.message || "Unable to load products.");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    loadCatalog();
  }, [loadCatalog]);

  const filteredProducts = useMemo(() => {
    const query = search.trim().toLowerCase();

    if (!query) return products;

    return products.filter((product) => {
      const name = product.name?.toLowerCase() || "";
      const brand = product.brand?.toLowerCase() || "";

      return name.includes(query) || brand.includes(query);
    });
  }, [products, search]);

  const productVariants = useMemo(() => {
    if (!selectedProduct) return [];

    return variants.filter(
      (variant) => variant.product_id === selectedProduct.id
    );
  }, [variants, selectedProduct]);

  const loadStock = async (variant: Variant) => {
    setSelectedVariant(variant);
    setInventory([]);
    setError("");
    setStockLoading(true);

    try {
      const response = await api.inventory(variant.id);
      const stockList = getArray(response);
      setInventory(stockList);
    } catch (err: any) {
      setError(err?.message || "Unable to load stock information.");
    } finally {
      setStockLoading(false);
    }
  };

  const refresh = () => {
    setRefreshing(true);
    loadCatalog();
  };

  const goBackToProducts = () => {
    setSelectedProduct(null);
    setSelectedVariant(null);
    setInventory([]);
    setError("");
  };

  const goBackToVariants = () => {
    setSelectedVariant(null);
    setInventory([]);
    setError("");
  };

  if (loading) {
    return (
      <View style={styles.center}>
        <ActivityIndicator size="large" color="#2563eb" />
        <Text style={styles.loadingText}>Loading products...</Text>
      </View>
    );
  }

  return (
    <View style={styles.container}>
      <Text style={styles.heading}>Store Catalog</Text>
      <Text style={styles.subtitle}>
        Browse products and check store availability.
      </Text>

      {error ? (
        <View style={styles.errorBox}>
          <Text style={styles.errorText}>{error}</Text>
          <Pressable style={styles.retryButton} onPress={loadCatalog}>
            <Text style={styles.retryText}>Retry</Text>
          </Pressable>
        </View>
      ) : null}

      {!selectedProduct ? (
        <>
          <TextInput
            style={styles.search}
            placeholder="Search products by name or brand"
            placeholderTextColor="#888"
            value={search}
            onChangeText={setSearch}
            autoCapitalize="none"
          />

          <FlatList
            data={filteredProducts}
            keyExtractor={(item) => String(item.id)}
            refreshControl={
              <RefreshControl
                refreshing={refreshing}
                onRefresh={refresh}
              />
            }
            ListEmptyComponent={
              <Text style={styles.emptyText}>
                {products.length === 0
                  ? "No products are available."
                  : "No matching products found."}
              </Text>
            }
            renderItem={({ item }) => (
              <Pressable
                style={styles.productCard}
                onPress={() => {
                  setSelectedProduct(item);
                  setSelectedVariant(null);
                  setInventory([]);
                  setError("");
                }}
              >
                <View style={styles.productIcon}>
                  <Text style={styles.productIconText}>
                    {item.name?.charAt(0)?.toUpperCase() || "P"}
                  </Text>
                </View>

                <View style={styles.productInfo}>
                  <Text style={styles.productName}>{item.name}</Text>
                  {item.brand ? (
                    <Text style={styles.brand}>{item.brand}</Text>
                  ) : null}
                </View>

                <Text style={styles.arrow}>Select {"\u2192"}</Text>
              </Pressable>
            )}
          />
        </>
      ) : !selectedVariant ? (
        <>
          <Pressable onPress={goBackToProducts}>
            <Text style={styles.backButton}>{"\u2190"} All Products</Text>
          </Pressable>

          <View style={styles.selectedCard}>
            <Text style={styles.selectedTitle}>
              {selectedProduct.name}
            </Text>
            {selectedProduct.brand ? (
              <Text style={styles.brand}>{selectedProduct.brand}</Text>
            ) : null}
          </View>

          <Text style={styles.sectionTitle}>Choose size and colour</Text>

          {productVariants.length === 0 ? (
            <Text style={styles.emptyText}>
              No variants are available for this product.
            </Text>
          ) : (
            productVariants.map((variant) => (
              <Pressable
                key={variant.id}
                style={styles.variantCard}
                onPress={() => loadStock(variant)}
              >
                <View>
                  <Text style={styles.variantTitle}>
                    {[
                      variant.size,
                      variant.colour,
                    ].filter(Boolean).join(" / ") || "Standard"}
                  </Text>
                  <Text style={styles.variantSubtitle}>
                    Check availability at stores
                  </Text>
                </View>
                <Text style={styles.arrow}>Check Stock {"\u2192"}</Text>
              </Pressable>
            ))
          )}
        </>
      ) : (
        <>
          <Pressable onPress={goBackToVariants}>
            <Text style={styles.backButton}>{"\u2190"} Back to Options</Text>
          </Pressable>

          <View style={styles.selectedCard}>
            <Text style={styles.selectedTitle}>
              {selectedProduct.name}
            </Text>
            <Text style={styles.brand}>
              {[selectedVariant.size, selectedVariant.colour]
                .filter(Boolean)
                .join(" / ")}
            </Text>
          </View>

          <Text style={styles.sectionTitle}>Store availability</Text>

          {stockLoading ? (
            <View style={styles.center}>
              <ActivityIndicator size="large" color="#2563eb" />
              <Text style={styles.loadingText}>
                Checking availability...
              </Text>
            </View>
          ) : inventory.length === 0 ? (
            <Text style={styles.emptyText}>
              No stock information is available for this option.
            </Text>
          ) : (
            <FlatList
              data={inventory}
              keyExtractor={(item, index) =>
                `${item.store_id}-${item.variant_id}-${index}`
              }
              renderItem={({ item }) => (
                <View style={styles.stockCard}>
                  <Text style={styles.storeName}>
                    {item.store_name}
                  </Text>

                  {item.store_address ? (
                    <Text style={styles.storeAddress}>
                      {item.store_address}
                    </Text>
                  ) : null}

                  <View style={styles.stockRow}>
                    <Text style={styles.stockLabel}>
                      Available quantity
                    </Text>
                    <Text
                      style={[
                        styles.stockQuantity,
                        item.quantity_available <= 0 &&
                          styles.outOfStock,
                      ]}
                    >
                      {item.quantity_available}
                    </Text>
                  </View>

                  <Text
                    style={
                      item.quantity_available > 0
                        ? styles.available
                        : styles.unavailable
                    }
                  >
                    {item.quantity_available > 0
                      ? "In Stock"
                      : "Out of Stock"}
                  </Text>
                </View>
              )}
            />
          )}
        </>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: "#f5f7fb",
    padding: 20,
    width: "100%",
    maxWidth: 900,
    alignSelf: "center",
  },
  center: {
    flex: 1,
    alignItems: "center",
    justifyContent: "center",
    padding: 24,
  },
  loadingText: {
    marginTop: 12,
    color: "#64748b",
    fontSize: 14,
  },
  heading: {
    fontSize: 26,
    fontWeight: "700",
    color: "#172033",
  },
  subtitle: {
    fontSize: 14,
    color: "#64748b",
    marginTop: 6,
    marginBottom: 20,
  },
  search: {
    backgroundColor: "#fff",
    borderWidth: 1,
    borderColor: "#dce2eb",
    borderRadius: 10,
    paddingHorizontal: 14,
    paddingVertical: 13,
    fontSize: 15,
    marginBottom: 16,
    color: "#172033",
  },
  productCard: {
    backgroundColor: "#fff",
    borderRadius: 12,
    padding: 16,
    marginBottom: 12,
    flexDirection: "row",
    alignItems: "center",
    borderWidth: 1,
    borderColor: "#e5eaf1",
  },
  productIcon: {
    width: 44,
    height: 44,
    borderRadius: 10,
    backgroundColor: "#eaf1ff",
    alignItems: "center",
    justifyContent: "center",
    marginRight: 12,
  },
  productIconText: {
    fontSize: 20,
    fontWeight: "700",
    color: "#2563eb",
  },
  productInfo: {
    flex: 1,
  },
  productName: {
    fontSize: 16,
    fontWeight: "700",
    color: "#172033",
  },
  brand: {
    fontSize: 13,
    color: "#64748b",
    marginTop: 4,
  },
  arrow: {
    color: "#2563eb",
    fontWeight: "600",
    fontSize: 13,
  },
  backButton: {
    color: "#2563eb",
    fontWeight: "600",
    marginBottom: 16,
    fontSize: 14,
  },
  selectedCard: {
    backgroundColor: "#fff",
    borderRadius: 12,
    padding: 18,
    marginBottom: 20,
    borderWidth: 1,
    borderColor: "#e5eaf1",
  },
  selectedTitle: {
    fontSize: 20,
    fontWeight: "700",
    color: "#172033",
  },
  sectionTitle: {
    fontSize: 17,
    fontWeight: "700",
    color: "#172033",
    marginBottom: 12,
  },
  variantCard: {
    backgroundColor: "#fff",
    borderRadius: 12,
    padding: 16,
    marginBottom: 10,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    borderWidth: 1,
    borderColor: "#e5eaf1",
  },
  variantTitle: {
    fontSize: 15,
    fontWeight: "600",
    color: "#172033",
  },
  variantSubtitle: {
    fontSize: 12,
    color: "#64748b",
    marginTop: 4,
  },
  stockCard: {
    backgroundColor: "#fff",
    borderRadius: 12,
    padding: 18,
    marginBottom: 12,
    borderWidth: 1,
    borderColor: "#e5eaf1",
  },
  storeName: {
    fontSize: 16,
    fontWeight: "700",
    color: "#172033",
  },
  storeAddress: {
    fontSize: 13,
    color: "#64748b",
    marginTop: 5,
  },
  stockRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    marginTop: 16,
  },
  stockLabel: {
    fontSize: 14,
    color: "#475569",
  },
  stockQuantity: {
    fontSize: 22,
    fontWeight: "700",
    color: "#15803d",
  },
  outOfStock: {
    color: "#dc2626",
  },
  available: {
    color: "#15803d",
    fontWeight: "600",
    marginTop: 8,
    fontSize: 13,
  },
  unavailable: {
    color: "#dc2626",
    fontWeight: "600",
    marginTop: 8,
    fontSize: 13,
  },
  emptyText: {
    color: "#64748b",
    fontSize: 14,
    padding: 20,
    textAlign: "center",
  },
  errorBox: {
    backgroundColor: "#fef2f2",
    borderWidth: 1,
    borderColor: "#fecaca",
    padding: 14,
    borderRadius: 10,
    marginBottom: 16,
  },
  errorText: {
    color: "#b91c1c",
    fontSize: 13,
  },
  retryButton: {
    marginTop: 10,
    alignSelf: "flex-start",
  },
  retryText: {
    color: "#2563eb",
    fontWeight: "700",
  },
});
