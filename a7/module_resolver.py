"""
Module resolution system for A7.

Handles import statements, module loading, and dependency management.
"""

from collections import deque
from typing import Dict, List, Optional, Set, Tuple
from dataclasses import dataclass
from pathlib import Path
from importlib.resources import files

from a7.ast_nodes import ASTNode, NodeKind
from a7.symbol_table import Symbol, SymbolKind, SymbolTable, ModuleTable
from a7.errors import CompilerError, ImportError as A7ImportError, ParseError, SemanticError, SemanticErrorType
from a7.stdlib import StdlibRegistry
from a7.tokens import TokenizerError
from a7.types import UNKNOWN


@dataclass
class ModuleInfo:
    """Information about a loaded module."""
    path: str  # Module path (e.g., "io", "math/vector")
    file_path: str  # Actual file path
    ast: Optional[ASTNode] = None  # Parsed AST
    symbols: Optional[SymbolTable] = None  # Symbol table after analysis
    dependencies: List[str] = None  # List of imported module paths

    def __post_init__(self):
        if self.dependencies is None:
            self.dependencies = []


class ModuleResolver:
    """
    Resolves and loads A7 modules.

    Handles:
    1. Module path resolution (finding files)
    2. Module loading and parsing
    3. Dependency management
    4. Circular dependency detection
    5. Import statement processing
    """

    def __init__(self, search_paths: Optional[List[str]] = None):
        """
        Initialize module resolver.

        Args:
            search_paths: Directories to search for modules
        """
        self.search_paths = search_paths or ["."]
        self.entry_root = Path(self.search_paths[0]).resolve()
        # File keys are root-relative real paths; leading / reserves stdlib cache keys.
        self.loaded_modules: Dict[str, ModuleInfo] = {}
        # Hardlinks share one module identity: first-seen cache key wins.
        self._inode_to_key: Dict[Tuple[int, int], str] = {}
        self.module_table = ModuleTable()
        self.stdlib = StdlibRegistry()
        # Public source modules are separate from private prelude declarations.
        self.source_root = Path(str(files("a7.stdlib").joinpath("sources", "std"))).resolve()

        # Track currently loading modules for circular dependency detection
        self.loading_stack: List[str] = []

        # Built-in stdlib modules are virtual modules backed by StdlibRegistry
        # symbols and backend mappings rather than on-disk .a7 files.
        self.virtual_modules: Set[str] = self.stdlib.public_module_paths()

    @staticmethod
    def _file_inode(file_path: str) -> Tuple[int, int]:
        """Device and inode identity for hardlink-aware module keys."""
        st = Path(file_path).stat()
        return (st.st_dev, st.st_ino)

    def _cache_key_for_file(self, file_path: str) -> str:
        """Stable module cache key; hardlinks reuse the first-seen spelling."""
        inode = self._file_inode(file_path)
        existing = self._inode_to_key.get(inode)
        if existing is not None:
            return existing
        try:
            path = Path(file_path).resolve()
        except OSError as error:
            raise A7ImportError(f"Cannot resolve module file '{file_path}': {error}") from error
        if path.is_relative_to(self.source_root):
            key = "/stdlib-source/" + path.relative_to(self.source_root).with_suffix("").as_posix()
        else:
            key = path.relative_to(self.entry_root).with_suffix("").as_posix()
        self._inode_to_key[inode] = key
        return key

    def _is_safe_module_path(self, module_path: str) -> bool:
        # Reject null bytes (would crash Path.exists with ValueError),
        # backslashes (cross-platform path-traversal vector), and any
        # absolute paths. Parent-relative paths are checked against entry_root.
        # Empty or whitespace-only paths are also rejected.
        if not module_path or not module_path.strip():
            return False
        if "\x00" in module_path or "\\" in module_path:
            return False
        path = Path(module_path)
        return not path.is_absolute()

    def file_module_key(self, file_path: str) -> str:
        """Public spelling for callers; hardlink-aware via `_cache_key_for_file`."""
        return self._cache_key_for_file(file_path)

    def is_virtual_module(self, module_path: str) -> bool:
        """Return True when an import is provided by the built-in stdlib registry."""
        return module_path in self.virtual_modules

    def _canonical_import_key(self, module_path: str, importing_file: Optional[str] = None) -> str:
        """Canonical identity for duplicate-import comparison (L26).

        File modules key on device+inode, so alternate spellings
        (`helper` vs `./helper`), parent-relative segments, symlinks and
        hardlinks compare equal. Virtual stdlib modules key on their
        canonical registry name. Unresolvable paths fall back to the raw
        spelling; the missing-module diagnostic reports them.
        """
        if self.is_virtual_module(module_path):
            canonical = self.stdlib.canonical_module_name(module_path)
            return f"virtual:{canonical or module_path}"
        file_path = self.resolve_module_path(module_path, importing_file)
        if file_path is not None:
            dev, ino = self._file_inode(file_path)
            return f"file:{dev}:{ino}"
        return f"unresolved:{module_path}"

    @staticmethod
    def _raise_on_duplicate_imports(
        import_decls: list,
        filename: str,
        source_lines: list,
        key_of,
    ) -> None:
        """Reject importing the same file twice in one file (L26).

        Each file gets its own check: different files importing the same
        module stays legal.
        """
        seen: dict[str, object] = {}
        for decl in import_decls:
            module_path = decl.module_path or ""
            try:
                key = key_of(module_path)
            except A7ImportError as error:
                raise A7ImportError(
                    error.message, span=decl.span, filename=filename,
                    source_lines=source_lines,
                ) from error
            if key in seen:
                raise SemanticError.from_type(
                    SemanticErrorType.IMPORT_NAME_CONFLICT,
                    span=decl.span,
                    filename=filename,
                    source_lines=source_lines,
                    context=(
                        f"Duplicate import of '{module_path}': "
                        "importing the same file twice in one file "
                        "is a compile error"
                    ),
                )
            seen[key] = decl

    def resolve_module_path(self, module_path: str, importing_file: Optional[str] = None) -> Optional[str]:
        """
        Resolve a module path to a file path.

        Args:
            module_path: Module path (e.g., "io", "math/vector")
            importing_file: File whose folder supplies the relative import base

        Returns:
            Absolute path inside the entry root or public package sources, or None
        """
        if not self._is_safe_module_path(module_path):
            return None
        requested_path = module_path
        try:
            if module_path.startswith("std/"):
                if any(part in {"", ".", ".."} for part in module_path.split("/")):
                    return None
                search_paths = [self.source_root]
                module_path = module_path[4:]
                boundary = self.source_root
            elif importing_file and Path(importing_file).resolve().is_relative_to(self.source_root):
                search_paths = [Path(importing_file).resolve().parent]
                boundary = self.source_root
            else:
                boundary = self.entry_root
                search_paths = (
                    [Path(importing_file).resolve().parent]
                    if importing_file else [self.entry_root, *self.search_paths]
                )
            for search_path in search_paths:
                # Convert module path to file path
                # "io" -> "io.a7"
                # "math/vector" -> "math/vector.a7"
                candidates = [
                    Path(search_path) / f"{module_path}.a7",
                    Path(search_path) / module_path / "mod.a7",  # Directory module
                ]

                for candidate in candidates:
                    if candidate.exists() and candidate.is_file() and candidate.resolve().is_relative_to(boundary):
                        return str(candidate.resolve())

            return None
        except OSError as error:
            raise A7ImportError(f"Cannot resolve module '{requested_path}': {error}") from error

    def load_module(self, module_path: str, importing_file: Optional[str] = None) -> Optional[ModuleInfo]:
        """Load dependencies in source order without using the Python call stack."""
        initial_depth = len(self.loading_stack)
        active = set(self.loading_stack)
        # An exit event completes a cached module after all its imports finish.
        # Enter events carry the importing declaration for unlocated errors.
        pending = [(False, module_path, importing_file, None)]
        try:
            while pending:
                exiting, path, importer, origin = pending.pop()
                if exiting:
                    active.remove(self.loading_stack.pop())
                    continue
                try:
                    if path.startswith("std/"):
                        if not self._is_safe_module_path(path) or any(part in {"", ".", ".."} for part in path.split("/")):
                            raise A7ImportError(f"Invalid reserved module path '{path}'")
                        try:
                            parent = Path(importer).resolve().parent if importer else self.entry_root
                            shadow = any(candidate.is_file() for base in {parent, self.entry_root}
                                         for candidate in (base / (path + ".a7"), base / path / "mod.a7"))
                        except OSError as error:
                            raise A7ImportError(f"Cannot check reserved module '{path}': {error}") from error
                        if shadow:
                            raise A7ImportError(f"Module path '{path}' is reserved for the standard library; remove the project shadow")
                    if self.is_virtual_module(path):
                        self._load_virtual_module(path)
                        continue
                    file_path = self.resolve_module_path(path, importer)
                    if not file_path:
                        raise A7ImportError(f"Module '{path}' not found")
                    key = self._cache_key_for_file(file_path)
                    # Check active identities before the cache, including alternate
                    # spellings, symlinks and hardlinks of the same inode.
                    if key in active:
                        cycle = " -> ".join(self.loading_stack + [key])
                        raise SemanticError(f"Circular dependency detected: {cycle}")
                    if key in self.loaded_modules:
                        continue
                    self.loading_stack.append(key)
                    active.add(key)
                    module_info, imports, source_lines = self._read_module(key, file_path)
                    self._raise_on_duplicate_imports(
                        imports, file_path, source_lines,
                        lambda imported: self._canonical_import_key(imported, file_path),
                    )
                    self.module_table.register_module(key, module_info.symbols)
                    self.loaded_modules[key] = module_info
                    pending.append((True, key, None, None))
                    for declaration in reversed(imports):
                        pending.append((False, declaration.module_path or "", file_path,
                                        (declaration, file_path, source_lines)))
                except CompilerError as error:
                    if error.span is not None or origin is None:
                        raise
                    # Tokenize and parse failures keep their own stage and
                    # their dependency-file span; only other failures gain
                    # the importing declaration's span below.
                    if isinstance(error, (TokenizerError, ParseError)):
                        raise
                    declaration, filename, lines = origin
                    if isinstance(error, A7ImportError):
                        raise A7ImportError(
                            error.message, span=declaration.span,
                            filename=filename, source_lines=lines,
                        ) from error
                    raise SemanticError(
                        error.message, span=declaration.span, filename=filename,
                        source_lines=lines,
                    ) from error
            return self.get_module(module_path, importing_file)
        except BaseException:
            # A partially loaded module must not become a successful cache hit
            # on retry. Completed dependencies retain their existing identities.
            for path in self.loading_stack[initial_depth:]:
                self.loaded_modules.pop(path, None)
                self.module_table.modules.pop(path, None)
            raise
        finally:
            del self.loading_stack[initial_depth:]

    def _read_module(
        self, module_path: str, file_path: str,
    ) -> tuple[ModuleInfo, List[ASTNode], List[str]]:
        """Parse one file and collect its imports without loading dependencies."""
        from a7.tokens import Tokenizer
        from a7.parser import Parser
        from a7.passes.name_resolution import NameResolutionPass

        try:
            with open(file_path, "r", encoding="utf-8") as source_file:
                source = source_file.read()
        except (OSError, UnicodeDecodeError) as exc:
            raise A7ImportError(
                f"Cannot read module '{module_path}': {exc}",
            ) from exc
        # Tokenizer and parser errors propagate unchanged so the caller
        # keeps their original stage (tokenize 4, parse 5).
        tokens = Tokenizer(source, file_path).tokenize()
        source_lines = source.splitlines()
        ast = Parser(tokens, file_path, source_lines).parse()
        self._attach_source_context(ast, file_path, source_lines)
        name_pass = NameResolutionPass()
        name_pass.analyze(ast, file_path, include_prelude=False)
        imports = [decl for decl in ast.declarations or [] if decl.kind == NodeKind.IMPORT]
        module_info = ModuleInfo(
            path=module_path,
            file_path=file_path,
            ast=ast,
            symbols=name_pass.symbols,
            dependencies=[decl.module_path or "" for decl in imports],
        )
        return module_info, imports, source_lines

    @staticmethod
    def _attach_source_context(root: ASTNode, filename: str, lines: List[str]) -> None:
        """Keep module origins when declarations enter the combined program."""
        stack = [root]
        seen = set()
        while stack:
            node = stack.pop()
            if id(node) in seen:
                continue
            seen.add(id(node))
            if node.span is not None:
                node.span.origin_file = filename
                node.span.origin_lines = lines
            for value in node.__dict__.values():
                if isinstance(value, ASTNode):
                    stack.append(value)
                elif isinstance(value, (list, tuple)):
                    stack.extend(child for child in value if isinstance(child, ASTNode))

    def process_imports(self, program: ASTNode, importing_file: Optional[str] = None) -> List[str]:
        """
        Extract and process all import statements from a program.

        Args:
            program: Program AST node

        Returns:
            List of imported module paths
        """
        imports = []

        if program.kind != NodeKind.PROGRAM:
            return imports

        # Find all import declarations
        for decl in program.declarations or []:
            if decl.kind == NodeKind.IMPORT:
                module_path = decl.module_path or ""
                imports.append(module_path)

                try:
                    resolved = None
                    if not self.is_virtual_module(module_path):
                        resolved = self.resolve_module_path(module_path, importing_file)
                    table_path = module_path
                    if resolved is not None:
                        table_path = self._cache_key_for_file(resolved)
                except A7ImportError as error:
                    raise A7ImportError(
                        error.message, span=decl.span, filename=importing_file,
                        source_lines=getattr(decl.span, "origin_lines", None),
                    ) from error
                # Process different import types
                if decl.alias:
                    # import "io" as console
                    self.module_table.add_alias(decl.alias, table_path)
                elif decl.is_using:
                    # using import is rejected at name resolution; keep no binding.
                    pass
                elif decl.imported_items:
                    # import "vector" { Vec3, dot }
                    for item in decl.imported_items:
                        self.module_table.add_named_import(item, table_path)

        return imports

    def load_program_dependencies(self, program: ASTNode, current_path: str) -> List[ModuleInfo]:
        """
        Load all dependencies of a program.

        Args:
            program: Program AST node
            current_path: Current module path

        Returns:
            List of loaded module infos
        """
        self.entry_root = Path(current_path).resolve().parent
        # Extract imports
        import_paths = self.process_imports(program, current_path)

        import_decls = [
            decl for decl in program.declarations or []
            if decl.kind == NodeKind.IMPORT
        ]
        import_declarations = {decl.module_path or "": decl for decl in import_decls}
        try:
            source_lines = Path(current_path).read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeDecodeError):
            source_lines = []
        self._raise_on_duplicate_imports(
            import_decls, current_path, source_lines,
            lambda imported: self._canonical_import_key(imported, current_path),
        )
        # Load each imported module and, transitively, every module they
        # import. FIFO order keeps the combined-program merge deterministic:
        # direct imports first, then their dependencies.
        loaded = []
        seen: Set[str] = set()
        queue = [(path, current_path, import_declarations.get(path)) for path in import_paths]
        while queue:
            module_path, importer, declaration = queue.pop(0)
            try:
                identity = self._canonical_import_key(module_path, importer)
                if identity in seen:
                    continue
                seen.add(identity)
                module_info = self.load_module(module_path, importer)
            except CompilerError as error:
                if error.span is not None:
                    raise
                if declaration is None:
                    raise
                if isinstance(error, A7ImportError):
                    raise A7ImportError(
                        error.message, span=declaration.span,
                        filename=importer,
                        source_lines=getattr(declaration.span, "origin_lines", None),
                    ) from error
                if isinstance(error, (TokenizerError, ParseError)):
                    raise
                raise SemanticError(
                    f"Error loading module '{module_path}': {error.message}",
                    span=declaration.span, filename=importer,
                ) from error
            if module_info:
                loaded.append(module_info)
                declarations = {
                    decl.module_path or "": decl
                    for decl in (module_info.ast.declarations if module_info.ast else []) or []
                    if decl.kind == NodeKind.IMPORT
                }
                for transitive in module_info.dependencies:
                    queue.append((transitive, module_info.file_path, declarations.get(transitive)))

        return loaded

    def get_module(self, module_path: str, importing_file: Optional[str] = None) -> Optional[ModuleInfo]:
        """Look up an import in the same file-relative context used when loading it."""
        if self.is_virtual_module(module_path):
            return self.loaded_modules.get(f"/stdlib/{self.stdlib.canonical_module_name(module_path)}")
        file_path = self.resolve_module_path(module_path, importing_file)
        if file_path is None:
            return None
        return self.loaded_modules.get(self._cache_key_for_file(file_path))

    def is_loaded(self, module_path: str, importing_file: Optional[str] = None) -> bool:
        """Check if an import's canonical module is loaded."""
        return self.get_module(module_path, importing_file) is not None

    def get_module_table(self) -> ModuleTable:
        """Get the module table."""
        return self.module_table

    def _load_virtual_module(self, module_path: str) -> ModuleInfo:
        """Load a built-in stdlib module into the same cache/table as file modules."""
        canonical_name = self.stdlib.canonical_module_name(module_path)
        if canonical_name is None:
            raise SemanticError(f"Unknown virtual stdlib module '{module_path}'")

        key = f"/stdlib/{canonical_name}"
        if key in self.loaded_modules:
            module_info = self.loaded_modules[key]
            self.module_table.register_module(module_path, module_info.symbols)
            return module_info

        module = self.stdlib.modules.get(canonical_name)
        if module is None:
            raise SemanticError(f"Stdlib module '{module_path}' is not registered")

        symbols = SymbolTable()
        for func in module.functions.values():
            symbols.define(Symbol(
                name=func.name,
                kind=SymbolKind.FUNCTION,
                type=UNKNOWN,
                is_mutable=False,
            ))

        module_info = ModuleInfo(
            path=module_path,
            file_path=f"<stdlib:{module_path}>",
            ast=None,
            symbols=symbols,
            dependencies=[],
        )
        self.module_table.register_module(module_path, symbols)
        if canonical_name != module_path:
            self.module_table.register_module(canonical_name, symbols)
        self.loaded_modules[key] = module_info
        return module_info

    def topological_sort(self) -> List[str]:
        """
        Get modules in dependency order (topological sort).

        Returns:
            List of module paths in order such that dependencies come first
        """
        # Build dependency graph (edges point from dependency -> dependent).
        graph: Dict[str, List[str]] = {
            module_key: [] for module_key in self.loaded_modules
        }
        in_degree: Dict[str, int] = {
            module_key: 0 for module_key in self.loaded_modules
        }

        for module_key, module_info in self.loaded_modules.items():
            seen_deps: Set[str] = set()
            for dependency in module_info.dependencies:
                loaded = self.get_module(dependency, module_info.file_path)
                if loaded is None:
                    continue
                if self.is_virtual_module(dependency):
                    dep_key = f"/stdlib/{self.stdlib.canonical_module_name(dependency)}"
                else:
                    dep_key = self._cache_key_for_file(loaded.file_path)
                if dep_key in in_degree and dep_key not in seen_deps:
                    seen_deps.add(dep_key)
                    graph[dep_key].append(module_key)
                    in_degree[module_key] += 1

        # Kahn's algorithm
        queue = deque(m for m, degree in in_degree.items() if degree == 0)
        result = []

        while queue:
            module = queue.popleft()
            result.append(module)

            for dependent in graph.get(module, []):
                in_degree[dependent] -= 1
                if in_degree[dependent] == 0:
                    queue.append(dependent)

        # Check for cycles
        if len(result) != len(self.loaded_modules):
            raise SemanticError(
                "Circular dependency detected in module graph"
            )

        return [self.loaded_modules[key].path for key in result]

    def clear(self) -> None:
        """Clear all loaded modules."""
        self.loaded_modules.clear()
        self.loading_stack.clear()
        self.module_table = ModuleTable()

    def add_search_path(self, path: str) -> None:
        """Add a directory to the module search path."""
        if path not in self.search_paths:
            self.search_paths.append(path)

    def remove_search_path(self, path: str) -> None:
        """Remove a directory from the module search path."""
        if path in self.search_paths:
            self.search_paths.remove(path)

    def get_search_paths(self) -> List[str]:
        """Get the current module search paths."""
        return self.search_paths.copy()
