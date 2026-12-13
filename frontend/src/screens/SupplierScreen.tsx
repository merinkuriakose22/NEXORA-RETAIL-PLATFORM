import React, { useState } from "react";
import { ScrollView, Text, TextInput, StyleSheet, View } from "react-native";
import { api } from "../api";
import PrimaryButton from "../components/PrimaryButton";

export default function SupplierScreen() {
  const [supplierName, setSupplierName] = useState("Demo Supplier");
  const [email, setEmail] = useState("");
  const [supplierId, setSupplierId] = useState("");
  const [storeId, setStoreId] = useState("1");
  const [poNumber, setPoNumber] = useState(`PO-${Date.now().toString().slice(-6)}`);
  const [sku, setSku] = useState("TS-BLK-M-001");
  const [expected, setExpected] = useState("5");
  const [poId, setPoId] = useState("");
  const [shipmentRef, setShipmentRef] = useState(`SHIP-${Date.now().toString().slice(-6)}`);
  const [received, setReceived] = useState("5");
  const [damaged, setDamaged] = useState("0");
  const [shipmentId, setShipmentId] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  async function run(fn: () => Promise<any>, success: (r:any)=>void) {
    try { setBusy(true); const r = await fn(); success(r); setMessage("Completed successfully."); }
    catch (e:any) { setMessage(e.message || "Request failed"); }
    finally { setBusy(false); }
  }
  return <ScrollView style={styles.container}>
    <Text style={styles.heading}>Supplier & Goods Receiving</Text>
    <Text style={styles.label}>1. Create supplier</Text>
    <TextInput style={styles.input} value={supplierName} onChangeText={setSupplierName} placeholder="Supplier name"/>
    <TextInput style={styles.input} value={email} onChangeText={setEmail} placeholder="Contact email"/>
    <PrimaryButton title="Create Supplier" loading={busy} onPress={()=>run(()=>api.createSupplier({name:supplierName,contact_email:email||null}),r=>setSupplierId(String(r.id)))}/>
    {!!supplierId && <Text>Supplier ID: {supplierId}</Text>}
    <Text style={styles.label}>2. Create purchase order</Text>
    <TextInput style={styles.input} value={storeId} onChangeText={setStoreId} placeholder="Store ID" keyboardType="numeric"/>
    <TextInput style={styles.input} value={poNumber} onChangeText={setPoNumber} placeholder="PO number"/>
    <TextInput style={styles.input} value={sku} onChangeText={setSku} placeholder="Existing SKU"/>
    <TextInput style={styles.input} value={expected} onChangeText={setExpected} placeholder="Expected quantity" keyboardType="numeric"/>
    <PrimaryButton title="Create Purchase Order" loading={busy} onPress={()=>run(()=>api.createPurchaseOrder({po_number:poNumber,supplier_id:Number(supplierId),store_id:Number(storeId),items:[{sku,expected_quantity:Number(expected)}]}),r=>setPoId(String(r.id)))}/>
    {!!poId && <Text>Purchase order ID: {poId}</Text>}
    <Text style={styles.label}>3. Register supplier shipment</Text>
    <TextInput style={styles.input} value={shipmentRef} onChangeText={setShipmentRef} placeholder="Shipment reference"/>
    <TextInput style={styles.input} value={received} onChangeText={setReceived} placeholder="Received quantity" keyboardType="numeric"/>
    <TextInput style={styles.input} value={damaged} onChangeText={setDamaged} placeholder="Damaged quantity" keyboardType="numeric"/>
    <PrimaryButton title="Create Shipment" loading={busy} onPress={()=>run(()=>api.createShipment({shipment_reference:shipmentRef,purchase_order_id:Number(poId),items:[{sku,received_quantity:Number(received),damaged_quantity:Number(damaged)}]}),r=>setShipmentId(String(r.id)))}/>
    {!!shipmentId && <Text>Shipment ID: {shipmentId}</Text>}
    <Text style={styles.label}>4. Verify then receive</Text>
    <PrimaryButton title="Verify Shipment" loading={busy} onPress={()=>run(()=>api.verifyShipment(Number(shipmentId)),r=>setMessage(JSON.stringify(r)))}/>
    <PrimaryButton title="Receive Verified Shipment" loading={busy} onPress={()=>run(()=>api.receiveShipment(Number(shipmentId),`receive-${shipmentId}-${Date.now()}`),r=>setMessage(JSON.stringify(r)))}/>
    <Text style={styles.message}>{message}</Text>
  </ScrollView>;
}
const styles=StyleSheet.create({container:{flex:1,padding:18,backgroundColor:"#f8fafc"},heading:{fontSize:24,fontWeight:"bold",marginBottom:14},label:{fontWeight:"bold",fontSize:17,marginTop:18,marginBottom:7},input:{backgroundColor:"white",borderWidth:1,borderColor:"#cbd5e1",borderRadius:8,padding:12,marginVertical:5},message:{marginVertical:20,color:"#1e3a8a"}});
