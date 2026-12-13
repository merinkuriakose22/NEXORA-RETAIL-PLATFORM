
import React, { useEffect, useState } from "react";

import {
  View,
  Text,
  Pressable,
  StyleSheet,
  ScrollView,
  useWindowDimensions,
  ActivityIndicator,
} from "react-native";

import { StatusBar } from "expo-status-bar";
import { MaterialCommunityIcons } from "@expo/vector-icons";

import AuthScreen from "./src/AuthScreen";
import {
  AuthUser,
  restoreSession,
  logout,
} from "./src/auth";

import StoreCatalogMFE from "./src/mfes/store-catalog";
import CurbsidePickupMFE from "./src/mfes/curbside-pickup";
import PackageCheckMFE from "./src/mfes/package-check";
import ExchangeMFE from "./src/mfes/exchange";

import InventoryScreen from "./src/screens/InventoryScreen";
import ReservationScreen from "./src/screens/ReservationScreen";
import StaffScreen from "./src/screens/StaffScreen";
import SupplierScreen from "./src/screens/SupplierScreen";
import ChatScreen from "./src/screens/ChatScreen";

const COLORS = {
  navy: "#101B2D",
  navyLight: "#1B2B42",
  teal: "#0D9488",
  tealLight: "#CCFBF1",
  background: "#F4F7FB",
  white: "#FFFFFF",
  text: "#172033",
  muted: "#788397",
  border: "#E7ECF2",
  sidebarText: "#AAB6C7",
  danger: "#DC2626",
};

type NavigationItem = {
  id: string;
  label: string;
  icon: string;
};

const customerItems: NavigationItem[] = [
  {
    id: "catalog",
    label: "Store Catalog",
    icon: "storefront-outline",
  },
  {
    id: "pickup",
    label: "Curbside Pickup",
    icon: "car-outline",
  },
  {
    id: "package",
    label: "Package Check",
    icon: "package-variant-closed-check",
  },
  {
    id: "exchange",
    label: "Exchange",
    icon: "swap-horizontal",
  },
];

const operationsItems: NavigationItem[] = [
  {
    id: "inventory",
    label: "Inventory",
    icon: "view-grid-outline",
  },
  {
    id: "reservation",
    label: "Reservations",
    icon: "calendar-check-outline",
  },
  {
    id: "staff",
    label: "Staff Dashboard",
    icon: "account-group-outline",
  },
  {
    id: "supplier",
    label: "Suppliers",
    icon: "truck-outline",
  },
  {
    id: "chat",
    label: "AI Assistant",
    icon: "robot-outline",
  },
];

const pageInfo: Record<
  string,
  { title: string; subtitle: string }
> = {
  catalog: {
    title: "Store Catalog",
    subtitle: "Browse products and check store availability.",
  },
  pickup: {
    title: "Curbside Pickup",
    subtitle: "Manage customer pickup orders.",
  },
  package: {
    title: "Package Verification",
    subtitle: "Verify products before package approval.",
  },
  exchange: {
    title: "Exchange Management",
    subtitle: "Manage product exchange requests.",
  },
  inventory: {
    title: "Inventory Management",
    subtitle: "Monitor stock across retail stores.",
  },
  reservation: {
    title: "Reservations",
    subtitle: "Manage customer product reservations.",
  },
  staff: {
    title: "Staff Dashboard",
    subtitle: "Monitor retail operations.",
  },
  supplier: {
    title: "Supplier Management",
    subtitle: "Manage suppliers and purchase orders.",
  },
  chat: {
    title: "NEXORA AI Assistant",
    subtitle: "Coordinate retail operations with AI agents.",
  },
};

export default function App() {
  const [screen, setScreen] = useState("catalog");

  const [user, setUser] = useState<AuthUser | null>(null);

  const [checkingSession, setCheckingSession] = useState(true);

  const [loggingOut, setLoggingOut] = useState(false);

  const { width } = useWindowDimensions();

  const isDesktop = width >= 900;

  const isCustomer = user?.role === "customer";

  const availableItems =
    user?.role === "customer"
      ? customerItems
      : user?.role === "worker"
        ? operationsItems
        : [...customerItems, ...operationsItems];

  const activePage =
    pageInfo[screen] || pageInfo.catalog;

  useEffect(() => {
    let mounted = true;

    async function checkSession() {
      try {
        const savedUser = await restoreSession();

        if (!mounted) return;

        if (savedUser) {
          setUser(savedUser);

          setScreen(
            savedUser.role === "customer"
              ? "catalog"
              : "inventory"
          );
        }
      } catch (error) {
        console.error("Session restoration failed:", error);
      } finally {
        if (mounted) {
          setCheckingSession(false);
        }
      }
    }

    checkSession();

    return () => {
      mounted = false;
    };
  }, []);

  function handleAuthenticated(loggedInUser: AuthUser) {
    setUser(loggedInUser);

    setScreen(
      loggedInUser.role === "customer"
        ? "catalog"
        : "inventory"
    );
  }

  async function handleLogout() {
    if (loggingOut) return;

    setLoggingOut(true);

    try {
      await logout();
    } catch (error) {
      console.error("Logout error:", error);
    } finally {
      setUser(null);
      setScreen("catalog");
      setLoggingOut(false);
    }
  }

  function renderScreen() {
    switch (screen) {
      case "catalog":
        return (
          <StoreCatalogMFE navigate={setScreen} />
        );

      case "pickup":
        return <CurbsidePickupMFE />;

      case "package":
        return <PackageCheckMFE />;

      case "exchange":
        return <ExchangeMFE />;

      case "inventory":
        return <InventoryScreen />;

      case "reservation":
        return <ReservationScreen />;

      case "staff":
        return <StaffScreen />;

      case "supplier":
        return <SupplierScreen />;

      case "chat":
        return <ChatScreen />;

      default:
        return (
          <StoreCatalogMFE navigate={setScreen} />
        );
    }
  }

  function renderNavItem(item: NavigationItem) {
    const active = screen === item.id;

    return (
      <Pressable
        key={item.id}
        onPress={() => setScreen(item.id)}
        style={[
          styles.navItem,
          active && styles.navItemActive,
        ]}
      >
        <MaterialCommunityIcons
          name={item.icon as any}
          size={21}
          color={active ? COLORS.white : COLORS.sidebarText}
        />

        <Text
          style={[
            styles.navText,
            active && styles.navTextActive,
          ]}
        >
          {item.label}
        </Text>
      </Pressable>
    );
  }

  function renderSidebar() {
    return (
      <View style={styles.sidebar}>
        <View style={styles.brandContainer}>
          <View style={styles.brandIcon}>
            <MaterialCommunityIcons
              name="shopping-outline"
              size={25}
              color={COLORS.white}
            />
          </View>

          <View>
            <Text style={styles.brandName}>
              NEXORA
            </Text>

            <Text style={styles.brandSubtitle}>
              RETAIL INTELLIGENCE
            </Text>
          </View>
        </View>

        <View style={styles.profileContainer}>
          <View style={styles.avatar}>
            <MaterialCommunityIcons
              name={
                isCustomer
                  ? "account-outline"
                  : user?.role === "supervisor"
                    ? "shield-account-outline"
                    : "account-tie-outline"
              }
              size={23}
              color={COLORS.white}
            />
          </View>

          <View style={{ flex: 1 }}>
            <Text style={styles.profileName}>
              {user?.username}
            </Text>

            <Text style={styles.profileRole}>
              {user?.role?.toUpperCase()}
            </Text>
          </View>
        </View>

        <ScrollView
          showsVerticalScrollIndicator={false}
          style={styles.sidebarScroll}
        >
          <Text style={styles.sectionLabel}>
            {isCustomer ? "CUSTOMER" : "WORKSPACE"}
          </Text>

          {availableItems.map(renderNavItem)}
        </ScrollView>

        <View style={styles.sidebarFooter}>
          <Text style={styles.footerText}>
            NEXORA RETAIL PLATFORM
          </Text>

          <Text style={styles.footerVersion}>
            Version 1.0.0
          </Text>
        </View>
      </View>
    );
  }

  function renderMobileNav() {
    return (
      <View style={styles.mobileNav}>
        <ScrollView
          horizontal
          showsHorizontalScrollIndicator={false}
        >
          {availableItems.map((item) => {
            const active = screen === item.id;

            return (
              <Pressable
                key={item.id}
                onPress={() => setScreen(item.id)}
                style={[
                  styles.mobileNavItem,
                  active && styles.mobileNavItemActive,
                ]}
              >
                <MaterialCommunityIcons
                  name={item.icon as any}
                  size={20}
                  color={
                    active
                      ? COLORS.white
                      : COLORS.muted
                  }
                />

                <Text
                  style={[
                    styles.mobileNavText,
                    active && styles.mobileNavTextActive,
                  ]}
                >
                  {item.label}
                </Text>
              </Pressable>
            );
          })}
        </ScrollView>
      </View>
    );
  }

  if (checkingSession) {
    return (
      <View style={styles.loadingContainer}>
        <ActivityIndicator
          size="large"
          color={COLORS.teal}
        />

        <Text style={styles.loadingText}>
          Loading NEXORA...
        </Text>
      </View>
    );
  }

  if (!user) {
    return (
      <>
        <StatusBar style="dark" />

        <AuthScreen
          onAuthenticated={handleAuthenticated}
        />
      </>
    );
  }

  return (
    <View style={styles.appContainer}>
      <StatusBar style="light" />

      {isDesktop && renderSidebar()}

      <View style={styles.mainContainer}>
        <View style={styles.topbar}>
          {!isDesktop && (
            <View style={styles.mobileBrand}>
              <Text style={styles.mobileBrandText}>
                NEXORA
              </Text>
            </View>
          )}

          {isDesktop && (
            <View>
              <Text style={styles.topbarTitle}>
                Retail Operations
              </Text>

              <Text style={styles.topbarSubtitle}>
                Intelligent retail management platform
              </Text>
            </View>
          )}

          <View style={styles.topbarRight}>
            <View style={styles.onlineIndicator}>
              <View style={styles.onlineDot} />

              <Text style={styles.onlineText}>
                {user.role}
              </Text>
            </View>

            <Pressable
              onPress={handleLogout}
              disabled={loggingOut}
              style={styles.logoutButton}
            >
              {loggingOut ? (
                <ActivityIndicator
                  size="small"
                  color={COLORS.white}
                />
              ) : (
                <MaterialCommunityIcons
                  name="logout"
                  size={19}
                  color={COLORS.white}
                />
              )}

              {isDesktop && (
                <Text style={styles.logoutText}>
                  Logout
                </Text>
              )}
            </Pressable>
          </View>
        </View>

        {!isDesktop && renderMobileNav()}

        <ScrollView
          style={styles.contentScroll}
          contentContainerStyle={styles.contentContainer}
          showsVerticalScrollIndicator={false}
        >
          <View style={styles.pageHeader}>
            <View>
              <Text style={styles.pageTitle}>
                {activePage.title}
              </Text>

              <Text style={styles.pageSubtitle}>
                {activePage.subtitle}
              </Text>
            </View>
          </View>

          <View style={styles.contentCard}>
            {renderScreen()}
          </View>

          <View style={styles.mainFooter}>
            <Text style={styles.mainFooterText}>
              NEXORA Intelligent Retail Platform
            </Text>
          </View>
        </ScrollView>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  appContainer: {
    flex: 1,
    flexDirection: "row",
    backgroundColor: COLORS.background,
  },

  sidebar: {
    width: 255,
    backgroundColor: COLORS.navy,
    paddingTop: 27,
    paddingHorizontal: 18,
  },

  brandContainer: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    paddingHorizontal: 8,
    marginBottom: 30,
  },

  brandIcon: {
    width: 43,
    height: 43,
    borderRadius: 12,
    backgroundColor: COLORS.teal,
    alignItems: "center",
    justifyContent: "center",
  },

  brandName: {
    color: COLORS.white,
    fontSize: 21,
    fontWeight: "900",
    letterSpacing: 1.5,
  },

  brandSubtitle: {
    color: COLORS.sidebarText,
    fontSize: 9,
    fontWeight: "700",
    letterSpacing: 1.2,
    marginTop: 3,
  },

  profileContainer: {
    flexDirection: "row",
    alignItems: "center",
    padding: 12,
    backgroundColor: COLORS.navyLight,
    borderRadius: 12,
    marginBottom: 27,
    gap: 11,
  },

  avatar: {
    width: 38,
    height: 38,
    borderRadius: 11,
    backgroundColor: COLORS.teal,
    alignItems: "center",
    justifyContent: "center",
  },

  profileName: {
    color: COLORS.white,
    fontWeight: "800",
    fontSize: 13,
  },

  profileRole: {
    color: COLORS.sidebarText,
    fontSize: 10,
    fontWeight: "700",
    marginTop: 4,
  },

  sidebarScroll: {
    flex: 1,
  },

  sectionLabel: {
    color: COLORS.sidebarText,
    fontSize: 10,
    fontWeight: "800",
    letterSpacing: 1.4,
    marginBottom: 12,
    marginLeft: 9,
  },

  navItem: {
    flexDirection: "row",
    alignItems: "center",
    paddingVertical: 13,
    paddingHorizontal: 12,
    borderRadius: 9,
    marginBottom: 5,
    gap: 12,
  },

  navItemActive: {
    backgroundColor: COLORS.teal,
  },

  navText: {
    color: COLORS.sidebarText,
    fontSize: 13,
    fontWeight: "600",
  },

  navTextActive: {
    color: COLORS.white,
    fontWeight: "800",
  },

  sidebarFooter: {
    borderTopWidth: 1,
    borderTopColor: "#304057",
    paddingVertical: 18,
  },

  footerText: {
    color: COLORS.sidebarText,
    fontSize: 9,
    fontWeight: "800",
    letterSpacing: 1,
  },

  footerVersion: {
    color: "#64748B",
    fontSize: 10,
    marginTop: 5,
  },

  mainContainer: {
    flex: 1,
    minWidth: 0,
  },

  topbar: {
    minHeight: 75,
    backgroundColor: COLORS.white,
    borderBottomWidth: 1,
    borderBottomColor: COLORS.border,
    paddingHorizontal: 25,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
  },

  topbarTitle: {
    fontSize: 15,
    fontWeight: "800",
    color: COLORS.text,
  },

  topbarSubtitle: {
    fontSize: 11,
    color: COLORS.muted,
    marginTop: 4,
  },

  topbarRight: {
    flexDirection: "row",
    alignItems: "center",
    gap: 14,
  },

  onlineIndicator: {
    flexDirection: "row",
    alignItems: "center",
    gap: 7,
    backgroundColor: "#F0FDFA",
    paddingHorizontal: 11,
    paddingVertical: 8,
    borderRadius: 20,
  },

  onlineDot: {
    width: 7,
    height: 7,
    borderRadius: 5,
    backgroundColor: COLORS.teal,
  },

  onlineText: {
    color: COLORS.teal,
    fontSize: 11,
    fontWeight: "800",
    textTransform: "capitalize",
  },

  logoutButton: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 7,
    backgroundColor: COLORS.navy,
    paddingHorizontal: 13,
    paddingVertical: 10,
    borderRadius: 9,
  },

  logoutText: {
    color: COLORS.white,
    fontSize: 12,
    fontWeight: "800",
  },

  mobileBrand: {
    paddingVertical: 10,
  },

  mobileBrandText: {
    fontSize: 19,
    fontWeight: "900",
    color: COLORS.navy,
    letterSpacing: 1.5,
  },

  mobileNav: {
    backgroundColor: COLORS.white,
    borderBottomWidth: 1,
    borderBottomColor: COLORS.border,
    paddingVertical: 9,
  },

  mobileNavItem: {
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    paddingHorizontal: 13,
    paddingVertical: 9,
    borderRadius: 20,
    marginHorizontal: 4,
    backgroundColor: "#F4F7FB",
  },

  mobileNavItemActive: {
    backgroundColor: COLORS.teal,
  },

  mobileNavText: {
    fontSize: 11,
    color: COLORS.muted,
    fontWeight: "700",
  },

  mobileNavTextActive: {
    color: COLORS.white,
  },

  contentScroll: {
    flex: 1,
  },

  contentContainer: {
    padding: 25,
    paddingBottom: 35,
  },

  pageHeader: {
    marginBottom: 19,
  },

  pageTitle: {
    fontSize: 24,
    fontWeight: "900",
    color: COLORS.text,
  },

  pageSubtitle: {
    fontSize: 12,
    color: COLORS.muted,
    marginTop: 6,
  },

  contentCard: {
    backgroundColor: COLORS.white,
    borderRadius: 15,
    padding: 18,
    borderWidth: 1,
    borderColor: COLORS.border,
    minHeight: 350,
  },

  mainFooter: {
    paddingVertical: 20,
    alignItems: "center",
  },

  mainFooterText: {
    fontSize: 10,
    color: COLORS.muted,
  },

  loadingContainer: {
    flex: 1,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: COLORS.background,
  },

  loadingText: {
    color: COLORS.text,
    fontSize: 13,
    fontWeight: "700",
    marginTop: 15,
  },
});
