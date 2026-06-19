import ast
from pathlib import Path

ROOT_PATH = Path(__file__).resolve().parents[2]
CLIENT_PATH = ROOT_PATH / "libs" / "sdk-py" / "langgraph_sdk" / "client.py"

ASYNC_TO_SYNC_METHOD_MAP = {
    "aclose": "close",
    "__aenter__": "__enter__",
    "__aexit__": "__exit__",
}


def get_classes(tree: ast.Module) -> dict[str, set[str]]:
    return {
        node.name: {
            member.name
            for member in node.body
            if isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef))
        }
        for node in tree.body
        if isinstance(node, ast.ClassDef)
    }


def normalize_async_methods(methods: set[str]) -> set[str]:
    return {
        ASYNC_TO_SYNC_METHOD_MAP.get(method, method)
        for method in methods
    }


def compare_methods(
    sync_methods: set[str],
    async_methods: set[str],
) -> list[str]:
    return sorted(sync_methods ^ normalize_async_methods(async_methods))


def main() -> None:
    tree = ast.parse(CLIENT_PATH.read_text())
    classes = get_classes(tree)

    sync_classes = {
        name: methods
        for name, methods in classes.items()
        if name.startswith("Sync")
    }

    async_classes = {
        name: methods
        for name, methods in classes.items()
        if not name.startswith("Sync")
    }

    mismatches = []

    for async_class_name, async_methods in async_classes.items():
        sync_class_name = f"Sync{async_class_name}"

        if sync_class_name not in sync_classes:
            mismatches.append(
                f"Missing sync class: {sync_class_name}"
            )
            continue

        diff = compare_methods(
            sync_classes[sync_class_name],
            async_methods,
        )

        if diff:
            mismatch = [
                f"{sync_class_name} vs {async_class_name}:"
            ]
            mismatch.extend(
                f"  - {method}"
                for method in diff
            )
            mismatches.append("\n".join(mismatch))

    if mismatches:
        raise ValueError(
            "Mismatches found between sync and async client methods:\n\n"
            + "\n\n".join(mismatches)
        )


if __name__ == "__main__":
    main()
