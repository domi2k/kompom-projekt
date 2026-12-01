import { createRoot } from "react-dom/client";
import { App } from "./App";
import "./index.css";

// StrictMode is intentionally not used: its double effect invocation makes
// drei's <Html> lose the first label portal in React 19.
createRoot(document.getElementById("root")!).render(<App />);
