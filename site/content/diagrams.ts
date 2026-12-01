// Each flow styles an authored ordered list. Its literal steps remain in Markdown.
export const diagrams: Record<
  string,
  Record<string, { label: string; layout: "flow" | "pipeline" }>
> = {
  index: {
    pipeline: {
      label: "A7 source to native binary",
      layout: "flow",
    },
  },
  compiler: {
    pipeline: {
      label: "Compiler and Zig build stages",
      layout: "pipeline",
    },
  },
  "language/arrays-strings": {
    "array-storage": {
      label: "Slice view over array storage",
      layout: "flow",
    },
  },
  "language/memory": {
    "reference-access": {
      label: "Nil guard before field access and cleanup",
      layout: "flow",
    },
  },
};
