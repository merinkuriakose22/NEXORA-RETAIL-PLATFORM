import React from "react";
import HomeScreen from "../../screens/HomeScreen";

export default function StoreCatalogMFE({ navigate }: { navigate: (screen: string) => void }) {
  return <HomeScreen navigate={navigate} />;
}
