import { loadFont as loadPlex } from "@remotion/google-fonts/IBMPlexSans";
import { loadFont as loadSerif } from "@remotion/google-fonts/SourceSerif4";

// Sama dengan token aplikasi (docs/design/README.md §4: "kertas & tinta").
export const C = {
  paper: "#f6f4ee",
  surface: "#ffffff",
  ink: "#1d1f24",
  muted: "#5e5b53",
  line: "#e4dfd3",
  brand: "#1e5b46",
  brandSoft: "#e2ede6",
  warn: "#8a3a12",
  warnSoft: "#f6e7d8",
};

export const SANS = loadPlex("normal", { weights: ["400", "500", "600"], subsets: ["latin"] }).fontFamily;
export const SERIF = loadSerif("normal", { weights: ["500", "600"], subsets: ["latin"] }).fontFamily;
