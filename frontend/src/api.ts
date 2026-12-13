
import AsyncStorage from "@react-native-async-storage/async-storage";

declare const process: {
  env: {
    EXPO_PUBLIC_API_URL?: string;
  };
};

const API_BASE_URL =
  process.env.EXPO_PUBLIC_API_URL || "http://127.0.0.1:8000";

const TOKEN_KEY = "nexora_auth_token";

// ============================================================
// COMMON REQUEST HANDLER
// ============================================================

async function request<T = any>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const isFormData =
    typeof FormData !== "undefined" &&
    options.body instanceof FormData;

  const token = await AsyncStorage.getItem(TOKEN_KEY);

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers: {
      ...(isFormData
        ? {}
        : { "Content-Type": "application/json" }),

      ...(token
        ? { Authorization: `Bearer ${token}` }
        : {}),

      ...options.headers,
    },
  });

  const raw = await response.text();

  let result: any = {};

  try {
    result = raw ? JSON.parse(raw) : {};
  } catch {
    result = { detail: raw };
  }

  if (!response.ok) {
    const detail =
      result.detail ||
      result.message ||
      `Request failed (${response.status})`;

    throw new Error(
      typeof detail === "string"
        ? detail
        : JSON.stringify(detail)
    );
  }

  return result as T;
}

// ============================================================
// HTTP HELPERS
// ============================================================

const post = (
  path: string,
  payload: unknown = {}
) =>
  request(path, {
    method: "POST",
    body: JSON.stringify(payload),
  });

const encoded = (value: string | number) =>
  encodeURIComponent(String(value));

// ============================================================
// API
// ============================================================

export const api = {
  // ----------------------------------------------------------
  // GENERAL
  // ----------------------------------------------------------

  health: () =>
    request("/health"),

  stores: () =>
    request("/api/stores"),

  products: () =>
    request("/api/products"),

  variants: () =>
    request("/api/variants"),

  inventory: (variantId?: number) =>
    request(
      `/api/inventory${
        variantId
          ? `?variant_id=${variantId}`
          : ""
      }`
    ),

  // ----------------------------------------------------------
  // AUTHENTICATION
  // ----------------------------------------------------------

  // Authentication is handled by auth_routes.py.
  // These methods use username/password sessions.

  login: (username: string, password: string) =>
    post("/api/auth/login", {
      username,
      password,
    }),

  register: (username: string, password: string) =>
    post("/api/auth/register", {
      username,
      password,
    }),

  currentUser: () =>
    request("/api/auth/me"),

  logout: async () => {
    try {
      return await post("/api/auth/logout", {});
    } finally {
      await AsyncStorage.removeItem(TOKEN_KEY);
    }
  },

  // Save the token returned by successful login.
  saveToken: (token: string) =>
    AsyncStorage.setItem(TOKEN_KEY, token),

  getToken: () =>
    AsyncStorage.getItem(TOKEN_KEY),

  clearToken: () =>
    AsyncStorage.removeItem(TOKEN_KEY),

  // ----------------------------------------------------------
  // RESERVATIONS
  // ----------------------------------------------------------

  reserve: (payload: {
    store_id: number;
    variant_id: number;
    quantity: number;
    hold_minutes?: number;
  }) =>
    post("/api/reservations", payload),

  createReservation: (payload: {
    store_id: number;
    variant_id: number;
    quantity: number;
    hold_minutes?: number;
  }) =>
    post("/api/reservations", payload),

  cancelReservation: (
    holdId: string | number
  ) =>
    post(
      `/api/reservations/${encoded(holdId)}/cancel`,
      {}
    ),

  // ----------------------------------------------------------
  // ORDERS
  // ----------------------------------------------------------

  orderDetails: (orderCode: string) =>
    request(
      `/api/orders/${encoded(orderCode)}`
    ),

  // ----------------------------------------------------------
  // CUSTOMER PICKUP
  // ----------------------------------------------------------

  // Fetch authenticated customer's eligible pickup orders.
  pickupOrders: () =>
    request("/api/pickups/mine"),

  // Alias for screens using another method name.
  myPickupOrders: () =>
    request("/api/pickups/mine"),

  // Customer registers arrival at the store.
  arrive: (payload: {
    order_code: string;
    parking_bay: string;
    vehicle_make?: string;
    vehicle_model?: string;
    vehicle_colour?: string;
    vehicle_registration?: string;
  }) =>
    post("/api/pickups/arrive", payload),

  pickupArrive: (payload: {
    order_code: string;
    parking_bay: string;
    vehicle_make?: string;
    vehicle_model?: string;
    vehicle_colour?: string;
    vehicle_registration?: string;
  }) =>
    post("/api/pickups/arrive", payload),

  // Customer confirms that the items have been received.
  confirmPickupReceipt: (
    orderCode: string
  ) =>
    post(
      `/api/pickups/${encoded(orderCode)}/customer-confirm`,
      {}
    ),

  confirmCustomerPickup: (
    orderCode: string
  ) =>
    post(
      `/api/pickups/${encoded(orderCode)}/customer-confirm`,
      {}
    ),

  // ----------------------------------------------------------
  // WORKER PICKUP
  // ----------------------------------------------------------

  // Fetch active customer arrivals.
  activePickups: () =>
    request("/api/pickups/active"),

  // Worker submits scanned item barcodes.
  scanPickup: (
    orderCode: string,
    payload: {
      items: {
        barcode: string;
      }[];
    }
  ) =>
    post(
      `/api/pickups/${encoded(orderCode)}/scan`,
      payload
    ),

  pickupScan: (
    orderCode: string,
    payload: {
      items: {
        barcode: string;
      }[];
    }
  ) =>
    post(
      `/api/pickups/${encoded(orderCode)}/scan`,
      payload
    ),

  // Worker confirms physical handoff.
  completePickup: (
    orderCode: string,
    payload: {
      staff_confirmed_physical_handoff: boolean;
    }
  ) =>
    post(
      `/api/pickups/${encoded(orderCode)}/complete`,
      payload
    ),

  pickupComplete: (
    orderCode: string,
    payload: {
      staff_confirmed_physical_handoff: boolean;
    }
  ) =>
    post(
      `/api/pickups/${encoded(orderCode)}/complete`,
      payload
    ),

  // ----------------------------------------------------------
  // CUSTOMER EXCHANGES
  // ----------------------------------------------------------

  createExchange: (payload: {
    order_code: string;
    replacement_store_id: number;
    items: {
      original_variant_id: number;
      replacement_variant_id: number;
      quantity: number;
    }[];
  }) =>
    post("/api/exchanges", payload),

  // ----------------------------------------------------------
  // WORKER EXCHANGES
  // ----------------------------------------------------------

  scanExchange: (payload: {
    qr_token: string;
  }) =>
    post("/api/exchanges/scan", payload),

  exchangeScan: (payload: {
    qr_token: string;
  }) =>
    post("/api/exchanges/scan", payload),

  inspectExchange: (
    exchangeId: string | number,
    payload: {
      accepted: boolean;
      inspection_notes?: string;
    }
  ) =>
    post(
      `/api/exchanges/${encoded(exchangeId)}/inspect`,
      payload
    ),

  completeExchange: (
    exchangeId: string | number,
    payload: {
      confirmed: boolean;
    } = { confirmed: false }
  ) =>
    post(
      `/api/exchanges/${encoded(exchangeId)}/complete`,
      payload
    ),

  // ----------------------------------------------------------
  // SUPPLIERS
  // ----------------------------------------------------------

  createSupplier: (payload: unknown) =>
    post("/api/suppliers", payload),

  addSupplier: (payload: unknown) =>
    post("/api/suppliers", payload),

  // ----------------------------------------------------------
  // PURCHASE ORDERS
  // ----------------------------------------------------------

  createPurchaseOrder: (payload: unknown) =>
    post("/api/purchase-orders", payload),

  addPurchaseOrder: (payload: unknown) =>
    post("/api/purchase-orders", payload),

  // ----------------------------------------------------------
  // SHIPMENTS
  // ----------------------------------------------------------

  createShipment: (payload: unknown) =>
    post("/api/shipments", payload),

  addShipment: (payload: unknown) =>
    post("/api/shipments", payload),

  verifyShipment: (
    shipmentId: string | number,
    payload: unknown = {}
  ) =>
    post(
      `/api/shipments/${encoded(shipmentId)}/verify`,
      payload
    ),

  receiveShipment: (
    shipmentId: string | number,
    payload: unknown = {}
  ) =>
    post(
      `/api/shipments/${encoded(shipmentId)}/receive`,
      payload
    ),

  // ----------------------------------------------------------
  // PRE-PACK
  // ----------------------------------------------------------

  prepackOrder: (orderCode: string) =>
    request(
      `/api/prepack/orders/${encoded(orderCode)}`
    ),

  verifyPrepackUnit: (
    orderCode: string,
    formData: FormData
  ) =>
    request(
      `/api/prepack/orders/${encoded(orderCode)}/verify`,
      {
        method: "POST",
        body: formData,
      }
    ),

  prepackEvidence: (filename: string) =>
    `${API_BASE_URL}/api/prepack/evidence/${encoded(filename)}`,

  approvePrepack: (
    orderCode: string,
    staffName: string
  ) => {
    const formData = new FormData();

    formData.append("staff_name", staffName);

    return request(
      `/api/prepack/orders/${encoded(orderCode)}/approve`,
      {
        method: "POST",
        body: formData,
      }
    );
  },

  // ----------------------------------------------------------
  // AI AGENT
  // ----------------------------------------------------------

  chat: (
    sessionId: string,
    message: string
  ) =>
    post("/api/agent/chat", {
      session_id: sessionId,
      message,
    }),

  agentChat: (message: string) =>
    post("/api/agent/chat", {
      message,
    }),
};
