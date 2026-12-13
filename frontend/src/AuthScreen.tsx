
import React, { useState } from "react";
import {
  View,
  Text,
  TextInput,
  Pressable,
  StyleSheet,
  ActivityIndicator,
  ScrollView,
} from "react-native";
import { login, registerCustomer, AuthUser } from "./auth";

type Props = {
  onAuthenticated: (user: AuthUser) => void;
};

export default function AuthScreen({ onAuthenticated }: Props) {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);

  async function submit() {
    setError("");
    setMessage("");

    if (!username.trim() || !password) {
      setError("Enter your username and password.");
      return;
    }

    setLoading(true);

    try {
      if (mode === "register") {
        await registerCustomer(username.trim(), password);
        setMessage("Account created. You can now log in.");
        setMode("login");
        setPassword("");
      } else {
        const user = await login(username.trim(), password);
        onAuthenticated(user);
      }
    } catch (e: any) {
      setError(e.message || "Unable to continue.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <ScrollView contentContainerStyle={styles.page}>
      <View style={styles.card}>
        <Text style={styles.brand}>NEXORA</Text>
        <Text style={styles.eyebrow}>RETAIL PLATFORM</Text>

        <Text style={styles.title}>
          {mode === "login" ? "Welcome back" : "Create your account"}
        </Text>

        <Text style={styles.subtitle}>
          {mode === "login"
            ? "Sign in to your retail workspace."
            : "Register as a customer to get started."}
        </Text>

        <Text style={styles.label}>USERNAME</Text>
        <TextInput
          style={styles.input}
          value={username}
          onChangeText={setUsername}
          placeholder="Enter username"
          autoCapitalize="none"
          autoCorrect={false}
        />

        <Text style={styles.label}>PASSWORD</Text>
        <TextInput
          style={styles.input}
          value={password}
          onChangeText={setPassword}
          placeholder="At least 8 characters"
          secureTextEntry
          autoCapitalize="none"
        />

        {!!error && <Text style={styles.error}>{error}</Text>}
        {!!message && <Text style={styles.success}>{message}</Text>}

        <Pressable
          style={[styles.button, loading && styles.disabled]}
          onPress={submit}
          disabled={loading}
        >
          {loading ? (
            <ActivityIndicator color="#FFFFFF" />
          ) : (
            <Text style={styles.buttonText}>
              {mode === "login" ? "SIGN IN" : "CREATE CUSTOMER ACCOUNT"}
            </Text>
          )}
        </Pressable>

        <Pressable
          onPress={() => {
            setMode(mode === "login" ? "register" : "login");
            setError("");
            setMessage("");
          }}
          style={styles.switch}
        >
          <Text style={styles.switchText}>
            {mode === "login"
              ? "New customer? Create an account"
              : "Already registered? Sign in"}
          </Text>
        </Pressable>

        <Text style={styles.note}>
          Staff and supervisor accounts must be created by an authorised
          administrator. They cannot register through customer registration.
        </Text>
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  page: {
    flexGrow: 1,
    justifyContent: "center",
    alignItems: "center",
    backgroundColor: "#F1F5F9",
    padding: 22,
  },
  card: {
    width: "100%",
    maxWidth: 430,
    backgroundColor: "#FFFFFF",
    borderRadius: 18,
    padding: 30,
    borderWidth: 1,
    borderColor: "#E2E8F0",
  },
  brand: {
    fontSize: 29,
    fontWeight: "900",
    color: "#0D9488",
    letterSpacing: 3,
  },
  eyebrow: {
    fontSize: 10,
    fontWeight: "800",
    letterSpacing: 2,
    color: "#64748B",
    marginTop: 4,
  },
  title: {
    fontSize: 25,
    fontWeight: "800",
    color: "#172033",
    marginTop: 35,
  },
  subtitle: {
    fontSize: 13,
    color: "#64748B",
    marginTop: 8,
    marginBottom: 27,
  },
  label: {
    fontSize: 10,
    fontWeight: "800",
    color: "#475569",
    letterSpacing: 1,
    marginBottom: 8,
    marginTop: 13,
  },
  input: {
    height: 48,
    borderWidth: 1,
    borderColor: "#CBD5E1",
    borderRadius: 9,
    paddingHorizontal: 13,
    fontSize: 14,
    color: "#172033",
    backgroundColor: "#FFFFFF",
  },
  button: {
    height: 49,
    backgroundColor: "#0D9488",
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 9,
    marginTop: 25,
  },
  disabled: {
    opacity: 0.6,
  },
  buttonText: {
    color: "#FFFFFF",
    fontWeight: "900",
    fontSize: 12,
    letterSpacing: 1,
  },
  switch: {
    alignItems: "center",
    padding: 17,
  },
  switchText: {
    color: "#0D9488",
    fontSize: 13,
    fontWeight: "700",
    textAlign: "center",
  },
  error: {
    color: "#DC2626",
    marginTop: 12,
    fontSize: 12,
  },
  success: {
    color: "#15803D",
    marginTop: 12,
    fontSize: 12,
  },
  note: {
    color: "#94A3B8",
    fontSize: 10,
    lineHeight: 16,
    textAlign: "center",
    marginTop: 8,
  },
});
