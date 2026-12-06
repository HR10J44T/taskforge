#!/bin/bash
# Oracle: apply the reference implementation (identical to solution/solution.patch).
set -euo pipefail
cd /app
git apply --verbose <<'TASKFORGE_PATCH'
diff --git a/src/click/__init__.py b/src/click/__init__.py
index a34ab02..b222180 100644
--- a/src/click/__init__.py
+++ b/src/click/__init__.py
@@ -67,6 +67,7 @@ from .types import STRING as STRING
 from .types import Tuple as Tuple
 from .types import UNPROCESSED as UNPROCESSED
 from .types import UUID as UUID
+from .types import KeyValue as KeyValue
 from .utils import echo as echo
 from .utils import format_filename as format_filename
 from .utils import get_app_dir as get_app_dir
diff --git a/src/click/types.py b/src/click/types.py
index b6e98a9..498e929 100644
--- a/src/click/types.py
+++ b/src/click/types.py
@@ -1435,3 +1435,34 @@ class OptionHelpExtra(t.TypedDict, total=False):
     default: str
     range: str
     required: str
+
+
+class KeyValue(ParamType["tuple[str, t.Any]", t.Any]):
+    """Parse ``KEY=VALUE`` into a ``(key, value)`` tuple. The value is split on
+    the first ``=`` and converted with ``value_type``. Combined with
+    ``multiple=True`` the result can be passed straight to ``dict()``.
+
+    .. versionadded:: 8.6
+    """
+
+    name = "key=value"
+
+    def __init__(self, value_type: t.Any = None, separator: str = "=") -> None:
+        self.value_type = convert_type(value_type)
+        self.separator = separator
+
+    def convert(self, value: t.Any, param: Parameter | None, ctx: Context | None) -> t.Any:
+        if isinstance(value, tuple) and len(value) == 2:
+            return value
+        key, sep, raw = str(value).partition(self.separator)
+        key = key.strip()
+        if not sep or not key:
+            self.fail(
+                _("{value!r} is not in KEY{sep}VALUE form.").format(value=value, sep=self.separator),
+                param,
+                ctx,
+            )
+        return key, self.value_type.convert(raw, param, ctx)
+
+    def __repr__(self) -> str:
+        return f"KeyValue({self.value_type!r})"
TASKFORGE_PATCH
