# Contributing

Keep changes focused and follow the project's existing architecture. Run the
checks relevant to your changes before opening a pull request:

```bash
make lint
make test
```

## Python style

Follow PEP 8 with four-space indentation and a 100-character line limit. Add
type annotations to public function and method signatures, and Google-style
docstrings to public classes, functions, and methods. Group imports into
standard-library, third-party, and local sections. Keep fixed constants near
the top of the module, before exceptions and implementation code.

Keep functions focused. When a function exceeds 50 lines or has deeply nested
control flow, split it into smaller helpers when that makes the code easier to
understand. Apply length and complexity thresholds to new and changed code;
bring existing code into compliance as it is edited rather than requiring a
repository-wide rewrite.

Read environment settings in one place, parse external values defensively, and
ensure observability or validation guards cannot break the business operation.
Do not replace unavailable measurements with zero or another valid-looking
default. Tests should assert the public behavior callers rely on and should pin
whether configuration is read at import time or at call time.
