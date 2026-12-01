import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { HashRouter, MemoryRouter } from "react-router-dom";
import "./styles.css";
import { App } from "./App";

// Local files have different History API permissions across browsers.
const Router = window.location.protocol === "file:" ? MemoryRouter : HashRouter;
createRoot(document.getElementById("root")!).render(
  <StrictMode><Router><App /></Router></StrictMode>,
);
