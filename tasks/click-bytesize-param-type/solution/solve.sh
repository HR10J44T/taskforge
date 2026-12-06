#!/bin/bash
# Oracle: apply the reference implementation (identical to solution/solution.patch).
set -euo pipefail
cd /app
git apply --verbose <<'TASKFORGE_PATCH'
diff --git a/src/click/__init__.py b/src/click/__init__.py
index a34ab02..bb1f72e 100644
--- a/src/click/__init__.py
+++ b/src/click/__init__.py
@@ -67,6 +67,7 @@ from .types import STRING as STRING
 from .types import Tuple as Tuple
 from .types import UNPROCESSED as UNPROCESSED
 from .types import UUID as UUID
+from .types import ByteSize as ByteSize
 from .utils import echo as echo
 from .utils import format_filename as format_filename
 from .utils import get_app_dir as get_app_dir
diff --git a/src/click/types.py b/src/click/types.py
index b6e98a9..0ebbf5a 100644
--- a/src/click/types.py
+++ b/src/click/types.py
@@ -1435,3 +1435,52 @@ class OptionHelpExtra(t.TypedDict, total=False):
     default: str
     range: str
     required: str
+
+
+class ByteSize(ParamType[int, t.Any]):
+    """Convert a human readable size such as ``10``, ``1.5KB`` or ``2MiB`` into
+    an integer number of bytes. Decimal units (KB, MB, GB, TB) are powers of
+    1000, binary units (KiB, MiB, GiB, TiB) are powers of 1024. Units are case
+    insensitive and a trailing ``B``/``b`` alone means bytes.
+
+    .. versionadded:: 8.6
+    """
+
+    name = "bytesize"
+    _UNITS = {
+        "": 1, "b": 1,
+        "kb": 1000, "mb": 1000**2, "gb": 1000**3, "tb": 1000**4,
+        "kib": 1024, "mib": 1024**2, "gib": 1024**3, "tib": 1024**4,
+    }
+
+    def __init__(self, min: int | None = None, max: int | None = None) -> None:
+        self.min = min
+        self.max = max
+
+    def convert(self, value: t.Any, param: Parameter | None, ctx: Context | None) -> int:
+        import re
+
+        if isinstance(value, int) and not isinstance(value, bool):
+            result = value
+        else:
+            m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*([A-Za-z]*)\s*", str(value))
+            unit = m.group(2).lower() if m else None
+            if m is None or unit not in self._UNITS:
+                self.fail(
+                    _("{value!r} is not a valid byte size.").format(value=value),
+                    param,
+                    ctx,
+                )
+            result = int(float(m.group(1)) * self._UNITS[unit])
+        if result < 0 or (self.min is not None and result < self.min) or (
+            self.max is not None and result > self.max
+        ):
+            self.fail(
+                _("{value} bytes is out of the allowed range.").format(value=result),
+                param,
+                ctx,
+            )
+        return result
+
+    def __repr__(self) -> str:
+        return "BYTESIZE"
TASKFORGE_PATCH
