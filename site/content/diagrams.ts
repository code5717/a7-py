// HTML-only figures follow these Markdown headings. The twins carry the textual examples.
type DiagramSlot = {
  heading: string;
  visual: "pipeline" | "slice" | "lifetime" | "status";
};
export const diagramSlots: Record<string, DiagramSlot> = {
  compiler: { heading: "pipeline", visual: "pipeline" },
  "language/arrays-strings": { heading: "array-storage", visual: "slice" },
  "language/memory": { heading: "reference-access", visual: "lifetime" },
  status: { heading: "current-surface", visual: "status" },
};
