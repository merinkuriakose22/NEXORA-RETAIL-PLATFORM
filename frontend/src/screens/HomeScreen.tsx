
import React, { useState } from "react";
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  Pressable,
} from "react-native";

type Props = {
  navigate: (screen: string) => void;
};

type Role = "client" | "worker";

const clientOptions = [
  {
    title: "Store Catalog",
    description: "Browse products and check store availability",
    screen: "inventory",
  },
  {
    title: "Reserve Stock",
    description: "Reserve an available item",
    screen: "reservation",
  },
  {
    title: "Curbside Pickup",
    description: "Notify the store when you arrive",
    screen: "pickup",
  },
  {
    title: "Exchange Item",
    description: "Request another size or colour",
    screen: "exchange",
  },
  {
    title: "AI Retail Assistant",
    description: "Ask questions about products and orders",
    screen: "chat",
  },
];

const workerOptions = [
  {
    title: "Inventory Operations",
    description: "Check and manage store inventory",
    screen: "inventory",
  },
  {
    title: "Staff Dashboard",
    description: "Manage customer arrivals and handoffs",
    screen: "staff",
  },
  {
    title: "Pre-Pack Verification",
    description: "Scan ordered items and upload individual photos",
    screen: "package-check",
  },
  {
    title: "Supplier Operations",
    description: "Manage suppliers, purchase orders and receiving",
    screen: "supplier",
  },
  {
    title: "Pickup Operations",
    description: "Process customer pickup orders",
    screen: "pickup",
  },
  {
    title: "Exchange Operations",
    description: "Process and inspect returned products",
    screen: "exchange",
  },
  {
    title: "AI Retail Assistant",
    description: "Get operational assistance",
    screen: "chat",
  },
];

export default function HomeScreen({ navigate }: Props) {
  const [role, setRole] = useState<Role>("client");

  const options =
    role === "client" ? clientOptions : workerOptions;

  return (
    <ScrollView style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.brand}>NEXORA</Text>
        <Text style={styles.heading}>RETAIL PLATFORM</Text>
        <Text style={styles.subtitle}>
          Omnichannel Retail Operations
        </Text>
      </View>

      <Text style={styles.sectionTitle}>
        Select Your Workspace
      </Text>

      <View style={styles.roleContainer}>
        <Pressable
          style={[
            styles.roleButton,
            role === "client" && styles.activeClient,
          ]}
          onPress={() => setRole("client")}
        >
          <Text
            style={[
              styles.roleTitle,
              role === "client" && styles.activeText,
            ]}
          >
            Client App
          </Text>
          <Text
            style={[
              styles.roleDescription,
              role === "client" && styles.activeText,
            ]}
          >
            Customer experience
          </Text>
        </Pressable>

        <Pressable
          style={[
            styles.roleButton,
            role === "worker" && styles.activeWorker,
          ]}
          onPress={() => setRole("worker")}
        >
          <Text
            style={[
              styles.roleTitle,
              role === "worker" && styles.activeText,
            ]}
          >
            Worker App
          </Text>
          <Text
            style={[
              styles.roleDescription,
              role === "worker" && styles.activeText,
            ]}
          >
            Store operations
          </Text>
        </Pressable>
      </View>

      <Text style={styles.sectionTitle}>
        {role === "client"
          ? "CUSTOMER EXPERIENCE"
          : "STORE OPERATIONS"}
      </Text>

      {options.map((item) => (
        <Pressable
          key={item.screen + item.title}
          style={styles.card}
          onPress={() => navigate(item.screen)}
        >
          <Text style={styles.cardTitle}>
            {item.title}
          </Text>
          <Text style={styles.description}>
            {item.description}
          </Text>
          <Text style={styles.openText}>
            Open workspace →
          </Text>
        </Pressable>
      ))}

      <View style={styles.agentPanel}>
        <Text style={styles.agentHeading}>
          SUPERVISOR AGENT
        </Text>
        <Text style={styles.agentDescription}>
          Coordinates the four AI agents through the
          shared backend.
        </Text>

        {[
          "Inventory Agent",
          "Pickup Agent",
          "Exchange Agent",
          "Shipment Agent",
        ].map((agent) => (
          <View key={agent} style={styles.agentRow}>
            <View style={styles.agentDot} />
            <Text style={styles.agentText}>{agent}</Text>
          </View>
        ))}
      </View>

      <Text style={styles.footer}>
        NEXORA • Shared Retail Workspace
      </Text>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: "#f8fafc",
    padding: 20,
  },
  header: {
    marginTop: 35,
    marginBottom: 25,
  },
  brand: {
    fontSize: 15,
    fontWeight: "800",
    letterSpacing: 4,
    color: "#2563eb",
  },
  heading: {
    fontSize: 29,
    fontWeight: "900",
    color: "#172554",
    marginTop: 5,
  },
  subtitle: {
    color: "#64748b",
    marginTop: 6,
  },
  sectionTitle: {
    fontSize: 13,
    fontWeight: "800",
    color: "#475569",
    letterSpacing: 1,
    marginBottom: 12,
    marginTop: 12,
  },
  roleContainer: {
    flexDirection: "row",
    gap: 12,
    marginBottom: 22,
  },
  roleButton: {
    flex: 1,
    padding: 16,
    backgroundColor: "#ffffff",
    borderRadius: 12,
    borderWidth: 1,
    borderColor: "#e2e8f0",
  },
  activeClient: {
    backgroundColor: "#1d4ed8",
    borderColor: "#1d4ed8",
  },
  activeWorker: {
    backgroundColor: "#047857",
    borderColor: "#047857",
  },
  roleTitle: {
    fontSize: 17,
    fontWeight: "800",
    color: "#172554",
  },
  roleDescription: {
    fontSize: 12,
    color: "#64748b",
    marginTop: 5,
  },
  activeText: {
    color: "#ffffff",
  },
  card: {
    backgroundColor: "#ffffff",
    padding: 18,
    marginBottom: 12,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: "#e2e8f0",
  },
  cardTitle: {
    fontSize: 17,
    fontWeight: "800",
    color: "#172554",
  },
  description: {
    color: "#64748b",
    marginTop: 6,
    fontSize: 13,
  },
  openText: {
    color: "#2563eb",
    fontWeight: "700",
    marginTop: 12,
  },
  agentPanel: {
    backgroundColor: "#172554",
    padding: 20,
    borderRadius: 14,
    marginTop: 15,
  },
  agentHeading: {
    color: "#ffffff",
    fontSize: 16,
    fontWeight: "900",
    marginBottom: 8,
  },
  agentDescription: {
    color: "#cbd5e1",
    fontSize: 13,
    marginBottom: 14,
  },
  agentRow: {
    flexDirection: "row",
    alignItems: "center",
    marginTop: 9,
  },
  agentDot: {
    width: 8,
    height: 8,
    borderRadius: 4,
    backgroundColor: "#34d399",
    marginRight: 10,
  },
  agentText: {
    color: "#ffffff",
    fontSize: 13,
  },
  footer: {
    textAlign: "center",
    color: "#94a3b8",
    marginVertical: 25,
    fontSize: 12,
  },
});
