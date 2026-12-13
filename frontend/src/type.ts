export type Store = { id: number; name: string; city?: string; address?: string };
export type InventoryResult = {
  store_id: number; store_name: string; store_address?: string; product_name?: string;
  brand?: string; barcode?: string; variant_id: number; sku: string; size?: string; colour?: string;
  on_hand?: number; reserved?: number; quantity_available: number;
};
export type Reservation = { id: number; hold_code: string; order_code: string; expires_at: string; status: string };
export type Exchange = { id: number; exchange_code: string; qr_token: string; expires_at: string };
export type Pickup = { id: number; order_code: string; status: string; parking_bay: string };
export type APIResponse<T> = { success?: boolean; message?: string; data?: T };
