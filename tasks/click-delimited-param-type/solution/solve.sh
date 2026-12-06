#!/bin/bash
# Oracle: apply the reference implementation (identical to solution/solution.patch).
set -euo pipefail
cd /app
git apply --verbose <<'TASKFORGE_PATCH'
diff --git a/src/click/__init__.py b/src/click/__init__.py
index a34ab02..c563ff2 100644
--- a/src/click/__init__.py
+++ b/src/click/__init__.py
@@ -67,6 +67,7 @@ from .types import STRING as STRING
 from .types import Tuple as Tuple
 from .types import UNPROCESSED as UNPROCESSED
 from .types import UUID as UUID
+from .types import Delimited as Delimited
 from .utils import echo as echo
 from .utils import format_filename as format_filename
 from .utils import get_app_dir as get_app_dir
diff --git a/src/click/types.py b/src/click/types.py
index b6e98a9..7d56aba 100644
--- a/src/click/types.py
+++ b/src/click/types.py
@@ -1435,3 +1435,45 @@ class OptionHelpExtra(t.TypedDict, total=False):
     default: str
     range: str
     required: str
+
+
+class Delimited(ParamType["tuple[t.Any, ...]", t.Any]):
+    """Split a single value on ``sep`` and convert every item with
+    ``item_type``, returning a tuple. Items are whitespace-stripped and empty
+    items are rejected unless ``allow_empty`` is set, in which case they are
+    dropped.
+
+    .. versionadded:: 8.6
+    """
+
+    def __init__(self, item_type: t.Any = None, sep: str = ",", allow_empty: bool = False) -> None:
+        self.item_type = convert_type(item_type)
+        self.sep = sep
+        self.allow_empty = allow_empty
+        self.name = f"{self.item_type.name}{sep}..."
+
+    def convert(self, value: t.Any, param: Parameter | None, ctx: Context | None) -> t.Any:
+        if isinstance(value, (list, tuple)):
+            items = list(value)
+        else:
+            items = [part.strip() for part in str(value).split(self.sep)]
+        out = []
+        for index, item in enumerate(items):
+            if item == "":
+                if self.allow_empty:
+                    continue
+                self.fail(_("Item {index} is empty.").format(index=index + 1), param, ctx)
+            try:
+                out.append(self.item_type.convert(item, param, ctx))
+            except BadParameter as e:
+                self.fail(
+                    _("Item {index} ({item!r}): {message}").format(
+                        index=index + 1, item=item, message=e.message
+                    ),
+                    param,
+                    ctx,
+                )
+        return tuple(out)
+
+    def __repr__(self) -> str:
+        return f"Delimited({self.item_type!r}, sep={self.sep!r})"
TASKFORGE_PATCH
