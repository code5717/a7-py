// Compile-time syntax highlighter for A7 documentation code fences.
// Iterative character scanner (zero recursion, strictly advancing index) that
// HTML-escapes every emitted slice so rendered textContent equals raw source.

const A7_KEYWORDS = new Set([
  "and",
  "as",
  "break",
  "case",
  "continue",
  "defer",
  "del",
  "else",
  "enum",
  "fall",
  "fn",
  "for",
  "if",
  "import",
  "in",
  "let",
  "match",
  "new",
  "not",
  "or",
  "pub",
  "ref",
  "ret",
  "struct",
  "union",
  "where",
  "while",
]);

const A7_TYPES = new Set([
  "bool",
  "char",
  "f32",
  "f64",
  "float",
  "i8",
  "i16",
  "i32",
  "i64",
  "int",
  "isize",
  "string",
  "u8",
  "u16",
  "u32",
  "u64",
  "uint",
  "usize",
]);

const A7_LITERALS = new Set(["true", "false", "nil"]);

const ZIG_KEYWORDS = new Set([
  "and",
  "break",
  "comptime",
  "const",
  "continue",
  "defer",
  "else",
  "enum",
  "errdefer",
  "error",
  "extern",
  "fn",
  "for",
  "if",
  "inline",
  "or",
  "orelse",
  "pub",
  "return",
  "struct",
  "switch",
  "test",
  "try",
  "union",
  "var",
  "while",
]);

const ZIG_TYPES = new Set([
  "anyerror",
  "anytype",
  "bool",
  "f32",
  "f64",
  "i8",
  "i16",
  "i32",
  "i64",
  "isize",
  "noreturn",
  "type",
  "u8",
  "u16",
  "u32",
  "u64",
  "usize",
  "void",
]);

const ZIG_LITERALS = new Set(["true", "false", "null", "undefined"]);

function escapeHtml(text: string): string {
  return text.replace(
    /[&<>"']/g,
    (ch) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        ch
      ]!,
  );
}

function span(kind: string, text: string): string {
  return `<span class="tok-${kind}">${escapeHtml(text)}</span>`;
}

function isIdentStart(ch: string): boolean {
  return (
    (ch >= "a" && ch <= "z") ||
    (ch >= "A" && ch <= "Z") ||
    ch === "_"
  );
}

function isIdentPart(ch: string): boolean {
  return isIdentStart(ch) || (ch >= "0" && ch <= "9");
}

function isDigit(ch: string): boolean {
  return ch >= "0" && ch <= "9";
}

function isHexDigit(ch: string): boolean {
  return (
    isDigit(ch) ||
    (ch >= "a" && ch <= "f") ||
    (ch >= "A" && ch <= "F")
  );
}

function readQuoted(source: string, start: number, quote: string): number {
  let i = start + 1;
  while (i < source.length) {
    const ch = source[i];
    if (ch === "\\" && i + 1 < source.length) {
      i += 2;
      continue;
    }
    if (ch === quote) {
      return i + 1;
    }
    if (ch === "\n" && quote === "'") {
      return i;
    }
    i += 1;
  }
  return i;
}

function readNumber(source: string, start: number): number {
  let i = start;
  if (source[i] === "0" && i + 1 < source.length) {
    const prefix = source[i + 1];
    if (prefix === "x" || prefix === "b" || prefix === "o") {
      i += 2;
      while (
        i < source.length &&
        (isHexDigit(source[i]) || source[i] === "_")
      ) {
        i += 1;
      }
      return i;
    }
  }
  while (i < source.length && (isDigit(source[i]) || source[i] === "_")) {
    i += 1;
  }
  if (
    i < source.length &&
    source[i] === "." &&
    source[i + 1] !== "."
  ) {
    i += 1;
    while (i < source.length && (isDigit(source[i]) || source[i] === "_")) {
      i += 1;
    }
  }
  if (i < source.length && (source[i] === "e" || source[i] === "E")) {
    let exp = i + 1;
    if (exp < source.length && (source[exp] === "+" || source[exp] === "-")) {
      exp += 1;
    }
    if (exp < source.length && isDigit(source[exp])) {
      i = exp;
      while (i < source.length && (isDigit(source[i]) || source[i] === "_")) {
        i += 1;
      }
    }
  }
  return i;
}

function readNestedBlockComment(source: string, start: number): number {
  let i = start + 2;
  let depth = 1;
  while (i < source.length && depth > 0) {
    if (source[i] === "/" && source[i + 1] === "*") {
      depth += 1;
      i += 2;
    } else if (source[i] === "*" && source[i + 1] === "/") {
      depth -= 1;
      i += 2;
    } else {
      i += 1;
    }
  }
  return i;
}

function highlightCLike(
  source: string,
  keywords: Set<string>,
  types: Set<string>,
  literals: Set<string>,
  isA7: boolean,
): string {
  const out: string[] = [];
  let i = 0;

  while (i < source.length) {
    const ch = source[i];
    const next = source[i + 1] ?? "";

    // Line comments: // (and # in A7).
    if ((ch === "/" && next === "/") || (isA7 && ch === "#")) {
      const nl = source.indexOf("\n", i);
      const end = nl === -1 ? source.length : nl;
      out.push(span("comment", source.slice(i, end)));
      i = end;
      continue;
    }

    // Nested block comments in A7.
    if (isA7 && ch === "/" && next === "*") {
      const end = readNestedBlockComment(source, i);
      out.push(span("comment", source.slice(i, end)));
      i = end;
      continue;
    }

    // String & char literals.
    if (ch === '"' || ch === "'") {
      const end = readQuoted(source, i, ch);
      out.push(span("string", source.slice(i, end)));
      i = end;
      continue;
    }

    // Numbers (including leading-dot floats like .5).
    if (isDigit(ch) || (ch === "." && isDigit(next))) {
      const end = readNumber(source, i);
      out.push(span("number", source.slice(i, end)));
      i = end;
      continue;
    }

    // Generic type parameters ($T, $N) in A7.
    if (isA7 && ch === "$" && next && isIdentStart(next)) {
      let end = i + 2;
      while (end < source.length && isIdentPart(source[end])) end += 1;
      out.push(span("generic", source.slice(i, end)));
      i = end;
      continue;
    }

    // Builtins / loop labels (@type_set, @outer, @import).
    if (ch === "@" && next && isIdentStart(next)) {
      let end = i + 2;
      while (end < source.length && isIdentPart(source[end])) end += 1;
      out.push(span("builtin", source.slice(i, end)));
      i = end;
      continue;
    }

    // Identifiers, keywords, types, and function names.
    if (isIdentStart(ch)) {
      let end = i + 1;
      while (end < source.length && isIdentPart(source[end])) end += 1;
      const word = source.slice(i, end);

      if (keywords.has(word)) {
        out.push(span("keyword", word));
      } else if (types.has(word)) {
        out.push(span("type", word));
      } else if (literals.has(word)) {
        out.push(span("literal", word));
      } else {
        // Peek past spaces for `(` or `:: fn` to mark function names.
        let look = end;
        while (look < source.length && source[look] === " ") look += 1;
        const isCall = source[look] === "(";
        const isFnDecl =
          isA7 &&
          source.startsWith("::", look) &&
          /^::\s*fn\b/.test(source.slice(look, look + 12));
        const isPascalType =
          word.length > 1 &&
          word[0] >= "A" &&
          word[0] <= "Z" &&
          /[a-z]/.test(word);
        if (isCall || isFnDecl) {
          out.push(span("function", word));
        } else if (isPascalType) {
          out.push(span("type", word));
        } else {
          out.push(escapeHtml(word));
        }
      }
      i = end;
      continue;
    }

    // Multi-character operators.
    const two = source.slice(i, i + 2);
    if (
      two === "::" ||
      two === ":=" ||
      two === ".." ||
      two === "==" ||
      two === "!=" ||
      two === "<=" ||
      two === ">=" ||
      two === "+=" ||
      two === "-=" ||
      two === "*=" ||
      two === "/=" ||
      two === "%=" ||
      two === "<<" ||
      two === ">>" ||
      two === "&&" ||
      two === "||" ||
      two === "->" ||
      two === "=>"
    ) {
      out.push(span("operator", two));
      i += 2;
      continue;
    }

    out.push(escapeHtml(ch));
    i += 1;
  }

  return out.join("");
}

function highlightShellLine(line: string): string {
  const out: string[] = [];
  let i = 0;
  let expectCommand = true;

  while (i < line.length) {
    const ch = line[i];

    // Whitespace preserves layout verbatim.
    if (ch === " " || ch === "\t") {
      let end = i + 1;
      while (end < line.length && (line[end] === " " || line[end] === "\t")) {
        end += 1;
      }
      out.push(escapeHtml(line.slice(i, end)));
      i = end;
      continue;
    }

    // Comment to end of line.
    if (ch === "#") {
      out.push(span("comment", line.slice(i)));
      break;
    }

    // Quoted strings.
    if (ch === '"' || ch === "'") {
      const end = readQuoted(line, i, ch);
      out.push(span("string", line.slice(i, end)));
      expectCommand = false;
      i = end;
      continue;
    }

    // Command separators reset command position.
    if (
      ch === "|" ||
      ch === ";" ||
      (ch === "&" && line[i + 1] === "&")
    ) {
      const len = ch === "&" || (ch === "|" && line[i + 1] === "|") ? 2 : 1;
      out.push(span("operator", line.slice(i, i + len)));
      expectCommand = true;
      i += len;
      continue;
    }

    // Read a shell token up to whitespace or separator.
    let end = i + 1;
    while (
      end < line.length &&
      line[end] !== " " &&
      line[end] !== "\t" &&
      line[end] !== "|" &&
      line[end] !== ";" &&
      line[end] !== '"' &&
      line[end] !== "'" &&
      !(line[end] === "&" && line[end + 1] === "&")
    ) {
      end += 1;
    }
    const word = line.slice(i, end);

    if (word === "$" && expectCommand) {
      out.push(span("operator", word));
    } else if (word.startsWith("--") || (word.startsWith("-") && word.length > 1)) {
      out.push(span("builtin", word));
      expectCommand = false;
    } else if (word.startsWith("$")) {
      out.push(span("generic", word));
      expectCommand = false;
    } else if (expectCommand) {
      if (/^[A-Z_][A-Z0-9_]*=/.test(word)) {
        const eq = word.indexOf("=");
        out.push(span("type", word.slice(0, eq)));
        out.push(span("operator", "="));
        out.push(span("string", word.slice(eq + 1)));
      } else {
        out.push(span("function", word));
        expectCommand = false;
      }
    } else {
      out.push(escapeHtml(word));
    }
    i = end;
  }

  return out.join("");
}

function highlightJson(source: string): string {
  const out: string[] = [];
  let i = 0;

  while (i < source.length) {
    const ch = source[i];
    if (ch === '"') {
      const end = readQuoted(source, i, '"');
      let look = end;
      while (look < source.length && (source[look] === " " || source[look] === "\t")) {
        look += 1;
      }
      const isKey = source[look] === ":";
      out.push(span(isKey ? "type" : "string", source.slice(i, end)));
      i = end;
      continue;
    }
    if (isDigit(ch) || (ch === "-" && isDigit(source[i + 1] ?? ""))) {
      const start = i;
      if (ch === "-") i += 1;
      const end = readNumber(source, i);
      out.push(span("number", source.slice(start, end)));
      i = end;
      continue;
    }
    if (isIdentStart(ch)) {
      let end = i + 1;
      while (end < source.length && isIdentPart(source[end])) end += 1;
      const word = source.slice(i, end);
      if (word === "true" || word === "false" || word === "null") {
        out.push(span("literal", word));
      } else {
        out.push(escapeHtml(word));
      }
      i = end;
      continue;
    }
    out.push(escapeHtml(ch));
    i += 1;
  }

  return out.join("");
}

export function highlightCode(source: string, language: string): string {
  const lang = language.trim().toLowerCase();
  if (lang === "a7") {
    return highlightCLike(source, A7_KEYWORDS, A7_TYPES, A7_LITERALS, true);
  }
  if (lang === "zig") {
    return highlightCLike(source, ZIG_KEYWORDS, ZIG_TYPES, ZIG_LITERALS, false);
  }
  if (lang === "bash" || lang === "sh" || lang === "shell") {
    return source.split("\n").map(highlightShellLine).join("\n");
  }
  if (lang === "json") {
    return highlightJson(source);
  }
  return escapeHtml(source);
}
