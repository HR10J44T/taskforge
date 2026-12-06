#!/bin/bash
# Oracle: apply the reference implementation (identical to solution/solution.patch).
set -euo pipefail
cd /app
git apply --verbose <<'TASKFORGE_PATCH'
diff --git a/src/click/__init__.py b/src/click/__init__.py
index a34ab02..bc14585 100644
--- a/src/click/__init__.py
+++ b/src/click/__init__.py
@@ -67,6 +67,7 @@ from .types import STRING as STRING
 from .types import Tuple as Tuple
 from .types import UNPROCESSED as UNPROCESSED
 from .types import UUID as UUID
+from .types import Duration as Duration
 from .utils import echo as echo
 from .utils import format_filename as format_filename
 from .utils import get_app_dir as get_app_dir
diff --git a/src/click/types.py b/src/click/types.py
index b6e98a9..d5c824f 100644
--- a/src/click/types.py
+++ b/src/click/types.py
@@ -1435,3 +1435,39 @@ class OptionHelpExtra(t.TypedDict, total=False):
     default: str
     range: str
     required: str
+
+
+class Duration(ParamType["datetime.timedelta", t.Any]):
+    """Convert compound durations such as ``90s``, ``1h30m`` or ``2d 4h`` into a
+    :class:`datetime.timedelta`. Supported units: ``w``, ``d``, ``h``, ``m``,
+    ``s``, ``ms``. Each unit may appear at most once and units must be in
+    descending order.
+
+    .. versionadded:: 8.6
+    """
+
+    name = "duration"
+    _ORDER = ["w", "d", "h", "m", "s", "ms"]
+
+    def convert(self, value: t.Any, param: Parameter | None, ctx: Context | None) -> t.Any:
+        import re
+        from datetime import timedelta
+
+        if isinstance(value, timedelta):
+            return value
+        text = str(value).replace(" ", "").lower()
+        parts = re.findall(r"(\d+)(ms|w|d|h|m|s)", text)
+        if not text or "".join(n + u for n, u in parts) != text:
+            self.fail(_("{value!r} is not a valid duration.").format(value=value), param, ctx)
+        positions = [self._ORDER.index(u) for _n, u in parts]
+        if positions != sorted(set(positions)):
+            self.fail(
+                _("{value!r} has repeated or out-of-order units.").format(value=value),
+                param,
+                ctx,
+            )
+        kw = {"w": "weeks", "d": "days", "h": "hours", "m": "minutes", "s": "seconds", "ms": "milliseconds"}
+        return timedelta(**{kw[u]: int(n) for n, u in parts})
+
+    def __repr__(self) -> str:
+        return "DURATION"
TASKFORGE_PATCH
