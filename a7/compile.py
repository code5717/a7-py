"""
A7 to Zig Compiler

Main compilation pipeline that orchestrates lexing, parsing, semantic analysis,
AST preprocessing, and code generation.
"""

from __future__ import annotations

import json
import os
import sys
import traceback
from dataclasses import dataclass, field
from enum import IntEnum, StrEnum
from pathlib import Path
from time import perf_counter
from typing import Any, Optional

from rich.console import Console
from rich.markup import escape
from rich.text import Text

from .ast_nodes import ASTNode, NodeKind
from .ast_preprocessor import ASTPreprocessor
from .backends import get_backend
from .errors import CompilerError, ImportError as A7ImportError, ParseError, SemanticError, SemanticErrorType, TokenizerError, display_error, display_errors, error_code, error_hint
from .formatters import ConsoleFormatter, JSONFormatter, MarkdownFormatter
from .parser import Parser
from .passes import NameResolutionPass, SafetyProofPass, SemanticValidationPass, TypeCheckingPass
from .proof_discharge import DischargeLedger
from .stdlib import StdlibRegistry
from .tokens import Tokenizer

console = Console()
# Human-mode diagnostics go to stderr; stdout carries results and JSON.
error_console = Console(stderr=True)

# Version of the --format json payload. 3.0: error details carry `code` and
# `hint`, a detail `message` no longer embeds `file:line:col:`, safety-proof
# failures have type `SafetyError`, non-compiler exceptions map to a category
# type. The top-level `error.message` is unchanged. Additive stable keys for
# agents: `exit_code` mirrors the process exit, and `diagnostics` always holds
# the detail list (empty on success; same objects as `error.details` on failure).
JSON_SCHEMA_VERSION = "3.0"

# `type` of an error detail built from an exception that is not a
# CompilerError (bad backend name, OSError on write), keyed by category.
_CATEGORY_DETAIL_TYPES = {
    "io": "IoError",
    "codegen": "CodegenError",
    "internal": "InternalError",
}


def _elapsed_ms(start: float) -> float:
    """Wall milliseconds since `start` (perf_counter), three decimal places."""
    return round((perf_counter() - start) * 1000, 3)


_JSON_INDENT_LEVELS = 100


def _safe_json_dumps(payload: dict[str, Any]) -> str:
    """Serialize a CLI JSON payload, degrading strays to str().

    Same text as json.dumps(payload, indent=2, default=str) down to
    _JSON_INDENT_LEVELS nesting levels, written with an explicit stack:
    json.dumps recurses per nesting level and hits the recursion limit on
    an AST with a long postfix chain. Deeper levels keep the indentation of
    the last counted level; indenting a 10,000-link chain in full takes
    1.6 GB of spaces.
    """
    out: list[str] = []
    # ("value", object, depth) or ("text", literal, 0), last in first out.
    stack: list[tuple[str, Any, int]] = [("value", payload, 0)]
    while stack:
        op, value, depth = stack.pop()
        if op == "text":
            out.append(value)
            continue
        is_dict = isinstance(value, dict)
        if not is_dict and not isinstance(value, (list, tuple)):
            out.append(json.dumps(value, default=str))
            continue
        opener, closer = ("{", "}") if is_dict else ("[", "]")
        if not value:
            out.append(opener + closer)
            continue
        out.append(opener)
        pad = "\n" + "  " * min(depth + 1, _JSON_INDENT_LEVELS)
        entries = list(value.items()) if is_dict else [(None, item) for item in value]
        pending: list[tuple[str, Any, int]] = []
        for index, (key, item) in enumerate(entries):
            lead = ("," if index else "") + pad
            if is_dict:
                lead += json.dumps(key if isinstance(key, str) else str(key)) + ": "
            pending.append(("text", lead, 0))
            pending.append(("value", item, depth + 1))
        pending.append(("text", "\n" + "  " * min(depth, _JSON_INDENT_LEVELS) + closer, 0))
        stack.extend(reversed(pending))
    return "".join(out)


class CompileMode(StrEnum):
    COMPILE = "compile"
    TOKENS = "tokens"
    AST = "ast"
    SEMANTIC = "semantic"
    PIPELINE = "pipeline"
    DOC = "doc"


class OutputFormat(StrEnum):
    HUMAN = "human"
    JSON = "json"


class ExitCode(IntEnum):
    SUCCESS = 0
    # Mirrors the argparse usage exit (cli.py parser.error exits 2); the
    # --output-with-non-compile-mode contract is asserted against this
    # member, so it is a cross-module contract, not dead code.
    USAGE = 2
    IO = 3
    TOKENIZE = 4
    PARSE = 5
    SEMANTIC = 6
    CODEGEN = 7
    INTERNAL = 8


@dataclass
class FailureInfo:
    category: str
    message: str
    details: list[dict[str, Any]] = field(default_factory=list)
    span: Optional[dict[str, Any]] = None
    exception_type: Optional[str] = None
    # The raised errors behind `details`, kept for human rendering.
    errors: list[Any] = field(default_factory=list)


def display_failure(failure: FailureInfo, target: Console) -> None:
    """Print a failure for a person: location, snippet and hint per error.

    The legacy CLI and the check/build/run commands both render through
    here, so one error reads the same from either.
    """
    compiler_errors = [err for err in failure.errors if isinstance(err, CompilerError)]
    if failure.category == "semantic" and compiler_errors:
        display_errors(compiler_errors, target)
    elif compiler_errors:
        display_error(compiler_errors[0], target)
    elif failure.category == "internal":
        target.print(Text(f"Unexpected error: {failure.message}"), soft_wrap=True)
    else:
        target.print(Text.assemble(("✗", "red"), " ", failure.message), soft_wrap=True)


@dataclass
class CompilationResult:
    ok: bool
    exit_code: int
    mode: CompileMode
    input_path: str
    backend: str
    timing_ms: int = 0
    source_code: str = ""
    tokens: Optional[list] = None
    ast: Any = None
    semantic_results: Optional[dict[str, Any]] = None
    codegen_result: Optional[dict[str, Any]] = None
    stages: dict[str, dict[str, Any]] = field(default_factory=dict)
    output_path: Optional[str] = None
    doc_path: Optional[str] = None
    failure: Optional[FailureInfo] = None
    # Sources read by this compilation, reused by native output protection.
    input_paths: list[str] = field(default_factory=list)


class A7Compiler:
    """Main compiler class that handles the A7 compilation pipeline."""

    def __init__(
        self,
        backend: str = "zig",
        verbose: bool = False,
        mode: CompileMode | str = CompileMode.COMPILE,
        output_format: OutputFormat | str = OutputFormat.HUMAN,
        doc_path: Optional[str] = None,
        build_profile: str = "debug",
        no_nonwrap: bool = False,
        is_library: bool = False,
        report_timings: bool = False,
    ):
        self.backend = backend
        self.verbose = verbose
        self.mode = CompileMode(mode)
        self.output_format = OutputFormat(output_format)
        self.doc_path = doc_path
        self.build_profile = build_profile
        self.no_nonwrap = no_nonwrap
        self.is_library = is_library
        # When True, human mode prints per-stage wall times after a run.
        # Timings are always recorded on result.stages[*].ms; they do not
        # change emitted Zig.
        self.report_timings = report_timings

        self.json_formatter = JSONFormatter(backend=backend)
        self.console_formatter = ConsoleFormatter(mode=self.mode.value, backend=backend)

    # Public API compatibility: bool-returning compile method
    def compile_file(self, input_path: str, output_path: Optional[str] = None) -> bool:
        return self.compile_file_detailed(input_path, output_path).ok

    def compile_file_detailed(
        self, input_path: str, output_path: Optional[str] = None
    ) -> CompilationResult:
        """
        Compile a single A7 source file and return a detailed result object.
        """
        start = perf_counter()
        result = CompilationResult(
            ok=False,
            exit_code=ExitCode.INTERNAL,
            mode=self.mode,
            input_path=input_path,
            backend=self.backend,
        )

        try:
            input_file = Path(input_path)

            if not input_file.exists():
                return self._finish_with_failure(
                    result,
                    ExitCode.IO,
                    "io",
                    f"Input file not found: {input_path}",
                    start,
                    compiler_error=CompilerError(f"Input file not found: {input_path}"),
                )

            if input_file.suffix != ".a7":
                return self._finish_with_failure(
                    result,
                    ExitCode.IO,
                    "io",
                    f"Expected .a7 file, got: {input_path}",
                    start,
                    compiler_error=CompilerError(f"Expected .a7 file, got: {input_path}"),
                )

            if output_path is not None and not output_path:
                return self._finish_with_failure(
                    result,
                    ExitCode.USAGE,
                    "usage",
                    "Output path must not be empty",
                    start,
                    compiler_error=CompilerError("Output path must not be empty"),
                )
            compile_output = (
                (output_path if output_path is not None else self._generate_output_path(input_path))
                if self.mode == CompileMode.COMPILE else None
            )
            doc_output = self.doc_path
            if doc_output == "auto":
                doc_output = str(input_file.with_suffix(".md"))
            loaded_modules = []
            input_files = [input_path]
            result.input_paths = input_files

            try:
                with open(input_path, "r", encoding="utf-8") as f:
                    source_code = f.read()
            except (IsADirectoryError, PermissionError, OSError, UnicodeDecodeError) as e:
                return self._finish_with_failure(
                    result,
                    ExitCode.IO,
                    "io",
                    f"Cannot read {input_path}: {e}",
                    start,
                    compiler_error=CompilerError(f"Cannot read {input_path}: {e}"),
                )
            result.source_code = source_code

            # Stage 1: Tokenization
            try:
                stage_start = perf_counter()
                tokenizer = Tokenizer(source_code, filename=str(input_path))
                tokens = tokenizer.tokenize()
                result.tokens = tokens
                # Token-count definition (shared with JSONFormatter): source
                # tokens only, excluding the synthetic EOF sentinel.
                result.stages["tokenize"] = {
                    "ok": True,
                    "token_count": len([t for t in tokens if t.type.name != "EOF"]),
                    "ms": _elapsed_ms(stage_start),
                }
            except CompilerError as e:
                return self._finish_with_failure(
                    result,
                    ExitCode.TOKENIZE,
                    "tokenize",
                    str(e),
                    start,
                    compiler_error=e,
                )

            # Stage 2: Parse
            parse_error: Optional[Exception] = None
            ast = None
            needs_parse = self.mode != CompileMode.TOKENS
            if needs_parse:
                try:
                    stage_start = perf_counter()
                    source_lines = source_code.splitlines() if source_code else []
                    parser = Parser(
                        tokens, filename=str(input_path), source_lines=source_lines
                    )
                    ast = parser.parse()
                    result.ast = ast
                    result.stages["parse"] = {"ok": True, "ms": _elapsed_ms(stage_start)}
                except CompilerError as e:
                    # Covers ParseError (subclass) and any other compiler-level
                    # error surfaced from the parser. Unexpected exceptions
                    # propagate to the outer Exception handler so they are
                    # tagged as INTERNAL rather than masquerading as parse.
                    # The parser carries spans but not source lines, so attach
                    # the entry file lines here for human context display.
                    if not e.source_lines:
                        e.source_lines = source_lines
                    parse_error = e

                if parse_error is not None:
                    detail = self._error_to_detail(parse_error, result.input_path, "parse")
                    result.stages["parse"] = {
                        "ok": False,
                        "ms": _elapsed_ms(stage_start),
                        "message": detail.get("message") or str(parse_error),
                        "span": detail.get("span"),
                        "file": detail.get("file") or result.input_path,
                    }
                    return self._finish_with_failure(
                        result,
                        ExitCode.PARSE,
                        "parse",
                        str(parse_error),
                        start,
                        compiler_error=parse_error,
                    )

            # Stage 3: Semantic analysis
            symbol_table = None
            type_map = None
            backend_plan = None
            discharge_ledger = None
            module_aliases: dict[str, str] = {}
            all_errors: list[Any] = []
            semantic_passes: list[dict[str, Any]] = []
            semantic_modes = {
                CompileMode.SEMANTIC,
                CompileMode.PIPELINE,
                CompileMode.COMPILE,
                CompileMode.DOC,
            }
            needs_semantic = self.mode in semantic_modes
            if needs_semantic and ast is not None:
                semantic_start = perf_counter()
                source_lines = source_code.splitlines() if source_code else []

                # Non-fatal import processing
                from .module_resolver import ModuleResolver

                file_dir = str(Path(input_path).parent)
                module_resolver = ModuleResolver(
                    search_paths=[
                        file_dir,
                        str(Path(file_dir) / "stdlib"),
                    ]
                )
                entry_errors: list[Any] = []
                has_main = False
                executable_entry = None
                for declaration in ast.declarations or []:
                    if declaration.kind != NodeKind.FUNCTION or declaration.name != "main":
                        continue
                    has_main = True
                    if not self.is_library and not declaration.parameters and declaration.return_type is None:
                        executable_entry = declaration
                    if declaration.parameters or declaration.return_type is not None:
                        entry_errors.append(SemanticError(
                            "Executable entry point main must have no parameters and no return value",
                            span=declaration.span, filename=str(input_path), source_lines=source_lines,
                        ))
                if not has_main and not self.is_library:
                    # Only the entry file is gated: imported modules never
                    # need their own main, and this loop runs before their
                    # declarations are merged into the combined program.
                    entry_errors.append(SemanticError(
                        "No entry point: file defines no 'main :: fn()'; "
                        "add one or check as a library with --lib",
                        span=None, filename=str(input_path), source_lines=source_lines,
                    ))
                module_scope_inputs = [(ast, str(input_path))]
                import_errors: list[Any] = []
                try:
                    loaded_modules = module_resolver.load_program_dependencies(ast, str(input_path))
                except (TokenizerError, ParseError, A7ImportError) as e:
                    stage_exit, stage = (
                        (ExitCode.TOKENIZE, "tokenize") if isinstance(e, TokenizerError)
                        else (ExitCode.PARSE, "parse") if isinstance(e, ParseError)
                        else (ExitCode.IO, "io")
                    )
                    self._attach_source_lines(e, str(input_path), source_lines)
                    return self._finish_with_failure(
                        result, stage_exit, stage, str(e),
                        start, compiler_error=e,
                    )
                except CompilerError as e:
                    import_errors.append(e)
                    loaded_modules = []
                input_files.extend(
                    module.file_path for module in module_resolver.loaded_modules.values()
                    if not module.file_path.startswith("<")
                )
                backend_import_errors: list[Any] = []
                # Every mode that type-checks needs the file modules merged:
                # the checker resolves `alias.f(...)` against the merged tree.
                if not import_errors:
                    module_aliases = self._file_module_aliases(ast, module_resolver, str(input_path))
                    self._annotate_file_module_calls(ast, module_aliases)
                    # Imported modules reference their own imports the same
                    # way the entry file does; annotate their bodies with
                    # their own aliases so transitive calls resolve. Bare
                    # calls of the module's own functions get the module's
                    # emit prefix the same way, so codegen never rewrites
                    # callee names by plain-name guesswork.
                    for module_info in loaded_modules:
                        if module_info.ast is None or module_resolver.is_virtual_module(module_info.path):
                            continue
                        module_scope_inputs.append((module_info.ast, module_info.file_path))
                        own_aliases = self._file_module_aliases(module_info.ast, module_resolver, module_info.file_path)
                        own_functions = frozenset(
                            decl.name
                            for decl in module_info.ast.declarations or []
                            if decl.kind == NodeKind.FUNCTION and decl.name
                        )
                        self._annotate_file_module_calls(
                            module_info.ast,
                            own_aliases,
                            sibling_names=own_functions,
                            sibling_prefix=self._module_emit_prefix(module_info.path),
                        )
                    ast = self._combined_program_for_file_modules(
                        ast,
                        loaded_modules,
                        module_resolver=module_resolver,
                    )
                    result.ast = ast
                backend_feature_errors: list[Any] = []
                backend_feature_errors = self._backend_unsupported_feature_errors(
                    ast=ast,
                    filename=str(input_path),
                    source_lines=source_lines,
                )

                name_resolver = NameResolutionPass()
                name_resolver.source_lines = source_lines
                symbol_table = name_resolver.analyze(ast, str(input_path))
                alias_clash_errors: list[SemanticError] = []
                for module_ast, module_file in module_scope_inputs:
                    self._annotate_file_module_calls(
                        module_ast, {}, alias_clash_errors=alias_clash_errors,
                        source_file=module_file,
                    )
                for error in alias_clash_errors:
                    self._attach_source_lines(error, str(input_path), source_lines)
                name_resolver.errors.extend(alias_clash_errors)
                nr_ok = len(name_resolver.errors) == 0
                import_ok = len(import_errors) == 0
                backend_import_ok = len(backend_import_errors) == 0
                backend_feature_ok = len(backend_feature_errors) == 0
                if entry_errors:
                    all_errors.extend(entry_errors)
                semantic_passes.append({"name": "Entry Point", "ok": not entry_errors, "errors": len(entry_errors)})
                semantic_passes.append(
                    {
                        "name": "Import Resolution",
                        "ok": import_ok,
                        "errors": len(import_errors),
                    }
                )
                if import_errors:
                    all_errors.extend(import_errors)
                semantic_passes.append(
                    {
                        "name": "Backend Import Support",
                        "ok": backend_import_ok,
                        "errors": len(backend_import_errors),
                    }
                )
                if backend_import_errors:
                    all_errors.extend(backend_import_errors)
                semantic_passes.append(
                    {
                        "name": "Backend Feature Support",
                        "ok": backend_feature_ok,
                        "errors": len(backend_feature_errors),
                    }
                )
                if backend_feature_errors:
                    all_errors.extend(backend_feature_errors)
                if import_ok and nr_ok and symbol_table is not None:
                    selected_import_errors = self._bind_selected_imports(
                        module_scope_inputs,
                        symbol_table,
                        module_resolver,
                        str(input_path),
                        source_lines,
                    )
                    if selected_import_errors:
                        name_resolver.errors.extend(selected_import_errors)
                        nr_ok = False
                semantic_passes.append(
                    {
                        "name": "Name Resolution",
                        "ok": nr_ok,
                        "errors": len(name_resolver.errors),
                    }
                )
                if name_resolver.errors:
                    all_errors.extend(name_resolver.errors)

                if import_ok and backend_import_ok and backend_feature_ok and nr_ok:
                    type_checker = TypeCheckingPass(
                        symbol_table,
                        module_prefix_aliases={
                            self._module_emit_prefix(path): alias
                            for alias, path in module_aliases.items()
                        },
                    )
                    type_checker.source_lines = source_lines
                    type_checker.analyze(ast, str(input_path))
                    tc_ok = len(type_checker.errors) == 0
                    semantic_passes.append(
                        {
                            "name": "Type Checking",
                            "ok": tc_ok,
                            "errors": len(type_checker.errors),
                        }
                    )
                    if type_checker.errors:
                        all_errors.extend(type_checker.errors)
                    type_map = type_checker.node_types

                    if tc_ok:
                        self._lower_file_module_bindings(ast, symbol_table)
                        discharge_ledger = DischargeLedger()
                        validator = SemanticValidationPass(
                            symbol_table,
                            type_checker.node_types,
                            discharge_ledger=discharge_ledger,
                        )
                        validator.source_lines = source_lines
                        validator.analyze(ast, str(input_path))
                        sv_ok = len(validator.errors) == 0
                        semantic_passes.append(
                            {
                                "name": "Semantic Validation",
                                "ok": sv_ok,
                                "errors": len(validator.errors),
                            }
                        )
                        if validator.errors:
                            all_errors.extend(validator.errors)

                        if sv_ok:
                            # Safety is timed as its own stage; semantic.ms
                            # excludes this wall time so stages do not overlap.
                            semantic_ms = _elapsed_ms(semantic_start)
                            safety_start = perf_counter()
                            safety = SafetyProofPass(
                                symbol_table,
                                type_checker.node_types,
                                discharge_ledger=discharge_ledger,
                            )
                            safety.source_lines = source_lines
                            backend_plan = safety.analyze(ast, str(input_path), executable_entry=executable_entry)
                            sp_ok = len(safety.errors) == 0
                            safety_ms = _elapsed_ms(safety_start)
                            result.stages["safety"] = {
                                "ok": sp_ok,
                                "ms": safety_ms,
                                "error_count": len(safety.errors),
                            }
                            semantic_passes.append(
                                {
                                    "name": "Safety Proof",
                                    "ok": sp_ok,
                                    "errors": len(safety.errors),
                                    "ms": safety_ms,
                                }
                            )
                            if safety.errors:
                                all_errors.extend(safety.errors)
                        else:
                            semantic_ms = _elapsed_ms(semantic_start)
                    else:
                        semantic_ms = _elapsed_ms(semantic_start)
                else:
                    semantic_ms = _elapsed_ms(semantic_start)

                semantic_ok = len(all_errors) == 0
                result.semantic_results = {
                    "passes": semantic_passes,
                    "errors": all_errors,
                    "symbol_table": symbol_table,
                    "type_map": type_map,
                    "backend_plan": backend_plan,
                    "discharge_ledger": discharge_ledger,
                }
                # stages["semantic"].ok is the overall semantic pipeline
                # (including safety). stages["semantic"].ms excludes safety
                # wall time when safety ran; see stages["safety"].ms.
                result.stages["semantic"] = {
                    "ok": semantic_ok,
                    "passes": semantic_passes,
                    "error_count": len(all_errors),
                    "ms": semantic_ms,
                }
                if not semantic_ok:
                    return self._finish_with_failure(
                        result,
                        ExitCode.SEMANTIC,
                        "semantic",
                        f"Semantic analysis failed with {len(all_errors)} error(s)",
                        start,
                        semantic_errors=all_errors,
                    )

            # Validate every destination before opening any output file.
            if ast is not None:
                destinations = [path for path in (compile_output, doc_output) if path]
                try:
                    conflict = self._artifact_path_conflict(input_files, destinations)
                except (OSError, RuntimeError) as error:
                    conflict = f"Cannot validate output paths: {error}"
                if conflict:
                    return self._finish_with_failure(
                        result, ExitCode.IO, "io", conflict, start,
                        compiler_error=CompilerError(conflict),
                    )

            # Stage 4: Preprocess + codegen
            target_code = None
            codegen_modes = {CompileMode.COMPILE, CompileMode.PIPELINE, CompileMode.DOC}
            needs_codegen = self.mode in codegen_modes
            if needs_codegen and ast is not None:
                codegen_start = perf_counter()
                try:
                    preprocessor = ASTPreprocessor(
                        symbol_table=symbol_table,
                        type_map=type_map,
                        stdlib=StdlibRegistry(),
                    )
                    ast = preprocessor.process(ast)
                    result.ast = ast

                    codegen = get_backend(self.backend)
                    target_code = codegen.generate(
                        ast,
                        type_map=type_map,
                        symbol_table=symbol_table,
                        backend_plan=(result.semantic_results or {}).get("backend_plan"),
                        profile=self.build_profile,
                        no_nonwrap=self.no_nonwrap,
                    )
                    language_name = codegen.language_name
                    syntax = self.backend
                except Exception as e:
                    result.stages["codegen"] = {
                        "ok": False,
                        "ms": _elapsed_ms(codegen_start),
                    }
                    if self.output_format == OutputFormat.HUMAN and self.verbose:
                        traceback.print_exc()
                    if isinstance(e, CompilerError):
                        if not e.filename:
                            e.filename = str(input_path)
                        self._attach_source_lines(e, str(input_path), source_code.splitlines())
                    return self._finish_with_failure(
                        result,
                        ExitCode.CODEGEN,
                        "codegen",
                        str(e),
                        start,
                        exception=e,
                    )

                result.codegen_result = {
                    "output_code": target_code,
                    "output_path": result.output_path,
                    "bytes": len(target_code),
                    "changes": preprocessor.changes_made,
                    "backend": self.backend,
                    "language": language_name,
                    "syntax": syntax,
                }
                result.stages["codegen"] = {
                    "ok": True,
                    "bytes": len(target_code),
                    "changes": preprocessor.changes_made,
                    "ms": _elapsed_ms(codegen_start),
                }

                if self.mode == CompileMode.COMPILE:
                    try:
                        if compile_output is None:
                            raise CompilerError("Missing output path for compile mode")
                        out_dir = os.path.dirname(compile_output)
                        if out_dir:
                            os.makedirs(out_dir, exist_ok=True)
                        with open(compile_output, "w", encoding="utf-8") as f:
                            f.write(target_code)
                        result.output_path = compile_output
                        result.codegen_result["output_path"] = compile_output
                    except Exception as e:
                        return self._finish_with_failure(
                            result,
                            ExitCode.IO,
                            "io",
                            f"Failed to write output file: {e}",
                            start,
                            exception=e,
                        )

            # Optional markdown documentation output (can be combined with compile mode)
            if doc_output and ast is not None:
                try:
                    md_formatter = MarkdownFormatter()
                    md_content = md_formatter.format_compilation_doc(
                        input_path,
                        source_code,
                        result.tokens or [],
                        ast,
                        result.semantic_results,
                        result.codegen_result,
                    )
                    doc_dir = os.path.dirname(doc_output)
                    if doc_dir:
                        os.makedirs(doc_dir, exist_ok=True)
                    with open(doc_output, "w", encoding="utf-8") as f:
                        f.write(md_content)
                    result.doc_path = doc_output
                except Exception as e:
                    return self._finish_with_failure(
                        result,
                        ExitCode.IO,
                        "io",
                        f"Failed to write documentation file: {e}",
                        start,
                        exception=e,
                    )

            # Render success output
            result.ok = True
            result.exit_code = ExitCode.SUCCESS
            result.timing_ms = int((perf_counter() - start) * 1000)
            self._emit_success(result)
            return result

        except Exception as e:
            result.failure = FailureInfo(
                category="internal",
                message=str(e),
                details=[self._error_to_detail(e, result.input_path, "internal")],
                exception_type=type(e).__name__,
            )
            result.ok = False
            result.exit_code = ExitCode.INTERNAL
            result.timing_ms = int((perf_counter() - start) * 1000)
            if self.output_format == OutputFormat.JSON:
                print(_safe_json_dumps(self.to_json_payload(result)))
            else:
                display_failure(result.failure, error_console)
            return result

    @staticmethod
    def _artifact_path_conflict(inputs: list[str], outputs: list[str]) -> Optional[str]:
        """Reject A7 source paths and path aliases (symlinks, hard links)."""
        protected = [Path(name) for name in inputs]
        for name in outputs:
            destination = Path(name)
            if destination.suffix == ".a7":
                return f"Output destination is an A7 source path: {name}"
            for other in protected:
                same_path = destination.resolve() == other.resolve()
                same_file = destination.exists() and other.exists() and destination.samefile(other)
                if same_path or same_file:
                    return f"Output destination conflicts with an input or another output: {name}"
            protected.append(destination)
        return None

    def _format_stage_timings(self, result: CompilationResult) -> str:
        """One-line per-stage wall times for --timings / report_timings."""
        order = ("tokenize", "parse", "semantic", "safety", "codegen")
        parts: list[str] = []
        for name in order:
            stage = result.stages.get(name)
            if not stage or "ms" not in stage:
                continue
            parts.append(f"{name}={stage['ms']}ms")
        parts.append(f"total={result.timing_ms}ms")
        return " ".join(parts)

    def _emit_success(self, result: CompilationResult) -> None:
        if self.output_format == OutputFormat.JSON:
            print(_safe_json_dumps(self.to_json_payload(result)))
            return

        if self.verbose:
            self.console_formatter.display_full_pipeline(
                result.input_path,
                result.source_code,
                result.tokens or [],
                result.ast,
                result.semantic_results or {},
                result.codegen_result or {},
            )
            if result.doc_path:
                console.print(f"[blue]Documentation written to {escape(result.doc_path)}[/blue]")
            if self.report_timings:
                console.print(f"[dim]timings: {self._format_stage_timings(result)}[/dim]")
            return

        if self.mode in {CompileMode.TOKENS, CompileMode.AST}:
            self.console_formatter.display_compilation(
                result.tokens or [], result.ast, result.source_code, result.input_path
            )
        elif self.mode == CompileMode.SEMANTIC:
            self.console_formatter.display_through_semantic(
                result.input_path,
                result.source_code,
                result.tokens or [],
                result.ast,
                result.semantic_results or {},
            )
        elif self.mode == CompileMode.PIPELINE:
            self.console_formatter.display_full_pipeline(
                result.input_path,
                result.source_code,
                result.tokens or [],
                result.ast,
                result.semantic_results or {},
                result.codegen_result or {},
            )
        elif self.mode in {CompileMode.DOC, CompileMode.COMPILE}:
            output = result.output_path or "(in-memory)"
            size = 0
            if result.codegen_result:
                size = int(result.codegen_result.get("bytes", 0))
            console.print(
                f"[green]Compiled[/green] {escape(result.input_path)} -> {escape(output)} "
                f"[dim]({size} bytes, {result.timing_ms} ms)[/dim]"
            )

        if self.report_timings:
            console.print(f"[dim]timings: {self._format_stage_timings(result)}[/dim]")

        if result.doc_path:
            console.print(f"[blue]Documentation written to {escape(result.doc_path)}[/blue]")

    def _file_module_aliases(self, ast: ASTNode, module_resolver: Any, importing_file: str) -> dict[str, str]:
        aliases: dict[str, str] = {}
        if ast.kind != NodeKind.PROGRAM:
            return aliases
        for decl in ast.declarations or []:
            if decl.kind != NodeKind.IMPORT or not decl.alias:
                continue
            module_path = decl.module_path or ""
            if not module_resolver.is_virtual_module(module_path):
                module = module_resolver.get_module(module_path, importing_file=importing_file)
                aliases[decl.alias] = module.path
        return aliases

    def _bind_selected_imports(
        self,
        module_scope_inputs: list[tuple[ASTNode, str]],
        symbols: Any,
        module_resolver: Any,
        entry_path: str,
        source_lines: list[str],
    ) -> list[SemanticError]:
        """Bind `import \"m\" { A, B }` names into the importing file scope.

        File-module items share the exporting Symbol so later lowering rewrites
        uses to `module_*__A`. Virtual stdlib items record a selected-call
        marker for the type checker and backend.
        """
        from .symbol_table import Symbol, SymbolKind
        from .types import UNKNOWN

        errors: list[SemanticError] = []
        for program, importing_file in module_scope_inputs:
            if program.kind != NodeKind.PROGRAM:
                continue
            for decl in program.declarations or []:
                if decl.kind != NodeKind.IMPORT or not decl.imported_items:
                    continue
                scope_key = getattr(decl, "file_scope", None) or importing_file
                importer_scope = symbols.file_scopes.get(scope_key)
                module_path = decl.module_path or ""
                if module_resolver.is_virtual_module(module_path):
                    for item in decl.imported_items:
                        canonical = module_resolver.stdlib.resolve_call(module_path, item)
                        type_symbol = None
                        if canonical is None:
                            # Public types such as IoErr live in stdlib_type_symbols
                            # after prelude load; they are not registry operations.
                            # Keys are (file_scope, name) after the packaged stdlib
                            # loader; older Dict[str, Symbol] lookups miss IoErr.
                            module_leaf = module_path.rsplit("/", 1)[-1]
                            owner = f"<stdlib/{module_leaf}>"
                            candidate = symbols.stdlib_type_symbols.get((owner, item))
                            if candidate is None:
                                # Tolerate a flat name map if a future pass repacks it.
                                candidate = symbols.stdlib_type_symbols.get(item)
                                owner_match = getattr(
                                    getattr(candidate, "node", None), "file_scope", ""
                                ) or ""
                                if candidate is not None and owner_match != owner:
                                    candidate = None
                            if candidate is not None:
                                type_symbol = candidate
                            else:
                                errors.append(SemanticError.from_type(
                                    SemanticErrorType.UNDEFINED_IDENTIFIER,
                                    span=decl.span,
                                    filename=importing_file,
                                    source_lines=source_lines,
                                    context=(
                                        f"Stdlib module '{module_path}' has no declaration '{item}'"
                                    ),
                                ))
                                continue
                        if importer_scope is not None and item in importer_scope.symbols:
                            errors.append(SemanticError.from_type(
                                SemanticErrorType.ALREADY_DEFINED,
                                span=decl.span,
                                filename=importing_file,
                                source_lines=source_lines,
                                context=f"Selected import '{item}'",
                            ))
                            continue
                        if type_symbol is not None:
                            if importer_scope is not None:
                                importer_scope.symbols[item] = type_symbol
                            else:
                                symbols.current_scope.symbols[item] = type_symbol
                            continue
                        marker = ASTNode(
                            kind=NodeKind.IMPORT,
                            module_path=module_path,
                            span=decl.span,
                        )
                        marker.stdlib_selected_name = item
                        marker.stdlib_selected_canonical = canonical
                        symbol = Symbol(
                            name=item,
                            kind=SymbolKind.FUNCTION,
                            type=UNKNOWN,
                            node=marker,
                            is_mutable=False,
                        )
                        if importer_scope is not None:
                            importer_scope.define(symbol)
                        else:
                            symbols.define(symbol)
                    continue
                module = module_resolver.get_module(module_path, importing_file)
                if module is None or module.ast is None:
                    errors.append(SemanticError.from_type(
                        SemanticErrorType.UNDEFINED_IDENTIFIER,
                        span=decl.span,
                        filename=importing_file,
                        source_lines=source_lines,
                        context=f"Selected import from unknown module '{module_path}'",
                    ))
                    continue
                target_scope = symbols.file_scopes.get(module.file_path)
                if target_scope is None:
                    errors.append(SemanticError.from_type(
                        SemanticErrorType.UNDEFINED_IDENTIFIER,
                        span=decl.span,
                        filename=importing_file,
                        source_lines=source_lines,
                        context=f"Selected import from module '{module_path}' has no scope",
                    ))
                    continue
                for item in decl.imported_items:
                    if item.startswith("_"):
                        errors.append(SemanticError.from_type(
                            SemanticErrorType.UNDEFINED_IDENTIFIER,
                            span=decl.span,
                            filename=importing_file,
                            source_lines=source_lines,
                            context=(
                                f"Private declaration '{item}' cannot be selected "
                                f"from module '{module_path}'"
                            ),
                        ))
                        continue
                    exported = target_scope.lookup_local(item)
                    if exported is None:
                        errors.append(SemanticError.from_type(
                            SemanticErrorType.UNDEFINED_IDENTIFIER,
                            span=decl.span,
                            filename=importing_file,
                            source_lines=source_lines,
                            context=(
                                f"Module '{module_path}' has no declaration '{item}'"
                            ),
                        ))
                        continue
                    if exported.kind == SymbolKind.MODULE:
                        # L76: import aliases stay local to the declaring file.
                        errors.append(SemanticError.from_type(
                            SemanticErrorType.UNSUPPORTED_FEATURE,
                            span=decl.span,
                            filename=importing_file,
                            source_lines=source_lines,
                            context=(
                                f"Import alias '{item}' cannot be selected from module "
                                f"'{module_path}'; import the target module directly"
                            ),
                        ))
                        continue
                    if importer_scope is not None and item in importer_scope.symbols:
                        errors.append(SemanticError.from_type(
                            SemanticErrorType.ALREADY_DEFINED,
                            span=decl.span,
                            filename=importing_file,
                            source_lines=source_lines,
                            context=f"Selected import '{item}'",
                        ))
                        continue
                    if importer_scope is not None:
                        importer_scope.symbols[item] = exported
                    else:
                        symbols.current_scope.symbols[item] = exported
        return errors

    def _module_emit_prefix(self, module_path: str) -> str:
        cleaned = "".join(ch if ch.isalnum() else "_" for ch in module_path)
        return f"module_{cleaned}__"

    def _annotate_file_module_calls(
        self,
        node: Any,
        aliases: dict[str, str],
        sibling_names: frozenset[str] = frozenset(),
        sibling_prefix: str = "",
        *,
        alias_clash_errors: Optional[list[SemanticError]] = None,
        source_file: str = "",
    ) -> None:
        """Mark `X.f(...)` as a call of `f` in the file module imported as `X`.

        Stopgap for audit PIP-1 until the module redesign. The walk keeps an
        explicit stack of scope frames and leaves `X.f(...)` unmarked when a
        local binding named `X` is visible at that call: a parameter, a
        for-loop variable, a match-case identifier pattern, or a local
        declaration (VAR, CONST, type alias, nested function or type) made
        earlier in the same or an enclosing frame. A declaration's own
        initializer is walked before its name is bound.

        When `sibling_names` is given, the walk is over one imported
        module's own tree and bare `f(...)` calls whose `f` is a top-level
        function of that module are marked with `sibling_prefix` the same
        way, using the same live-binding rule, so a parameter or local
        sharing the function's name keeps the call local.

        Mistakes must lean one way. A missed binding marks the call and
        silently runs the module function, so every binding form counts,
        including identifier patterns that later resolve to comparisons.
        An extra binding leaves the call unmarked; the type checker then
        rejects it as an unknown module call, and if it reached codegen, Zig
        would reject `X.f(...)` because import aliases are not Zig
        declarations.
        """
        # The validation pass runs after name resolution has distinguished
        # match captures from comparisons. Its alias set includes stdlib
        # imports and belongs to this original file, before the flat merge.
        clash_aliases = {
            decl.alias for decl in node.declarations or []
            if decl.kind == NodeKind.IMPORT and decl.alias
        } if alias_clash_errors is not None else set()
        if not aliases and not sibling_names and not clash_aliases:
            return

        binding_decl_kinds = {
            NodeKind.VAR,
            NodeKind.CONST,
            NodeKind.TYPE_ALIAS,
            NodeKind.FUNCTION,
            NodeKind.STRUCT,
            NodeKind.UNION,
            NodeKind.ENUM,
        }
        live_bindings: dict[str, int] = {}
        frames: list[list[str]] = []
        seen: set[int] = set()
        # Work items run last-in first-out: ("node", value), ("enter", None),
        # ("exit", None) or ("bind", name). `schedule` pushes a sequence so it
        # runs in the given order.
        work: list[tuple[str, Any]] = [("node", node)]

        def schedule(items: list[tuple[str, Any]]) -> None:
            work.extend(reversed(items))

        def child_items(value: ASTNode, skip: tuple[str, ...] = ()) -> list[tuple[str, Any]]:
            return [
                ("node", child)
                for field_name, child in value.__dict__.items()
                if field_name not in skip and isinstance(child, (ASTNode, list, tuple))
            ]

        def fields(value: ASTNode, names: tuple[str, ...]) -> list[tuple[str, Any]]:
            return [("node", getattr(value, name, None)) for name in names]

        while work:
            op, value = work.pop()
            if op == "enter":
                frames.append([])
                continue
            if op == "exit":
                for name in frames.pop():
                    live_bindings[name] -= 1
                continue
            if op == "bind":
                # Top-level names are not locals; only alias names and the
                # module's own function names matter.
                if frames and (value in aliases or value in sibling_names):
                    frames[-1].append(value)
                    live_bindings[value] = live_bindings.get(value, 0) + 1
                continue
            if isinstance(value, (list, tuple)):
                schedule([("node", item) for item in value])
                continue
            if not isinstance(value, ASTNode) or id(value) in seen:
                continue
            seen.add(id(value))
            kind = value.kind

            if clash_aliases:
                declarations = []
                if frames and kind in binding_decl_kinds:
                    declarations.append((value.name, value))
                if kind in (NodeKind.FUNCTION, NodeKind.STRUCT, NodeKind.UNION):
                    declarations.extend((item.name, item) for item in value.generic_params or [])
                if kind == NodeKind.FUNCTION:
                    declarations.extend((item.name, item) for item in value.parameters or [])
                elif kind in (NodeKind.FOR_IN, NodeKind.FOR_IN_INDEXED):
                    declarations.extend([(value.index_var, value), (value.iterator, value)])
                elif kind == NodeKind.CASE_BRANCH:
                    declarations.extend(
                        (pattern.name, pattern) for pattern in value.patterns or []
                        if pattern.kind == NodeKind.PATTERN_ENUM
                        or getattr(pattern, "is_capture_pattern", False)
                    )
                for name, declaration in declarations:
                    if name in clash_aliases:
                        alias_clash_errors.append(SemanticError.from_type(
                            SemanticErrorType.ALREADY_DEFINED,
                            span=declaration.span,
                            filename=source_file,
                            context=f"Local '{name}' conflicts with this file's import alias",
                        ))

            if kind == NodeKind.CALL and value.function and value.function.kind == NodeKind.FIELD_ACCESS:
                obj = value.function.object
                if (
                    obj
                    and obj.kind == NodeKind.IDENTIFIER
                    and obj.name in aliases
                    and not live_bindings.get(obj.name)
                ):
                    value.file_module_call = (
                        self._module_emit_prefix(aliases[obj.name]),
                        value.function.field or "",
                    )

            if (
                sibling_names
                and kind == NodeKind.CALL
                and value.function
                and value.function.kind == NodeKind.IDENTIFIER
                and value.function.name in sibling_names
            ):
                if live_bindings.get(value.function.name):
                    # A nested declaration (e.g. a nested function) captures
                    # this call, so it is not the module sibling. Mark that
                    # so the checker does not mistake the merged top-level
                    # sibling for the callee: nested declarations leave no
                    # symbol for it to tell apart.
                    value.locally_bound_call = True
                else:
                    value.file_module_call = (sibling_prefix, value.function.name)

            if kind == NodeKind.FUNCTION:
                scoped = ("generic_params", "parameters", "return_type", "body")
                binds = [
                    ("bind", item.name)
                    for item in list(value.generic_params or []) + list(value.parameters or [])
                ]
                schedule(
                    [("bind", value.name), *child_items(value, scoped), ("enter", None), *binds]
                    + fields(value, scoped)
                    + [("exit", None)]
                )
            elif kind in binding_decl_kinds:
                schedule([*child_items(value), ("bind", value.name)])
            elif kind == NodeKind.BLOCK:
                scoped = ("statements",)
                schedule(
                    [*child_items(value, scoped), ("enter", None)]
                    + fields(value, scoped)
                    + [("exit", None)]
                )
            elif kind == NodeKind.IF_STMT:
                scoped = ("then_stmt", "else_stmt")
                schedule(
                    [*child_items(value, scoped)]
                    + [("enter", None), ("node", value.then_stmt), ("exit", None)]
                    + [("enter", None), ("node", value.else_stmt), ("exit", None)]
                )
            elif kind == NodeKind.WHILE:
                scoped = ("body",)
                schedule(
                    [*child_items(value, scoped), ("enter", None)]
                    + fields(value, scoped)
                    + [("exit", None)]
                )
            elif kind == NodeKind.FOR:
                scoped = ("init", "condition", "update", "body")
                schedule(
                    [*child_items(value, scoped), ("enter", None)]
                    + fields(value, scoped)
                    + [("exit", None)]
                )
            elif kind in (NodeKind.FOR_IN, NodeKind.FOR_IN_INDEXED):
                scoped = ("body",)
                schedule(
                    [*child_items(value, scoped), ("enter", None)]
                    + [("bind", value.index_var), ("bind", value.iterator)]
                    + fields(value, scoped)
                    + [("exit", None)]
                )
            elif kind in (NodeKind.MATCH, NodeKind.MATCH_EXPR):
                scoped = ("else_case",)
                schedule(
                    [*child_items(value, scoped), ("enter", None)]
                    + fields(value, scoped)
                    + [("exit", None)]
                )
            elif kind == NodeKind.CASE_BRANCH:
                binds = [
                    ("bind", pattern.name)
                    for pattern in value.patterns or []
                    if isinstance(pattern, ASTNode)
                    and pattern.kind == NodeKind.PATTERN_IDENTIFIER
                    and pattern.name != "_"
                ]
                schedule([("enter", None), *binds, *child_items(value), ("exit", None)])
            else:
                schedule(child_items(value))

    def _combined_program_for_file_modules(
        self,
        ast: ASTNode,
        loaded_modules: list[Any],
        *,
        module_resolver: Any,
    ) -> ASTNode:
        module_decls: list[ASTNode] = []
        files = [(info.ast, info.file_path) for info in loaded_modules
                 if info.ast is not None and not module_resolver.is_virtual_module(info.path)]
        files.append((ast, str(module_resolver.entry_root / "<entry>")))
        written_names = set()
        work = [program for program, _ in files]
        while work:
            node = work.pop()
            if node.name:
                written_names.add(node.name)
            for value in vars(node).values():
                if isinstance(value, ASTNode):
                    work.append(value)
                elif isinstance(value, list):
                    work.extend(child for child in value if isinstance(child, ASTNode))
        seen_paths = set()
        for index, (program, path) in enumerate(files):
            if path in seen_paths:
                continue
            seen_paths.add(path)
            for decl in program.declarations or []:
                decl.file_scope = path
                decl.module_index = index
                decl.module_entry = program is ast
                if decl.name and program is not ast:
                    module_path = module_resolver.file_module_key(path)
                    identity = self._module_emit_prefix(module_path) + decl.name
                    while identity in written_names:
                        identity += "_"
                    written_names.add(identity)
                    decl.module_identity_name = identity
                if decl.kind == NodeKind.IMPORT and not module_resolver.is_virtual_module(decl.module_path or ""):
                    module = module_resolver.get_module(decl.module_path, path if program is not ast else None)
                    decl.target_file_scope = module.file_path
                module_decls.append(decl)
            work = list(program.declarations or [])
            while work:
                node = work.pop()
                vars(node).pop("file_module_call", None)
                vars(node).pop("module_emit_prefix", None)
                for value in vars(node).values():
                    if isinstance(value, ASTNode):
                        work.append(value)
                    elif isinstance(value, list):
                        work.extend(child for child in value if isinstance(child, ASTNode))
        return ASTNode(kind=NodeKind.PROGRAM, declarations=module_decls, span=ast.span)

    def _lower_file_module_bindings(self, program: ASTNode, symbols: Any) -> None:
        # File scopes have already resolved every use. The later whole-program
        # passes receive unique declaration keys in original emission order.
        if not symbols.file_scopes:
            return
        work = list(program.declarations or [])
        while work:
            node = work.pop()
            for value in vars(node).values():
                if isinstance(value, ASTNode):
                    work.append(value)
                elif isinstance(value, list):
                    work.extend(child for child in value if isinstance(child, ASTNode))
            bound = symbols.resolved_uses.get(id(node))
            target = bound.node if bound is not None else None
            identity = getattr(target, "module_identity_name", None)
            if identity:
                node.source_name = node.name or node.field or node.struct_type
                if node.kind == NodeKind.FIELD_ACCESS:
                    node.kind = NodeKind.IDENTIFIER
                    node.name = identity
                    node.object = None
                    node.field = None
                elif node.kind in {NodeKind.IDENTIFIER, NodeKind.TYPE_IDENTIFIER, NodeKind.PATTERN_IDENTIFIER}:
                    node.name = identity
                elif node.kind == NodeKind.STRUCT_INIT:
                    node.struct_type = identity
                elif node.kind == NodeKind.PATTERN_ENUM:
                    node.enum_type = identity
            if getattr(node, "module_identity_name", None):
                node.source_name = node.name
                node.name = node.module_identity_name
        for scope in symbols.file_scopes.values():
            for symbol in scope.symbols.values():
                identity = getattr(symbol.node, "module_identity_name", None)
                if identity:
                    symbols.global_scope.symbols[identity] = symbol
        symbols.global_scope.symbols.update(symbols.current_scope.symbols)

    def _backend_unsupported_feature_errors(
        self,
        *,
        ast: ASTNode,
        filename: str,
        source_lines: list[str],
    ) -> list[SemanticError]:
        """Reject parsed syntax that currently has no backend ABI/lowering."""
        errors: list[SemanticError] = []
        stack: list[Any] = [ast]
        seen: set[int] = set()

        while stack:
            value = stack.pop()
            if isinstance(value, ASTNode):
                node_id = id(value)
                if node_id in seen:
                    continue
                seen.add(node_id)

                if getattr(value, "is_variadic", False):
                    errors.append(
                        SemanticError.from_type(
                            SemanticErrorType.UNSUPPORTED_FEATURE,
                            span=value.span,
                            filename=filename,
                            source_lines=source_lines,
                            custom_message=(
                                "Variadic parameters are not supported; "
                                "pass a slice instead"
                            ),
                        )
                    )

                stack.extend(value.__dict__.values())
            elif isinstance(value, (list, tuple)):
                stack.extend(value)

        return errors

    def _finish_with_failure(
        self,
        result: CompilationResult,
        exit_code: ExitCode,
        category: str,
        message: str,
        start_time: float,
        *,
        compiler_error: Optional[CompilerError] = None,
        semantic_errors: Optional[list[Any]] = None,
        exception: Optional[Exception] = None,
    ) -> CompilationResult:
        if semantic_errors:
            errors = list(semantic_errors)
        else:
            errors = [err for err in (compiler_error, exception) if err is not None]
        details = [self._error_to_detail(err, result.input_path, category) for err in errors]

        result.ok = False
        result.exit_code = exit_code
        result.failure = FailureInfo(
            category=category,
            message=message,
            details=details,
            span=details[0].get("span") if details else None,
            exception_type=type(exception).__name__ if exception else None,
            errors=errors,
        )
        result.timing_ms = int((perf_counter() - start_time) * 1000)

        if self.output_format == OutputFormat.JSON:
            print(_safe_json_dumps(self.to_json_payload(result)))
        else:
            display_failure(result.failure, error_console)

        return result

    @staticmethod
    def _attach_source_lines(error: CompilerError, entry_path: str, entry_lines: list[str]) -> None:
        """Give an error the lines of the file it names, for the snippet.

        Errors raised while loading an imported module name that module's
        file; the resolver's parser does not attach its lines.
        """
        if error.source_lines:
            return
        if not error.filename or error.filename == entry_path:
            error.source_lines = entry_lines
            return
        try:
            error.source_lines = Path(error.filename).read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeDecodeError):
            # No snippet; the header still names the file and position.
            return

    def to_json_payload(self, result: CompilationResult) -> dict[str, Any]:
        formatted = self.json_formatter.format_compilation(
            result.tokens or [],
            result.ast,
            result.source_code,
            result.input_path,
        )

        diagnostics: list[dict[str, Any]] = []
        if not result.ok and result.failure is not None:
            diagnostics = list(result.failure.details)

        payload: dict[str, Any] = {
            "schema_version": JSON_SCHEMA_VERSION,
            "mode": result.mode.value,
            "status": "ok" if result.ok else "error",
            "exit_code": int(result.exit_code),
            "input": result.input_path,
            "backend": result.backend,
            "timing_ms": result.timing_ms,
            "stages": {},
            "artifacts": {},
            "diagnostics": diagnostics,
        }

        if "tokenize" in result.stages:
            payload["stages"]["tokenize"] = {
                **result.stages["tokenize"],
                "tokens": formatted["tokens"],
            }

        if "parse" in result.stages:
            parse_stage = {
                **result.stages["parse"],
                "ast": formatted["ast"] if result.stages["parse"].get("ok") else None,
            }
            if not parse_stage.get("ok"):
                # Always expose message+span on failed parse stages (PAR-14).
                if not parse_stage.get("message") and result.failure is not None:
                    parse_stage["message"] = result.failure.message
                if not parse_stage.get("span") and result.failure is not None:
                    parse_stage["span"] = result.failure.span
            payload["stages"]["parse"] = parse_stage

        if result.semantic_results is not None:
            semantic_stage = result.stages.get("semantic", {})
            payload["stages"]["semantic"] = {
                "ok": semantic_stage.get("ok", False),
                "passes": result.semantic_results.get("passes", []),
                "errors": [
                    self._error_to_detail(err, result.input_path, "semantic")
                    for err in result.semantic_results.get("errors", [])
                ],
            }
            if "ms" in semantic_stage:
                payload["stages"]["semantic"]["ms"] = semantic_stage["ms"]

        if "safety" in result.stages:
            payload["stages"]["safety"] = {
                "ok": result.stages["safety"].get("ok", False),
                "ms": result.stages["safety"].get("ms", 0),
                "error_count": result.stages["safety"].get("error_count", 0),
            }

        if "codegen" in result.stages:
            codegen_stage = result.stages["codegen"]
            payload["stages"]["codegen"] = {
                "ok": codegen_stage.get("ok", False),
            }
            if "ms" in codegen_stage:
                payload["stages"]["codegen"]["ms"] = codegen_stage["ms"]
            if result.codegen_result is not None:
                payload["stages"]["codegen"]["bytes"] = result.codegen_result.get(
                    "bytes", 0
                )
                payload["stages"]["codegen"]["output_code"] = result.codegen_result.get(
                    "output_code", ""
                )
            elif "bytes" in codegen_stage:
                payload["stages"]["codegen"]["bytes"] = codegen_stage["bytes"]

        if result.output_path and Path(result.output_path).exists():
            payload["artifacts"]["output_path"] = result.output_path
        if result.doc_path and Path(result.doc_path).exists():
            payload["artifacts"]["doc_path"] = result.doc_path

        if not result.ok and result.failure is not None:
            payload["error"] = {
                "category": result.failure.category,
                "message": result.failure.message,
                "details": result.failure.details,
                "span": result.failure.span,
                "exception_type": result.failure.exception_type,
            }

        return payload

    def _error_to_detail(self, err: Any, file_path: str, category: str) -> dict[str, Any]:
        """One `error.details` entry. `message` carries no location prefix;
        `file` and `span` hold the location."""
        is_compiler_error = isinstance(err, CompilerError)
        detail: dict[str, Any] = {
            "type": (
                type(err).__name__ if is_compiler_error
                else _CATEGORY_DETAIL_TYPES.get(category, "CompilerError")
            ),
            "code": error_code(err),
            "message": err.message if is_compiler_error else str(err),
            "hint": error_hint(err),
            "file": getattr(err, "filename", None) or file_path,
        }
        span = getattr(err, "span", None)
        if span is not None:
            detail["span"] = {
                "start_line": getattr(span, "start_line", None),
                "start_column": getattr(span, "start_column", None),
                "end_line": getattr(span, "end_line", None),
                "end_column": getattr(span, "end_column", None),
                "length": getattr(span, "length", None),
            }
        return detail

    @staticmethod
    def _file_defines_top_level_main(input_path: Path) -> bool:
        """Return True if the file parses and defines a top-level 'main' function."""
        try:
            source_code = input_path.read_text(encoding="utf-8")
            tokens = Tokenizer(source_code, filename=str(input_path)).tokenize()
            ast = Parser(
                tokens,
                filename=str(input_path),
                source_lines=source_code.splitlines() if source_code else [],
            ).parse()
        except (OSError, UnicodeDecodeError, CompilerError):
            # Let compile_file report the exact I/O, tokenize, or parse failure.
            return False
        for declaration in ast.declarations or []:
            if declaration.kind == NodeKind.FUNCTION and declaration.name == "main":
                return True
        return False

    def compile_project(self, project_root: str, output_dir: str = "build") -> bool:
        """
        Compile all .a7 files in a project directory.
        """
        project_path = Path(project_root)
        if not project_path.exists():
            print(f"Project directory not found: {project_root}", file=sys.stderr)
            return False

        a7_files = sorted(project_path.rglob("*.a7"))
        if not a7_files:
            print(f"No .a7 files found in {project_root}", file=sys.stderr)
            return False

        if self.verbose:
            print(f"Found {len(a7_files)} source files")

        success_count = 0
        extension = self._get_backend_extension()
        previous_is_library = self.is_library
        try:
            for a7_file in a7_files:
                rel_path = a7_file.relative_to(project_path)
                output_path = Path(output_dir) / rel_path.with_suffix(extension)
                # Entry files define top-level `main`; helper modules compile as libraries.
                self.is_library = (
                    previous_is_library or not self._file_defines_top_level_main(a7_file)
                )
                if self.compile_file(str(a7_file), str(output_path)):
                    success_count += 1
        finally:
            self.is_library = previous_is_library

        if success_count == len(a7_files):
            if self.verbose:
                print(f"Successfully compiled {success_count}/{len(a7_files)} files")
            return True

        print(
            f"Compilation failed: {success_count}/{len(a7_files)} files compiled",
            file=sys.stderr,
        )
        return False

    def _generate_output_path(self, input_path: str) -> str:
        return str(Path(input_path).with_suffix(self._get_backend_extension()))

    def _get_backend_extension(self) -> str:
        try:
            return get_backend(self.backend).file_extension
        except ValueError:
            # Keep compile-mode output-path generation resilient for invalid backends.
            return ".out"


def compile_a7_file(
    input_path: str,
    output_path: Optional[str] = None,
    *,
    backend: str = "zig",
    verbose: bool = False,
    mode: CompileMode | str = CompileMode.COMPILE,
    output_format: OutputFormat | str = OutputFormat.HUMAN,
    doc_path: Optional[str] = None,
) -> bool:
    """
    Convenience function to compile a single A7 file.
    """
    compiler = A7Compiler(
        backend=backend,
        verbose=verbose,
        mode=mode,
        output_format=output_format,
        doc_path=doc_path,
    )
    return compiler.compile_file(input_path, output_path)


def compile_a7_project(
    project_root: str,
    output_dir: str = "build",
    verbose: bool = False,
) -> bool:
    """
    Convenience function to compile an A7 project.
    """
    compiler = A7Compiler(verbose=verbose, mode=CompileMode.COMPILE)
    return compiler.compile_project(project_root, output_dir)
