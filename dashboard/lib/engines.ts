// Shared engine metadata — single source of truth for ordering, display
// labels, and identity colors (used consistently across the leaderboard,
// dataset viewer, and charts so an engine's color always means the same
// engine everywhere on the site).

export const ENGINE_ORDER = [
  "gemini",
  "gemma",
  "chandra",
  "easyocr",
  "surya",
  "tesseract",
  "paddleocr_vl",
];

export const ENGINE_LABEL: Record<string, string> = {
  sarvam: "Sarvam",
  gemini: "Gemini",
  gemma: "Gemma",
  chandra: "Chandra",
  easyocr: "EasyOCR",
  surya: "Surya",
  tesseract: "Tesseract",
  paddleocr_vl: "PaddleOCR-VL",
};

// Resolved hex (not CSS var()) so the values are safe to use directly as SVG
// fill/stroke colors and in color-math (e.g. opacity blending) in chart code.
export const ENGINE_COLOR: Record<string, string> = {
  sarvam: "#b5527a",
  gemini: "#2a78d6",
  gemma: "#eb6834",
  chandra: "#1baf7a",
  easyocr: "#eda100",
  surya: "#e87ba4",
  tesseract: "#008300",
  paddleocr_vl: "#4a3aa7",
};

// Which technological generation each engine belongs to — surfaced on the
// leaderboard and arena standings so the three-generation span of the
// benchmark (classical → deep-learning → multimodal LLM) is visible at a
// glance, not just implied by the engine list.
export const ENGINE_GENERATION: Record<string, string> = {
  tesseract: "Classical",
  easyocr: "Deep Learning",
  surya: "Deep Learning",
  paddleocr_vl: "Deep Learning",
  gemini: "Multimodal LLM",
  gemma: "Multimodal LLM",
  chandra: "Multimodal LLM",
};
