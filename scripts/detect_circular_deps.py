#!/usr/bin/env python3
"""
Circular Dependency Detector for FlexiNexus

Analyzes Python import statements to detect circular dependencies that cause
import timeouts and module initialization issues.

Usage:
    python scripts/detect_circular_deps.py [--path PATH] [--verbose]
"""
import ast
import sys
from pathlib import Path
from typing import Dict, List, Set, Tuple
from collections import defaultdict, deque


class ImportAnalyzer(ast.NodeVisitor):
    """AST visitor to extract import statements from Python files."""

    def __init__(self, module_path: str):
        self.module_path = module_path
        self.imports: List[str] = []

    def visit_Import(self, node: ast.Import):
        """Visit import statements (e.g., import foo.bar)."""
        for alias in node.names:
            self.imports.append(alias.name.split('.')[0])  # Get root module
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom):
        """Visit from-import statements (e.g., from foo import bar)."""
        if node.module:
            # Extract root module
            root = node.module.split('.')[0]
            self.imports.append(root)
        self.generic_visit(node)


def get_module_name(file_path: Path, base_path: Path) -> str:
    """Convert file path to Python module name."""
    relative = file_path.relative_to(base_path)
    parts = list(relative.parts)

    # Remove .py extension
    if parts[-1].endswith('.py'):
        parts[-1] = parts[-1][:-3]

    # Remove __init__
    if parts[-1] == '__init__':
        parts = parts[:-1]

    return '.'.join(parts) if parts else ''


def analyze_file(file_path: Path, base_path: Path) -> Tuple[str, List[str]]:
    """
    Analyze a Python file and extract its imports.

    Returns:
        Tuple of (module_name, list_of_imported_modules)
    """
    module_name = get_module_name(file_path, base_path)

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            tree = ast.parse(f.read(), filename=str(file_path))

        analyzer = ImportAnalyzer(module_name)
        analyzer.visit(tree)

        # Filter to only include flexinexus imports
        flexinexus_imports = [
            imp for imp in analyzer.imports
            if imp.startswith('flexinexus') or imp in ['core', 'routers', 'packs', 'adapters']
        ]

        return module_name, flexinexus_imports

    except Exception as e:
        print(f"⚠️  Error analyzing {file_path}: {e}", file=sys.stderr)
        return module_name, []


def build_dependency_graph(base_path: Path) -> Dict[str, Set[str]]:
    """
    Build a dependency graph for all Python files in the base path.

    Returns:
        Dict mapping module names to sets of modules they import
    """
    graph = defaultdict(set)

    # Find all Python files
    python_files = [
        f for f in base_path.rglob("*.py")
        if "__pycache__" not in str(f) and ".venv" not in str(f)
    ]

    print(f"🔍 Analyzing {len(python_files)} Python files...\n")

    for file_path in python_files:
        module_name, imports = analyze_file(file_path, base_path)

        if module_name:  # Skip empty module names
            # Convert relative imports to absolute
            for imp in imports:
                # Normalize import (e.g., 'core' -> 'flexinexus.core')
                if imp in ['core', 'routers', 'packs', 'adapters']:
                    imp = f'flexinexus.{imp}'

                graph[module_name].add(imp)

    return dict(graph)


def find_cycles(graph: Dict[str, Set[str]]) -> List[List[str]]:
    """
    Find all cycles in the dependency graph using DFS.

    Returns:
        List of cycles, where each cycle is a list of module names
    """
    cycles = []
    visited = set()
    rec_stack = set()
    path = []

    def dfs(node: str) -> None:
        """Depth-first search to detect cycles."""
        visited.add(node)
        rec_stack.add(node)
        path.append(node)

        for neighbor in graph.get(node, set()):
            if neighbor not in visited:
                dfs(neighbor)
            elif neighbor in rec_stack:
                # Found a cycle
                cycle_start = path.index(neighbor)
                cycle = path[cycle_start:] + [neighbor]
                cycles.append(cycle)

        path.pop()
        rec_stack.remove(node)

    for node in graph:
        if node not in visited:
            dfs(node)

    return cycles


def print_cycles(cycles: List[List[str]]) -> None:
    """Print detected cycles in a readable format."""
    if not cycles:
        print("✅ No circular dependencies detected!")
        return

    print(f"❌ Found {len(cycles)} circular dependencies:\n")
    print("="*70)

    for i, cycle in enumerate(cycles, 1):
        print(f"\nCycle #{i}:")
        print("-" * 70)

        for j, module in enumerate(cycle):
            if j < len(cycle) - 1:
                print(f"  {module}")
                print(f"    ↓ imports")
            else:
                print(f"  {module} (completes the cycle)")

        print()


def suggest_fixes(cycles: List[List[str]]) -> None:
    """Suggest fixes for detected circular dependencies."""
    if not cycles:
        return

    print("\n" + "="*70)
    print("💡 SUGGESTED FIXES")
    print("="*70)

    common_fixes = [
        "1. Use lazy imports (import inside functions instead of module level)",
        "2. Move shared code to a separate module that neither depends on",
        "3. Use dependency injection to break the cycle",
        "4. Use TYPE_CHECKING flag for type-only imports:",
        "   from typing import TYPE_CHECKING",
        "   if TYPE_CHECKING:",
        "       from flexinexus.module import Type",
        "5. Refactor to eliminate the circular dependency entirely",
    ]

    for fix in common_fixes:
        print(f"  {fix}")

    print("\n" + "="*70)


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Detect circular dependencies in FlexiNexus"
    )
    parser.add_argument(
        "--path",
        type=str,
        default=None,
        help="Path to analyze (defaults to flexinexus/)"
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Show detailed dependency graph"
    )

    args = parser.parse_args()

    # Determine path
    if args.path:
        base_path = Path(args.path)
    else:
        root = Path(__file__).parent.parent
        base_path = root / "flexinexus"

    if not base_path.exists():
        print(f"❌ Path does not exist: {base_path}")
        sys.exit(1)

    print("🔍 FlexiNexus Circular Dependency Detector")
    print("="*70)
    print(f"Analyzing: {base_path}\n")

    # Build dependency graph
    graph = build_dependency_graph(base_path)

    if args.verbose:
        print("\n📊 Dependency Graph:")
        print("-" * 70)
        for module, deps in sorted(graph.items()):
            if deps:
                print(f"{module}:")
                for dep in sorted(deps):
                    print(f"  → {dep}")
        print()

    # Find cycles
    cycles = find_cycles(graph)

    # Print results
    print_cycles(cycles)
    suggest_fixes(cycles)

    # Exit with appropriate code
    if cycles:
        print(f"\n⚠️  Fix {len(cycles)} circular dependencies to proceed")
        sys.exit(1)
    else:
        print("\n✅ No circular dependencies found!")
        sys.exit(0)


if __name__ == "__main__":
    main()
