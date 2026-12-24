"""ngspice 42 的 libngspice 與 PySpice 1.5 的相容補丁（只在評測子行程 exec 於生成程式之前）：
ngspice 42 執行時會往 stderr 印 "Using SPARSE 1.3 as Direct Linear Solver" 等非錯誤訊息，PySpice 1.5 把任何非 "Warning:" 開頭的 stderr
都當成失敗。補丁：`run` 失敗時若 stderr 只剩這類良性訊息就視為成功；其他錯誤（真正的 Error）照常拋出。"""
from PySpice.Spice.NgSpice import Shared as _S

_orig = _S.NgSpiceShared.run


def _run(self, *a, **k):
    try:
        return _orig(self, *a, **k)
    except _S.NgSpiceCommandError:
        errs = [e.strip() for e in self._stderr if e.strip() and not e.startswith("Warning:")]
        benign = ("Using SPARSE", "run simulation not started", "Note:")
        if all(e.startswith(benign) for e in errs) and not self._error_in_stdout:
            return None
        raise


_S.NgSpiceShared.run = _run
