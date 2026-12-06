#!/bin/bash
# Oracle: apply the reference implementation (identical to solution/solution.patch).
set -euo pipefail
cd /app
git apply --verbose <<'TASKFORGE_PATCH'
diff --git a/src/click/testing.py b/src/click/testing.py
index 58696e9..2409060 100644
--- a/src/click/testing.py
+++ b/src/click/testing.py
@@ -313,6 +313,26 @@ class Result:
         exc_str = repr(self.exception) if self.exception else "okay"
         return f"<{type(self).__name__} {exc_str}>"
 
+    def check_returncode(self, expected: int = 0) -> Result:
+        """Raise :exc:`AssertionError` if :attr:`exit_code` is not ``expected``.
+
+        The error message contains the actual and expected exit codes, the
+        captured output and, if one was raised, the exception. Returns the
+        result itself so calls can be chained.
+
+        .. versionadded:: 8.6
+        """
+        if self.exit_code != expected:
+            details = [
+                f"exit code {self.exit_code} (expected {expected})",
+                "output:",
+                self.output,
+            ]
+            if self.exception is not None and not isinstance(self.exception, SystemExit):
+                details.append(f"exception: {self.exception!r}")
+            raise AssertionError("\n".join(details))
+        return self
+
 
 class CliRunner:
     """The CLI runner provides functionality to invoke a Click command line
TASKFORGE_PATCH
