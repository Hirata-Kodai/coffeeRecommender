import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "@fontsource/kaisei-tokumin/japanese-700.css";
import "@fontsource/kaisei-tokumin/latin-700.css";
import "@fontsource/kaisei-tokumin/japanese-800.css";
import "@fontsource/kaisei-tokumin/latin-800.css";
import "@fontsource/zen-kaku-gothic-new/japanese-500.css";
import "@fontsource/zen-kaku-gothic-new/japanese-700.css";
import "@fontsource/zen-kaku-gothic-new/latin-500.css";
import "@fontsource/zen-kaku-gothic-new/latin-700.css";
import "./styles.css";
import { App } from "./App";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
