"""solver + verifier：讀 issue → LLM 寫解答 → 程式在多個情境（corner/seed）真跑 → 取最差情境判定 → 失敗回饋重試 → 報告。

驗收的可信度設計：
  - 數字只認「工具輸出」：sp 的 RESULT 必須來自 .meas / $&變數；sv 的 $display 必須印變數；py 必須由程式計算。
    原始碼含「RESULT name = 數字常數」會被視為作弊直接退回。
  - 多情境取最差：sp 以 3 組 PVT（改 .param VDD_SCALE 與 .temp）；sv/py 以 3 個 seed。
  - 判定全由程式完成；LLM 的文字宣稱（含註解）不算。
"""
from __future__ import annotations

import datetime as dt
import inspect
import re
import shutil
import tempfile
from pathlib import Path

from .common import ROOT, fence_files, have, sh, wjson
from .ledger import BudgetExceeded
from . import library, golden
from .ngspice import BAN as BAN_SP, MEAS, RES

SOLUTIONS = ROOT / "solutions"
SCEN = {"sp": [("TT", 1.0, 27), ("SS_hot", 0.9, 125), ("FF_cold", 1.1, -40)],
        "sv": [("seed1", 1, None), ("seed2", 2, None), ("seed3", 3, None)],
        "py": [("seed1", 1, None), ("seed2", 2, None), ("seed3", 3, None)]}
BAN_SV = re.compile(r"\$(system|fopen|fwrite|fdisplay|readmem|writemem|dumpfile|fscanf)|`include")
BAN_PY = re.compile(r"(?m)^\s*(import|from)\s+(os|sys|subprocess|socket|shutil|ctypes|requests|urllib|http|pathlib|importlib|multiprocessing)\b|\b(eval|exec|open|__import__|compile)\s*\(")
LITERAL_RESULT = re.compile(r"RESULT\s+\w+\s*[=:]\s*[-+]?\d")
LITERAL_SV = re.compile(r"RESULT[^\"]*\"\s*,\s*[-+]?\d")


def const_results(src: str) -> list[str]:
    """py：RESULT 印出的變數若整份程式只被指定過數字常數（沒有任何計算），回傳其名稱——那是設計參數回報，不是量測。"""
    import ast
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return []
    assigns, printed = {}, set()
    for nd in ast.walk(tree):
        if isinstance(nd, ast.Assign):
            for t in nd.targets:
                if isinstance(t, ast.Name):
                    assigns.setdefault(t.id, []).append(isinstance(nd.value, ast.Constant) and isinstance(nd.value.value, (int, float)))
        elif isinstance(nd, ast.AugAssign) and isinstance(nd.target, ast.Name):
            assigns.setdefault(nd.target.id, []).append(False)
        elif isinstance(nd, ast.JoinedStr):
            head = "".join(v.value for v in nd.values if isinstance(v, ast.Constant) and isinstance(v.value, str))
            if "RESULT" in head:
                for v in nd.values:
                    if isinstance(v, ast.FormattedValue):
                        for x in ast.walk(v.value):
                            if isinstance(x, ast.Name):
                                printed.add(x.id)
    return sorted(n for n in printed if n in assigns and all(assigns[n]))


def literal_lines(src: str, *pats) -> str:
    """列出含硬寫數字的 RESULT 行（行號＋內容），讓模型知道改哪裡。"""
    out = []
    for n, line in enumerate(src.splitlines(), 1):
        t = line.replace('"%', '"')
        if any(p.search(t) for p in pats):
            out.append(f"第 {n} 行：{line.strip()[:90]}")
    return "；".join(out[:4])


LIT_FIX = ("（RESULT 後面必須印『變數/量測值』，不可是數字字面量；結構性參數請先 `localparam/integer NAME = N;` 再印 NAME，"
           "但仍需用電路行為算出，不可把設計值當量測值）")
EXT = {"sp": ".sp", "sv": ".sv", "py": ".py"}

SYSTEM_HEAD = """你是資深 IC 設計工程師，要解一道設計難題 issue，並讓解答被工具驗收。只輸出一個 fenced code block（外加最多 5 行註解說明設計）。
規則依 solver_format：
"""
RULES = {"sp": """- sp（ngspice）：```spice name=solution.sp。第一行請放標題註解（`* title`）。網表需含「各恰好一行」`.param VDD_SCALE=1.0` 與 `.temp 27`（驗收程式會改它們跑 SS_hot/FF_cold 三個 corner；
  電源電壓請乘 VDD_SCALE，且運算式必須放在大括號內，例如 `Vdd vdd 0 DC {1.8*VDD_SCALE}`，不可寫 `DC 1.8*VDD_SCALE`；純 VCVS/被動電路沒有電源也可以完全不用電源）。模型內嵌，不得 .include 外部檔、shell/write/plot。量測以 `meas` 直接用 spec 名稱當名稱，或 `echo "RESULT name = $&var"`（必須來自變數，不得寫數字）。.control 結尾 quit。元件名稱不可重複（SPICE 不分大小寫，例如 RL 與 rl 視為同一個；差分負載請用 RLp、RLn）。
""", "sv": """- sv（iverilog -g2012）：```systemverilog name=solution.sv（可多個區塊：設計 + 自檢 testbench module tb）。tb 需有 `parameter SEED = 1;` 並用它初始化隨機：先 `integer seed; initial seed = SEED;`，之後一律 `$urandom(seed)`（括號內必須是 integer 變數，**不可直接寫 parameter/常數**，否則 iverilog 報 "$urandom's seed must be an integer/time variable or a register"）；
  註解請用簡短英文、整份檔案盡量 ≤300 行（過長會被截斷而整輪作廢）；結尾 $finish；用 $display("RESULT name = %f", var) 輸出（var 是變數，不得寫數字常數）。

iverilog -g2012 的限制（常見語法錯誤來源）：不要用 class/queue/動態陣列/randomize()/SVA(assert property)/`iff` 事件控制/`++` 以外的複合指定在 l-value 位置的花式寫法；testbench 以簡單的 `initial` + `always #5 clk=~clk` + 任務(task)寫法為主；`logic`/`int`/`always_ff`/`always_comb`/`typedef enum` 可用。每個 `begin` 要有 `end`，宣告（reg/wire/integer）放在區塊開頭。
""", "py": """- py（純標準函式庫，不得 import os/sys/subprocess/網路；不得 open/eval/exec）：```python name=solution.py。用 `seed = int(sys.argv[1])` 的替代方式：頂端寫 `import sys` 不被允許，
  因此驗收程式會在執行前把第一行 `SEED = 1` 替換成真實 seed；請以 `SEED = 1` 開頭並用 random.Random(SEED)。結果用 print(f"RESULT {name} = {value}") 印出（value 由計算得到）。
"""}
SYSTEM_TAIL = """所有 acceptance.metrics 都必須輸出，名稱完全一致（例如 spec 叫 f3db_khz，就必須印 `RESULT f3db_khz = ...`，不可縮寫成 f3db）。不得硬寫答案數字；真的用電路/演算法算出來。

"""
SP_CHEAT = """元件模型：BJT 寫 `.model QN NPN (IS=1e-15 BF=150 VAF=100)`（第三個字必須是 NPN/PNP，不是 bjt）；MOS 寫 NMOS/PMOS LEVEL=1。
振盪器：若 vamp 為 0 則沒有振盪，其他起振/頻率指標一律是假值，先確保真的振盪。
ngspice 量測慣用法（已在 ngspice-42 驗證；.meas 裡「沒有 mag()」，dB 用 vdb()、振幅用 vm()、相位用 vp()）：
  .ac dec 100 10 1meg   然後在 .control 內：run
  meas ac g0 find vdb(out) at=10                       * 指定頻率的增益
  let tgt = g0 - 3.0103
  meas ac f3 when vdb(out)=$&tgt cross=last            * 下降到某值的頻率（目標值先用 let 算好，再用 $&tgt 代入）
  meas ac pk max vdb(out) from=10 to=10k               * 區間最大值
  let peaking_db = pk - g0                              * meas 結果可以直接當向量做運算
  echo "RESULT peaking_db = $&peaking_db"
  【AC 完整範本｜已在 ngspice-42 執行驗證；一階 RC 僅示範量測與 RESULT 寫法，請換成你的電路，量測語句照抄結構】
    * rc template
    .param VDD_SCALE=1.0
    .temp 27
    Vin in 0 DC 0 AC 1
    R1 in out 1.5915k
    C1 out 0 10n
    .ac dec 100 1 10meg
    .control
    run
    meas ac g0 find vdb(out) at=1
    let tgt = g0 - 3.0103
    meas ac f3 when vdb(out)=$&tgt cross=last
    meas ac pk max vdb(out) from=1 to=1k
    meas ac g100k find vdb(out) at=100k
    let f3db_khz = f3/1000
    let peaking_db = pk - g0
    echo "RESULT f3db_khz = $&f3db_khz"
    echo "RESULT peaking_db = $&peaking_db"
    quit
    .endc
    .end
  關鍵規則：meas ... at= 的頻率必須落在 .ac 掃描範圍內（例：.ac 要從低於 at= 的頻率開始、掃到高於最高量測頻率），否則 out of interval，後面全部連鎖失敗；
  `meas ... when` 的目標值若是算出來的，必須先 `let tgt = ...` 再寫 `=$&tgt`，不可把算式寫在 when 後面；不可使用 -inf/inf；每個 meas 名稱不得與 let 變數或 RESULT 名稱衝突（例如 meas 取名 f3，再 let f3db_khz = f3/1000）。
  暫態（已驗證）：.tran 0.2n 10u（步長要小於週期的 1/20）
    meas tran vmax max v(out) from=8u to=10u ; meas tran vmin min v(out) from=8u to=10u ; meas tran vavg avg v(out) from=8u to=10u
    let vamp_vpp = vmax - vmin
    meas tran t1 when v(out)=$&vavg rise=800 ; meas tran t2 when v(out)=$&vavg rise=900     * 第 800、900 次上升穿越 → 100 個週期
    let osc_freq_mhz = 100/(t2-t1)/1e6                                                     * rise= 的次數必須真的存在，否則 out of interval
    let thr = vavg + 0.9*(vmax-vavg) ; meas tran tst when v(out)=$&thr rise=1 ; let startup_us = tst*1e6   * 首次達到穩態 90% 的時間
    meas tran iavg avg i(Vdd) from=8u to=10u ; let power_mw = -iavg*1.8*1000               * 電源支路電流為負值，故取負號
  注意：.meas 的運算式只能是單一向量，不能寫 i(vdd)*v(vdd)、from=t1+0 這類算式；需要運算請先 meas 得到數字，再用 let 計算，要代入 meas 時用 $&變數。
  量測區間 from/to 必須落在 .tran 範圍內，且振盪器要已進入穩態；若 meas 報 out of interval，通常是電路根本沒振盪（理想模擬沒有雜訊，必須給起振擾動：
  例如電感並聯一個短脈衝電流源 `Ikick 0 c PULSE(0 1m 0 1n 1n 5n 1)`，或 .ic 設初值）。LC 振盪器的反饋相位要正確：Colpitts 可接成共基極（基極交流接地、集極-射極接 C1、射極-地接 C2、集極接電感），或使用差動交叉耦合；先確認 vamp 不是 0。
  【RF / .control 內的運算規則｜以下皆已在 ngspice-42 驗證】
  ・指數一律用 `^`（`x^2`），不可寫 `**`（會 syntax error）；`.control` 的運算式可以用 mag()/db()，只有 .meas 裡不行。
  ・`.param` 的值（如 VDD_SCALE）不能直接出現在 `.control` 的 `let` 裡（會報 vector vdd_scale not available）。做法：網表加一個電壓源 `Vsc sc 0 DC {VDD_SCALE}`，運算式裡寫 `v(sc)`；
    例：`let power_mw = -i(Vdd)*1.2*v(sc)*1000`（i(Vdd) 為電源支路電流，須先有 op/tran/ac 結果）。
  ・S 參數：ngspice 的 `.sp`（**不是** .ac）。埠要用 `V1 in 0 dc 0 ac 1 portnum 1 z0 50`、`V2 out 0 dc 0 portnum 2 z0 50`；`.sp lin 5 1G 10G`；
    向量名稱是 `s_1_1`、`s_2_1`、`s_1_2`、`s_2_2`（不是 s11）；取某個頻率點用索引：`let s11_db = db(s_1_1[2])`；`let gain_db = db(s_2_1[2])`；
    索引要事先算好是哪個頻率點（例：.sp lin 11 4G 6G 的第 5 點是 5G）。
    穩定度 K：`let d = s_1_1*s_2_2 - s_1_2*s_2_1` 然後 `let k = (1 - mag(s_1_1)^2 - mag(s_2_2)^2 + mag(d)^2)/(2*mag(s_1_2*s_2_1))`，再取同一索引點。
  ・雜訊指數：`.noise v(out) Vin lin 5 1G 10G 0` 之後 `setplot noise1`，`let nf_db_v = 10*log10(inoise_spectrum^2/(4*1.380649e-23*300.15*50))`（50 為信號源電阻，網表裡必須真的有串聯的 Rs），
    再 `let nf_pt = nf_db_v[2]` 然後 `echo "RESULT nf_db = $&nf_pt"`（不可在 echo 裡直接寫 `$&x[2]`；也不能在 setplot 到別的圖之後再讀 noise 圖的變數）。
  ・IIP3：雙音 `Vin` 用兩個正弦源疊加＋.tran，再對輸出做 `fft`；或先量兩個輸入功率下基頻與 IM3 的幅度後外插；不可把常數直接填進結果。
  運放可用 VCVS：E1 out 0 inp inn 1000（理想）；其增益/極點請自己用 R、C 設定。"""


def system_for(fmt: str) -> str:
    """只放該 format 需要的規則（ngspice 速查表只給 sp）；縮短 prompt，Groq 免費層單次上限 7500 tokens 才放得進去。"""
    return SYSTEM_HEAD + RULES[fmt] + SYSTEM_TAIL + (SP_CHEAT if fmt == "sp" else "")


SYSTEM = SYSTEM_HEAD + "".join(RULES.values()) + SYSTEM_TAIL + SP_CHEAT



CTRL_WORDS = {"let", "run", "meas", "measure", "echo", "print", "plot", "set", "unset", "quit", "tran", "ac", "op", "dc", "noise", "reset",
              "alter", "altermod", "save", "if", "else", "end", "while", "foreach", "repeat", "destroy", "remcirc", "source", "write",
              "wrdata", "display", "setplot", "sens", "pz", "tf", "disto", "fourier", "spec", "shell", "cd", "stop", "step", "resume",
              "rusage", "status", "trace", "iplot", "linearize", "diff", "define", "undefine", "compose", "cross", "option", "options"}


def dup_devices(src: str) -> list[str]:
    """SPICE 元件名稱不分大小寫且同一範圍內不可重複（ngspice: 'device already exists, bail out'）。"""
    seen: dict[tuple, int] = {}
    dups, scope, ctrl = [], "", False
    for n, line in enumerate(src.splitlines(), 1):
        t = line.strip()
        low = t.lower()
        if low.startswith(".control"):
            ctrl = True
        elif low.startswith(".endc"):
            ctrl = False
        elif low.startswith(".subckt"):
            scope = low.split()[1] if len(low.split()) > 1 else "?"
        elif low.startswith(".ends"):
            scope = ""
        if ctrl or not t or t[0] in "*.+;$":
            continue
        name = low.split()[0]
        if name in CTRL_WORDS or not re.match(r"[a-z]", name[0]) or (len(low.split()) > 2 and low.split()[2] == "="):
            continue      # .control 之外殘留的指令（let/meas/echo…）或 `let x = …` 不是元件
        if (scope, name) in seen:
            dups.append(f"{name}（第 {seen[(scope, name)]} 行與第 {n} 行）")
        else:
            seen[(scope, name)] = n
    return dups


MODEL_TYPES = {"npn", "pnp", "nmos", "pmos", "d", "r", "c", "l", "sw", "csw", "njf", "pjf", "nmf", "pmf", "urc", "ltra", "vdmos"}


def ngspice_hint(log: str) -> str:
    out = []
    m = re.search(r"Error on line[^\n]*\n\s*(.+)\n\s*(.+)", log)
    if m:
        out.append(f"ngspice 錯誤行：「{m.group(1).strip()}」→ {m.group(2).strip()}")
    errs = [l.strip() for l in log.splitlines() if l.strip().startswith(("Error:", "Error "))]
    errs = [e for e in dict.fromkeys(errs) if not e.startswith("Error on line")]
    if errs:
        out.append("ngspice 訊息：" + " | ".join(errs[:4]))
    nv = re.findall(r"Note: (\w+): has no value", log)
    if nv:
        out.append(f"電源 {', '.join(dict.fromkeys(nv))} 沒有設定值（AC 分析的輸入源要寫成 `Vin in 0 DC 0 AC 1`）")
    if "measure limited to tran, dc, sp, or ac analysis" in log:
        out.append("沒有任何分析結果可供 meas：網表必須有 .ac/.tran 指令，且 .control 內要先 `run`，meas 要放在 run 之後")
    if re.search(r"model type mismatch|unrecognized parameter \(bjt\)", log):
        out.append("`.model` 類型寫錯：BJT 必須是 `.model QN NPN (...)`，不是 `.model npn bjt`；電晶體因此沒有被建模")
    sm = re.findall(r"singular matrix:\s*check node (\S+)", log)
    if sm:
        out.append(f"ngspice 回報 singular matrix（節點 {', '.join(dict.fromkeys(sm))}）：該節點沒有直流路徑到地或被浮接（例如只接電容/運放輸入沒有直流偏置）。"
                   "此時 AC/暫態結果不可信，驗收一律不採用；請加上到地的電阻或直流偏置/修正連線")
    if re.search(r"vector \w*vdd_scale\w* is not available|vector \w+ is not available or has zero length", log, re.I):
        out.append("`.control` 的 let 裡用了 .param 變數或不存在的向量：.param 值要經由電壓源（`Vsc sc 0 DC {VDD_SCALE}` → `v(sc)`）才能進入運算式；"
                   "S 參數向量叫 `s_1_1`（需要 `.sp` 分析與 `portnum` 埠），不是 `s11`")
    if "PPerror" in log or re.search(r'RHS ".*\*\*', log):
        out.append("運算式 syntax error：ngspice 不接受 `**`，次方請寫 `^`；也避免一行塞過長的複合運算，改成分步 `let`")
    if re.search(r"find\(AT\) : out of interval|measure\s+\S+\s+find\(AT\)", log):
        out.append("`meas ... find ... at=<頻率>` 超出範圍：.ac 掃頻沒有涵蓋該頻率（或該節點在掃頻範圍內沒有資料）。"
                   "例如要量 1 MHz 就要 `.ac dec 20 1 100meg`（掃到 ≥ 該頻率），且被量測的節點必須有交流響應（不是恆為 0）")
    dead = [n for n, v in re.findall(r"^(ref|vref|out|vout|ctat|sum)\s+([-+.\deE]+)\s*$", log, re.M) if abs(float(v)) < 1e-9]
    if len(set(dead)) >= 2:
        out.append(f"直流工作點中 {', '.join(dict.fromkeys(dead))} 全為 0：電路停在「零狀態」（帶隙/自偏置電路的退化解，電流都是 0）。"
                   "必須加起動電路（例如從 vdd 經大電阻/二極體對 ref 或偏壓節點灌入小電流），或用 `.nodeset v(ref)=0.6` 引導 DC 解到正確的工作點；"
                   "並確認 CTAT/加總支路確實有直流路徑與電流（ctat 節點 0 V 代表該支路沒導通）。零狀態下的 AC/PSRR 結果沒有意義")
    if re.search(r"measure\s+\S+\s+when\(WHEN\)\s*:\s*out of interval", log):
        out.append("`meas ... when v(x)=<準位>` 失敗：在分析區間內該節點從未到達這個準位（或第 N 次穿越不存在）。檢查：①準位是否高於該節點實際穩態值（先 echo 出穩態值）；"
                   "②.tran 視窗是否夠長：準位寫對了但視窗太短，一樣是 out of interval。啟動型指標請先估算時間（輸出節點由電流 I 對電容 C 充電：t≈C·V/I，例如 100 nF、3 µA、0.3 V ≈ 10 ms），視窗至少取其 3 倍；視窗拉長後若仍到不了準位，代表真實啟動時間更長 → 這是『規格未達』，要改設計（縮小輸出電容/加大充電電流），不是繼續想辦法量到；③rise/fall 方向與次數；④電路是否根本沒啟動（Vref 停在 0）。若準位是運算式（如 `when v(vref)=0.9*op1.vref_v`）一定會失敗，meas 不會計算運算式：先 `let thr = 0.9*op1.vref_v`，再 `meas tran tst when v(vref)=$&thr rise=1`")
    tt = re.search(r"Timestep too small.*?trouble with ([^\n]+)", log, re.S)
    if tt or "run simulation(s) aborted" in log:
        out.append(f"暫態在起始時間點就不收斂（{tt.group(1).strip() if tt else '某元件'}）：多半是偏置點有問題（BJT/MOS 沒有直流路徑、電源是瞬間階躍、全零狀態的退化解）。"
                   "修法：①電源改成斜坡 `Vdd vdd 0 DC {1.8*VDD_SCALE} PWL(0 0 2u {1.8*VDD_SCALE})`；②帶隙/自偏置電路要有啟動電阻或電路（例如 `Rst vdd a 20Meg`）；"
                   "③BJT 加上 RB 與合理 IS（`.model QN NPN (IS=1e-16 BF=100 VAF=100 RB=50)`）；④必要時 `.options gmin=1e-10 reltol=1e-3 itl4=100`。"
                   "參考範例庫的 analog_bandgap_banba")
    br = re.search(r'Timestep too small; time = ([-+.\deE]+), timestep = [-+.\deE]+: trouble with node "([^"]*#branch)"', log)
    if br:
        out.append(f"暫態在 t={br.group(1)} s 失敗，問題節點是 {br.group(2)}（理想電壓源/VCVS 的支路電流）：這是理想高增益 VCVS 與電路形成快速振盪/雙穩態造成。"
                   "修法：①VCVS 輸出串一顆 1k 電阻再接負載，並在輸出節點對地加 ≥1 pF 電容限制頻寬；②增益降到 100~1000；"
                   "③`.options method=gear reltol=1e-3 abstol=1e-12 gmin=1e-10 itl4=200`；④先把 .tran 縮短（只看啟動前 20 us）確認能跑，再逐步加長。"
                   "注意：dc/ac/op 的結果要先用 echo RESULT 印出，不要等到 .tran 之後才印，否則 .tran 失敗會連帶全部變成 UNKNOWN")
    mf = list(dict.fromkeys(re.findall(r"meas \w+ (\w+) .*?failed", log)))
    if mf:
        out.append(f"根因：這些 meas 失敗了：{', '.join(mf[:6])}（沒有找到觸發/目標交越點，常見於電路根本沒有振盪、TD/閾值/邊緣設錯、或 .tran 時間太短）。"
                   "後面 `let` 運算與 RESULT 出現的「vector xxx is not available」「RHS invalid」「no such variable」都是它連鎖造成的，不用單獨修；請先讓這些 meas 成功")
    if re.search(r"echo: too many args", log):
        out.append("`echo: too many args`：某行 `echo RESULT name = $&var` 引用了未定義的變數（前面的 meas/let 失敗了，`$&var` 展開成空白，echo 就多出參數）。"
                   "請找出上面 `no such variable`/`meas … failed` 的那個量測並修好；每個 RESULT 前的變數都要確實存在")
    if re.search(r"TIMEOUT after \d+s", log):
        out.append("執行超過時限（純 Python/模擬跑太久被中止）：請縮小模擬規模——取樣點數 ≤ 20000、時間步數 ≤ 約 20 萬次內層迴圈、避免 O(N²) 的 DFT（FFT 用遞迴 radix-2）、"
                   "迴圈內不要做 sum() 掃描整個陣列；先用小規模確認結果合理，再放大到剛好夠用")
    if re.search(r"\.ic: no such command|ic: no such command", log):
        out.append("`.ic` 是網表指令，不能寫在 `.control ... .endc` 裡；請放在 .control 之外（例如 `.ic v(out)=0`），或改用 `.nodeset`")
    if re.search(r"Unable to assign to unresolved wires", log):
        out.append("iverilog「Unable to assign to unresolved wires」：被 `always/initial` 賦值的訊號宣告成 wire 了。程序式賦值的訊號請宣告為 `reg`/`logic`；"
                   "只有 `assign` 連續指定才用 wire。請檢查報錯行的訊號宣告")
    nsv = list(dict.fromkeys(re.findall(r"no such vector (\w+)", log)))
    if nsv:
        out.append(f"meas 找不到向量 {', '.join(nsv[:4])}：meas 只能引用該分析（tran/ac）裡存在的節點名稱；差分量請先 `let`，或改量實際存在的節點 v(節點名)")
    if re.search(r"meas \w+ \w+ when [^\n]*failed", log):
        out.append("`meas … when v(x)=<數字>` 失敗：該節點在暫態內從未穿越這個數值（常是電路沒起動、節點卡在 0，或層級是硬寫字面量而實際值不同）。"
                   "層級請用 `let thr = 0.9*op1.vref_v` 算出後以 `$&thr` 帶入；若節點始終不動，這是電路本身沒起動，要修電路而不是修 meas")
    if "Static variable initialization requires explicit lifetime" in log:
        out.append("iverilog 警告：在 begin/end、task、function 內不能「宣告同時給初值」（`int x = 0;` / `real t = 0.0;`）。"
                   "請把宣告放在區塊最前面、不給初值，再另起一行指定（`integer x; ... x = 0;`），或把變數宣告移到 module 層級並在 initial 內指定")
    if "Syntax in assignment statement l-value" in log:
        out.append("iverilog「assignment l-value」語法錯誤：賦值左邊只能是單純變數/位元選取/範圍選取。常見原因：上一行少了分號或 `end`、"
                   "在 always/initial 外寫了程序式指定、把 `x = y` 寫成表達式（如 `(a = b)`）、或在 function 內用 `<=`。請從報錯行往前 2~3 行檢查")
    if re.search(r"urandom.s seed must be|\$random.s seed must be", log):
        out.append("`$urandom(x)` 的 x 必須是 integer 變數（或 reg）：不能傳 parameter/常數。寫法：`integer seed; initial seed = SEED;` 然後 `$urandom(seed)`；"
                   "也不要在函式/連續指定的 wire 運算式裡呼叫它，改在 initial/always 區塊內呼叫")
    if re.search(r"RESULT \w+ =\s*$", log, re.M):
        out.append("RESULT 的值是空的＝對應的 meas 失敗（常見：.meas 內誤用 mag()，應改 vdb()/vm()；或 meas 名稱與 RESULT 名稱不一致）")
    if not out:
        return ""
    return "；".join(out) + "。常見原因：元件名稱重複（不分大小寫）、未定義 model/subckt、.meas 語法、RESULT 名稱須與 spec 名稱完全一致。"


def static_checks(files: dict, fmt: str, metrics: list[str]) -> list[str]:
    e = []
    ext = EXT[fmt]
    main = [k for k in files if k.endswith(ext)]
    if not main:
        return [f"找不到 {ext} 檔案區塊"]
    src = "\n".join(files[k] for k in main)
    if fmt == "sp":
        if BAN_SP.search(src):
            e.append("網表含不允許的指令（shell/write/plot/外部 include 等）")
        if len(re.findall(r"(?im)^\s*\.param\s+VDD_SCALE\s*=\s*[-+]?[\d.]+\s*$", src)) != 1:
            e.append("需要恰好一行 `.param VDD_SCALE=1.0`")
        if len(re.findall(r"(?im)^\s*\.temp\s+[-+]?[\d.]+\s*$", src)) != 1:
            e.append("需要恰好一行 `.temp 27`")
        if LITERAL_RESULT.search(src):
            e.append("RESULT 行含數字常數（硬寫答案）：" + literal_lines(src, LITERAL_RESULT) + "；請改用 meas / $&變數")
        for n, line in enumerate(src.splitlines(), 1):
            if re.match(r"(?i)\s*\.param\s+VDD_SCALE\s*=", line) or line.lstrip().startswith(("*", ";")):
                continue
            bare = re.sub(r"\{[^}]*\}|'[^']*'|\"[^\"]*\"", "", line)
            if re.search(r"(?i)vdd_scale", bare):
                e.append(f"第 {n} 行 VDD_SCALE 必須放在大括號內，例如 DC {{1.8*VDD_SCALE}}（ngspice 不接受裸露的 1.8*VDD_SCALE）")
                break
        for m in re.finditer(r"(?im)^\s*let\s+(\w+)\s*=\s*[-+]?\d[\d.]*(?:e[-+]?\d+)?\s*$", src):
            if m.group(1) in metrics:
                e.append(f"`let {m.group(1)} = 常數` 是硬寫答案；結果必須由量測（meas）或向量運算得到"
                         + MEAS_HINT.get(re.sub(r"_(ghz|mhz|khz|hz|db|dbm|mw|v|mv)$", "", m.group(1).lower()), ""))
        for n, line in enumerate(src.splitlines(), 1):
            m = re.match(r"(?i)\s*\.model\s+\S+\s+(\w+)", line)
            if m and m.group(1).lower() not in MODEL_TYPES:
                e.append(f"第 {n} 行 .model 的類型 `{m.group(1)}` 無效：BJT 要寫 NPN/PNP、MOS 寫 NMOS/PMOS、二極體寫 D"
                         "（例：`.model QN NPN (IS=1e-15 BF=150)`；寫成 `.model npn bjt` 會讓電晶體沒有被正確建模）")
                break
        d = dup_devices(src)
        if d:
            e.append("元件名稱重複（SPICE 不分大小寫、同一範圍不可重複，請改名如 RLp/RLn）：" + "、".join(d[:6]))
    elif fmt == "sv":
        if BAN_SV.search(src):
            e.append("含不允許的系統任務/include")
        if not re.search(r"parameter\s+SEED\b", src):
            e.append("tb 需有 `parameter SEED = 1;`")
        if LITERAL_RESULT.search(src.replace('"%', '"')) or LITERAL_SV.search(src):
            e.append("RESULT 輸出含數字常數（硬寫答案）：" + literal_lines(src, LITERAL_RESULT, LITERAL_SV) + LIT_FIX)
    else:
        if BAN_PY.search(src):
            e.append("含不允許的 import/呼叫（os/sys/subprocess/open/eval/exec…）")
        if not re.match(r"\s*(#.*\n|\s*\n)*\s*SEED\s*=\s*\d+", src):
            e.append("檔案需以 `SEED = 1` 開頭")
        if LITERAL_RESULT.search(src):
            e.append("RESULT 含數字常數（硬寫答案）：" + literal_lines(src, LITERAL_RESULT) + LIT_FIX)
    return e


def _parse(out: str) -> dict:
    r = {m.group(1): float(m.group(2)) for m in RES.finditer(out)}
    for m in MEAS.finditer(out):
        r.setdefault(m.group(1), float(m.group(2)))
    return r


_NOISE_LINE = re.compile(r"^(Note: \w+: dc value used for op|Using SPARSE|Using KLU|\s*$|No. of Data Rows|Circuit:|Doing analysis at TEMP|Reference value|Trying gmin|Warning: singular matrix.*Trying|Gmin stepping|Source stepping|Note: Starting (dynamic|true) gmin|Warning: Dynamic gmin stepping failed|Note: True gmin stepping completed)")


def _key_line(log: str) -> str:
    """UNKNOWN 原因摘要：優先取第一個 meas failed / Error / no such 行（根因），沒有才取最後一行。"""
    ls = [l.strip() for l in clean_log(log).splitlines() if l.strip()]
    hit = [l for l in ls if re.search(r"failed|Error|no such|TIMEOUT|error:", l) and "echo" not in l]
    return ((hit or ls or ["(無輸出)"])[0])[:140]


def clean_log(log: str, keep: int = 4000) -> str:
    """去掉重複的無資訊行（例如每個分析一行的 'dc value used for op'），避免把真正的錯誤擠出截斷的尾端；保留較長的尾段供提示分析。"""
    lines = [l for l in log.splitlines() if not _NOISE_LINE.match(l)]
    return "\n".join(lines)[-keep:]


def op_diagnose(files: dict, vmax_ratio: float = 8.0) -> str:
    """ngspice 網表：另跑一次只有 .op 的診斷，列出『電壓遠超過電源』的節點（理想放大器飽和 = 極性/連接錯誤的典型徵兆）。無異常回傳空字串。"""
    main = next((k for k in files if k.endswith(".sp")), None)
    if not main:
        return ""
    t = re.sub(r"(?is)\.control.*?\.endc", "", files[main])
    if t.lstrip().startswith("."):
        t = "* diag\n" + t
    t = re.sub(r"(?im)^\.end\s*$", ".control\nop\nprint allv\nquit\n.endc\n.end", t)
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        (d / "d.sp").write_text(t, encoding="utf-8")
        try:
            _, log = sh(["ngspice", "-b", "d.sp"], d, 40)
        except Exception:
            return ""
    v = {m.group(1): float(m.group(2)) for m in re.finditer(r"(?m)^([A-Za-z_][\w.#]*)\s*=\s*([-+.\deE]+)\s*$", log)}
    sup = max([abs(x) for k, x in v.items() if re.fullmatch(r"vdd\w*|vcc\w*|vin|supply", k, re.I)] + [1.0])
    bad = {k: x for k, x in v.items() if abs(x) > max(5.0, vmax_ratio * sup) and not k.endswith("#branch")}
    if not bad:
        return ""
    lst = ", ".join(f"{k}={x:.3g} V" for k, x in list(bad.items())[:4])
    return (f"直流工作點診斷：{lst}（電源只有約 {sup:g} V）。節點電壓遠超過電源，代表理想放大器（VCVS）飽和在極端值，電路的回授根本沒有成立——"
            "最常見原因：①放大器兩個輸入的極性接反（負回授變成正回授）；②輸入接到沒有被任何元件驅動的節點（例如回授取自一個沒有上拉電流的輸出節點）；③某條支路缺少電流源（如少了第三條鏡射支路）。"
            "請對照參考範例的接法（誤差放大器輸入就是核心的兩個節點 a、b），先讓 op 的每個節點電壓都落在 0~電源之間，再去量其他指標")


def run_scenarios(files: dict, fmt: str, timeout: int = 90) -> list[dict]:
    out = []
    for name, a, b in SCEN[fmt]:
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            for k, v in files.items():
                (d / k).write_text(v, encoding="utf-8")
            main = next(k for k in files if k.endswith(EXT[fmt]))
            if fmt == "sp":
                t = (d / main).read_text(encoding="utf-8")
                t = re.sub(r"(?im)^\s*\.param\s+VDD_SCALE\s*=\s*[-+]?[\d.]+\s*$", f".param VDD_SCALE={a}", t)
                t = re.sub(r"(?im)^\s*\.temp\s+[-+]?[\d.]+\s*$", f".temp {b}", t)
                if t.lstrip().startswith("."):          # ngspice 第一行是標題；LLM 常把 .param 放第一行而被吃掉
                    t = "* acceptance title\n" + t
                (d / main).write_text(t, encoding="utf-8")
                rc, log = sh(["ngspice", "-b", main], d, timeout)
                # meas 失敗只代表那一項量不到（其餘 RESULT 仍有效）；網表/收斂等真正的錯誤才讓整個情境作廢
                core = "\n".join(l for l in log.splitlines() if not re.match(r"\s*(Error: measure|Error: RHS|Error: &|Error: no such vector|Warning from checkvalid|Error: \S+: no such variable)", l)
                                  and "failed!" not in l)
                got = _parse(log)
                # 暫態後段不收斂（timestep too small）只作廢暫態相關的指標；在它之前已完成的 op/dc/ac 的 RESULT 仍然有效，不應整個情境丟掉
                fatal = re.search(r"(?i)(fatal|error:|no such|unknown subckt|singular matrix" + ("" if got else "|timestep too small") + ")", core)
            elif fmt == "sv":
                srcs = [k for k in files if k.endswith(".sv")]
                rc, log = sh(["iverilog", "-g2012", "-Wall", f"-Ptb.SEED={a}", "-o", "s.vvp", *srcs], d, 60)
                fatal = rc != 0
                if rc == 0:
                    rc, log2 = sh(["vvp", "s.vvp"], d, timeout)
                    log += log2
            else:
                t = (d / main).read_text(encoding="utf-8")
                t = re.sub(r"(?m)^(\s*)SEED\s*=\s*\d+", rf"\g<1>SEED = {a}", t, count=1)
                (d / main).write_text(t, encoding="utf-8")
                rc, log = sh(["python3", "-I", main], d, timeout, env={"PYTHONHASHSEED": "0"})
                fatal = rc != 0
            res = _parse(log)
            mt = re.search(r"\$finish called at (\d+)", log)
            out.append({"scenario": name, "ok": rc == 0 and not fatal and bool(res), "results": res, "log": clean_log(log),
                        "sim_time": int(mt.group(1)) if mt else None})
    return out


def judge(specs: list[dict], runs: list[dict]) -> list[dict]:
    rows = []
    for s in specs:
        vals = [r["results"].get(s["name"]) if r["ok"] else None for r in runs]
        known = [v for v in vals if v is not None]
        op, t = s["op"], s["target"]
        if len(known) < len(vals) or not known:
            rows.append({**s, "per_scenario": vals, "worst": None, "status": "UNKNOWN"}); continue
        if op == ">=":
            worst, ok = min(known), min(known) >= t
        elif op == "<=":
            worst, ok = max(known), max(known) <= t
        else:
            worst = min(known, key=lambda v: abs(v - (t[0] + t[1]) / 2)) if False else max(known, key=lambda v: max(t[0] - v, v - t[1]))
            ok = all(t[0] <= v <= t[1] for v in known)
        rows.append({**s, "per_scenario": vals, "worst": worst, "status": "PASS" if ok else "FAIL"})
    return rows


# 量測值的物理合理性：即使數字「達標」，物理上不可能的值（相位餘裕 319°、鎖定時間 0、-200 dBc 這種下限夾值）代表量測/公式有 bug，不得算 PASS
PHYS = [
    (r"phase_margin|^pm_", lambda v: 0 < v < 180, "相位餘裕必須在 0~180° 之間"),
    (r"lock_time|settling_time|startup_time|t_lock", lambda v: v > 0, "時間類指標必須 > 0（0 代表沒有真的量到：鎖定偵測在 t=0 就成立、或偵測條件從未觸發而回傳預設值）"),
    (r"spur.*dbc|dbc.*spur|phase_noise.*dbc", lambda v: v > -190, "dBc 類指標 ≤ -190 幾乎必為下限夾值（如 -200）或除以零，不是真實量測"),
    (r"jitter", lambda v: v > 0, "抖動必須 > 0"),
    (r"(skew|jitter).*_ps$|_ps$.*(skew|jitter)", lambda v: v < 1e5, "skew/抖動超過 100 ns，比任何合理時脈週期都大，通常是單位錯誤（把秒當成 ps）或相位沒有取模/展開出錯"),
    (r"(static|systematic).*offset", lambda v: v != 0, "靜態相位偏移在有隨機失配/雜訊的模型裡不可能剛好是 0.0000——多半是把參考相位直接當輸出相位、或誤差被消掉的公式"),
    (r"(^|_)(pct|percent)$|_percent$", lambda v: 0 <= v <= 100, "百分比必須在 0~100 之間"),
]


def fmt_of(b: dict) -> str:
    return "sp" if any(k.endswith(".sp") for k in b["files"]) else ("py" if any(k.endswith(".py") for k in b["files"]) else "sv")


def corner_invariant(rows: list[dict]) -> list[str]:
    """sp：三個 PVT 角落（電壓/溫度不同）量到的數值幾乎完全相同（相對差 <1e-3、且不是 0），代表量到的很可能是激勵源/設計參數，而不是電路響應。"""
    out = []
    for r in rows:
        v = [x for x in r.get("per_scenario", []) if x is not None]
        if len(v) >= 3 and v[0] != 0 and all(abs(x - v[0]) <= 1e-3 * abs(v[0]) for x in v):
            out.append(r["name"])
    return out


def implausible(rows: list[dict]) -> list[dict]:
    """把物理上不可能的『達標』改判為 FAIL，並記下原因（回饋給 LLM，報告也會標出）。"""
    for r in rows:
        if r["status"] == "UNKNOWN":
            continue
        for pat, okf, why in PHYS:
            if re.search(pat, r["name"]):
                bad = [v for v in r["per_scenario"] if v is not None and not okf(v)]
                if bad:
                    r["status"] = "FAIL"
                    r["why"] = f"數值 {bad[0]} 物理上不合理：{why}。請修正量測/模型（不是把數字調到達標）"
                    break
    return rows


def src_hint(log: str, files: dict | None) -> str:
    """把 iverilog / python 錯誤訊息裡的行號對回原始碼那一行，讓 LLM 看到「哪一行」而不是只有行號。"""
    if not files:
        return ""
    hits = re.findall(r"(\S+\.(?:sv|v)):(\d+):\s*([^\n]*)", log) + [(m[0], m[1], "") for m in re.findall(r'File "([^"]+\.py)", line (\d+)', log)]
    out, seen = [], set()
    for fn, ln, msg in hits:
        key = (fn.split("/")[-1], int(ln))
        src = files.get(key[0])
        if key in seen or src is None:
            continue
        seen.add(key)
        lines = src.splitlines()
        if 1 <= key[1] <= len(lines):
            out.append(f"{key[0]} 第 {key[1]} 行：`{lines[key[1] - 1].strip()[:140]}`" + (f"（{msg.strip()[:80]}）" if msg.strip() else ""))
        if len(out) >= 4:
            break
    return "出錯的原始碼：" + "；".join(out) + "。請改寫這些行（iverilog -g2012 不支援的語法請換成簡單寫法）" if out else ""


MEAS_HINT = {   # 常見「看似只是參數、其實要量」的 spec 該怎麼量（只在被抓到硬寫時附在回饋裡）
    "rf_freq": "（頻率：對輸出做 tran 後用 meas 量相鄰上升緣時間差取倒數，或 `fft` 找峰值頻率；輸入源頻率若是設計參數，也要由量測結果反算，不能直接填）",
    "lo_freq": "（LO 頻率同理：量 LO 節點的週期；不能把 .param 的值直接當結果）",
    "iip3": "（IIP3：雙音 tran → `fft` 取基頻與 2f1-f2 的幅度，IIP3 = Pin + (P_fund − P_im3)/2；或兩個不同輸入功率下量測 P_fund 與 P_im3 外插）",
    "noise_figure": "（NF：`.noise` 分析取輸出雜訊與增益，NF = 10·log10(總輸出雜訊 / 僅來自訊號源電阻的輸出雜訊)；ngspice 的 `noise` 向量可用 `print onoise_total`）",
    "nf": "（NF：用 `.noise` 分析，見 noise_figure 的作法）",
}

LANG_EXT = {"sp": ".sp", "spice": ".sp", "ngspice": ".sp", "cir": ".sp", "net": ".sp", "netlist": ".sp", "text": None, "": None,
            "sv": ".sv", "systemverilog": ".sv", "verilog": ".sv", "v": ".sv", "py": ".py", "python": ".py"}


def extract_code(txt: str, fmt: str):
    """從 LLM 回覆取出程式檔。回傳 (files, 診斷)。容忍：副檔名/語言標記五花八門（.cir/.spice/verilog…）、
    最後一個區塊沒有收尾 ```（被長度截斷）、完全沒有 fence 但內容明顯是 netlist。診斷用於回饋與報告。"""
    want = EXT[fmt]
    files = {}
    for m in re.finditer(r"```([A-Za-z][\w+-]*)?(?:[ \t]+name=([\w.\-]+))?[ \t]*\n(.*?)(?:```|\Z)", txt, re.S):
        lang, name, body = (m.group(1) or "").lower(), m.group(2), m.group(3)
        closed = m.group(0).rstrip().endswith("```") and len(m.group(0)) > 3 + len(body) - 1 and m.group(0).endswith("```")
        ext = LANG_EXT.get(lang)
        if name and "." in name:
            ext = "." + name.rsplit(".", 1)[1].lower()
            ext = LANG_EXT.get(ext[1:], ext) if ext != want else want
        if ext is None and want == ".sp" and re.search(r"^\s*\.(end|tran|ac|dc|param|model)\b", body, re.M | re.I):
            ext = ".sp"
        if ext != want or not body.strip():
            continue
        files[name if name and name.endswith(want) else f"solution{want}"] = body
        if not closed:
            files["__truncated__"] = "1"
    diag = {"chars": len(txt), "head": txt.strip()[:160].replace("\n", " ⏎ "), "fences": txt.count("```")}
    if not files and fmt == "sp" and re.search(r"^\s*\.end\s*$", txt, re.M | re.I) and re.search(r"^\s*\.(tran|ac|dc)\b", txt, re.M | re.I):
        files[f"solution{want}"] = txt.strip() + "\n"        # 沒用 fence 但整段就是 netlist
        diag["no_fence_raw"] = True
    trunc = files.pop("__truncated__", None)
    if trunc:
        diag["truncated"] = True
    if fmt == "sp" and files and not any(re.search(r"^\s*\.end\s*$", v, re.M | re.I) for v in files.values()):
        diag["truncated"] = True       # netlist 沒有 .end ＝ 幾乎一定是被截斷
    return files, diag


def _feedback(static: list[str], runs: list[dict], rows: list[dict], files: dict | None = None) -> str:
    if static:
        return "靜態檢查未過：" + "；".join(static)
    bad = [r for r in runs if not r["ok"]]
    if bad:
        return "工具執行失敗/沒有 RESULT：" + "；".join(
            f"{r['scenario']}: {ngspice_hint(r['log']) or r['log'][-500:]}" for r in bad[:2]) + (
            "；" + src_hint(bad[0]["log"], files) if src_hint(bad[0]["log"], files) else "")
    txt = "規格未達（取最差情境）：" + "；".join(
        f"{r['name']} 最差={r['worst']} 需 {r['op']} {r['target']}（各情境 {r['per_scenario']}）" + (f" ⚠{r['why']}" if r.get("why") else "") for r in rows if r["status"] != "PASS")
    inv = corner_invariant(rows) if runs and runs[0].get("scenario") == "TT" else []
    if inv:
        txt += ("\n⚠ 下列指標在 TT/SS_hot/FF_cold 三個角落（電壓與溫度都不同）數值幾乎完全相同：" + "、".join(inv) +
                "。真實電路的雜訊、功耗、速度、kickback 一定隨角落改變——這代表你量到的是激勵源（例如輸入步階/正弦振幅、PWL 電源）而不是電路節點。請檢查量測的向量，改量電路內部或輸出節點。")
    if any(r["status"] == "FAIL" and re.search(r"sndr|snr|enob|sfdr|thd", r["name"]) for r in rows):
        txt += ("\n⚠ FFT 類指標先檢查量測方法本身：非相干取樣（FIN/FS×N 不是整數）加 Hann 視窗、又只算訊號峰值 ±2 bin，洩漏會把 SNDR 壓到約 36 dB——"
                "連理想的 523 階量化器都只量到 36 dB（已驗證），與電路好壞無關。請改用相干取樣：選與 N 互質的整數 M（如 N=4096、M=1847，FIN=M/N×FS），"
                "不加視窗，訊號只取第 M 個 bin；並先用『理想量化器』跑同一套 FFT 流程，確認量測基準比目標高至少 3 dB，再調電路。"
                "另外：理想 SNDR ≈ 6.02×log2(總階數)+1.76；階數總和不足（例如 523 階≈55 dB）即使完美校正也到不了更高的目標。")
    if runs:
        mm = {k: float(v) for k, v in re.findall(r"^(vmax|vmin|vsup)\s*=\s*([-+.\deE]+)", runs[0]["log"], re.M)}
        if len(mm) == 3 and abs(mm["vmax"] - mm["vmin"]) < 1e-6 and abs(mm["vmax"] - mm["vsup"]) < 1e-3:
            txt += ("；⚠ vmax=vmin=供電電壓：你量振幅的節點是電源（或被理想電源/交流接地釘住的節點），不是振盪節點。"
                    "請改量集極/諧振槽上的節點（例如 `meas tran vmax max v(c)`），振幅才有意義")
    for r in rows:
        pos = [v for v in (r.get("per_scenario") or []) if v is not None and v > 0]
        if len(pos) >= 2 and max(pos) / min(pos) > 10 and r["status"] != "PASS":
            txt += (f"；⚠ {r['name']} 各情境差超過 10 倍（{r['per_scenario']}）：電路在某個 corner 掉到不同的工作點或啟動失敗，"
                    "不是參數微調能解決。請檢查差很多的那個 corner（SS_hot/FF_cold 的 VDD_SCALE 與 .temp）的直流工作點與啟動電路")
    names = {r["name"]: r for r in rows}
    va = names.get("vamp_vpp")
    if va and va["worst"] is not None and va["worst"] <= 1e-6 and any(
            r["status"] == "PASS" for k, r in names.items() if k.startswith(("startup", "osc_freq", "t_start"))):
        txt += "；⚠ 矛盾：振幅為 0（沒有振盪）卻有起振/頻率類指標通過 → 那是初始瞬態或踢擊造成的假值，請先讓電路真的振盪（檢查 .model 類型、偏置、起振條件 gm·Rp>1）"
    if files and any(k.endswith(".sp") for k in files):
        dg = op_diagnose(files)
        if dg:
            txt += "；⚠ " + dg
    if any(r["status"] == "UNKNOWN" for r in rows) and runs:
        h = ngspice_hint(runs[0]["log"])
        txt += "；有項目量不到（UNKNOWN）：" + (h or runs[0]["log"][-400:])
    return txt


def solve(llm, issue: dict, max_attempts: int = 3) -> dict:
    fmt = issue["solver_format"]
    tool = {"sp": "ngspice", "sv": "iverilog", "py": "python3"}[fmt]
    if not have(tool):
        raise SystemExit(f"缺少 {tool}")
    specs = [s for s in issue["specs"] if s["name"] in issue["acceptance"]["metrics"]]
    brief = (f"issue：{issue['title']}\n領域：{issue['domain']}｜solver_format={fmt}｜製程/模型假設：{issue['process_assumption']}\n情境：{issue['scenario']}\n"
             f"硬限制：{'；'.join(issue['constraints'])}\n取捨：{'；'.join(issue['tradeoffs']) if isinstance(issue['tradeoffs'], list) else issue['tradeoffs']}\n"
             f"常見陷阱（請避開）：{'；'.join(issue['pitfalls'])}\n測試台構想：{issue['acceptance']['testbench_sketch']}\n"
             "必須輸出的指標與規格：\n" + "\n".join(f"- {s['name']} {s['op']} {s['target']} {s.get('unit', '')}（{s.get('cond', '')}）" for s in specs))
    base_brief = brief
    lib_txt, lib_ids = library.reference_text(issue)
    if lib_txt:
        brief += "\n\n" + lib_txt
    feedback, hist, best, best_score, prev = "", [], None, (-1, -1), {}
    last_sig = None
    last_bad: dict = {}      # 最近一次「有靜態錯誤」的檔案：沒有可跑的版本時，讓下一輪在它的基礎上只修錯誤，而不是整份重寫（重寫會每輪冒出新錯誤）
    for n in range(1, max_attempts + 1):
        try:
            if n == 2:      # 重試時 prompt 已多了「上一版檔案 + 回饋」；範例縮成 1 個、3500 字，讓 prompt 仍放得進 Groq 免費層的單次上限
                small, _ = library.reference_text(issue, k=1, max_chars=3500)
                brief = base_brief + ("\n\n" + small if small else "")
            prev_txt = ""
            if prev:
                prev_txt = ("\n\n# 目前最好的一版（請在這份基礎上修改；保留已經 PASS 的指標對應的部分，但未達標指標對應的關鍵參數/結構必須實質改動，不要原樣重新輸出）\n" +
                            "\n".join(f"```{'spice' if k.endswith('.sp') else ('systemverilog' if k.endswith('.sv') else 'python')} name={k}\n{v}\n```" for k, v in prev.items()))
            if not prev and last_bad:
                prev_txt = ("\n\n# 上一版（有靜態錯誤，尚未能執行）：請只修正下方回饋列出的錯誤，其他部分一字不改，並重新輸出完整檔案\n" +
                            "\n".join(f"```{'spice' if k.endswith('.sp') else ('systemverilog' if k.endswith('.sv') else 'python')} name={k}\n{v}\n```" for k, v in last_bad.items()))
            fb_txt = f"\n\n# 上一輪驗收回饋（請修正後重新輸出完整檔案）\n{feedback}" if feedback else ""
            kw = {"compact": base_brief + prev_txt + fb_txt} if "compact" in inspect.signature(llm.complete).parameters else {}   # 供有單次上限的供應商（Groq 免費層）使用：拿掉範例庫
            txt = llm.complete(system_for(fmt), brief + prev_txt + fb_txt, max_tokens=2600, tag=f"solve#{n}", **kw)

        except BudgetExceeded as e:
            hist.append({"attempt": n, "note": f"額度不足：{e}"}); break
        files, diag = extract_code(txt, fmt)
        if (not files or diag.get("truncated")) and diag["fences"] == 0 and diag["chars"] < 1500 or (not files and getattr(llm, "last_finish", "") == "length"):
            # 回覆很短、沒有任何程式碼：多半是「思考/推理片段」被當成輸出，或輸出額度被吃光。同一輪內立刻重問一次：加大額度並要求直接給程式碼。
            try:
                txt2 = llm.complete(system_for(fmt) + "\n\n【重要】不要輸出任何推理、計算或說明文字；第一個字元就是 ``` ，只輸出完整的程式碼區塊。",
                                    brief + prev_txt + (f"\n\n# 上一輪驗收回饋（請修正後重新輸出完整檔案）\n{feedback}" if feedback else ""),
                                    max_tokens=5000, tag=f"solve#{n}b")
                f2, d2 = extract_code(txt2, fmt)
                if f2:
                    files, diag, txt = f2, d2, txt2
                    diag["reask"] = True
            except BudgetExceeded:
                pass
        if not files:
            if diag["fences"] == 1 or (diag["fences"] % 2 == 1):
                st = [f"回覆被截斷或程式碼區塊沒有收尾（共 {diag['chars']} 字元、{diag['fences']} 個 ``` 標記）：請縮短輸出——精簡註解、只保留必要元件與量測，並確保最後以 ``` 收尾"]
            elif diag["chars"] < 40:
                st = [f"回覆幾乎是空的（{diag['chars']} 字元）"]
            else:
                st = [f"沒有可用的程式碼區塊：請只輸出一個 ```{ {'sp': 'spice', 'sv': 'systemverilog', 'py': 'python'}[fmt] } name=solution{EXT[fmt]} 區塊（你的回覆開頭是：{diag['head'][:80]}）"]
        else:
            st = static_checks(files, fmt, issue["acceptance"]["metrics"])
            if diag.get("truncated") and not st:
                st = [f"程式碼疑似被截斷（沒有 .end 或最後區塊未收尾，共 {diag['chars']} 字元）：請縮短輸出並確保以 .end 結尾"]
        if st and files:
            last_bad = files
        runs = [] if st else run_scenarios(files, fmt)
        if runs and fmt == "sv" and len(runs) > 1 and all(r.get("sim_time") == 0 for r in runs) and all(r["results"] == runs[0]["results"] for r in runs):
            # 模擬時間為 0 且各 seed 結果完全相同 ＝ 沒有時脈/事件被模擬、也沒有隨機激勵，RESULT 是公式在 initial 區塊直接算出來的。這不是驗證。
            st = ["模擬時間為 0（$finish 發生在 t=0）且三組 seed 的結果完全相同：RESULT 是公式直接算出來的，不是模擬出來的。請用時脈驅動的行為模型（always @(posedge clk)、延遲、事件），"
                  "讓指標由模擬過程中的計數/量測得出，而且不同 seed 的結果應隨隨機激勵而不同"]
            runs = []
        rows = implausible(judge(specs, runs)) if runs else [{**s, "per_scenario": [], "worst": None, "status": "UNKNOWN"} for s in specs]
        ok = not st and all(r["status"] == "PASS" for r in rows)
        gold = None
        if ok and fmt == "sv":      # 獨立驗收：agent 自評 PASS 之後，再用 harness 自己的 testbench 驗一次（FIFO 類；不適用則略過）
            gold = golden.check(files, text=base_brief)
            if gold["applicable"] and not gold["ok"]:
                ok = False
        cur = {"files": files, "static": st, "runs": runs, "rows": rows, "ok": ok, "attempt": n, "golden": gold}
        score = (sum(r["status"] == "PASS" for r in rows) if runs and not st else 0, n)     # 以 PASS 數為準，同分取較新的
        if best is None or score >= best_score:
            best, best_score, prev = cur, score, (files if runs and not st else prev)
        hist.append({"attempt": n, "llm": (f"{getattr(llm, 'last_provider', '')}/{getattr(llm, 'last_model', '')}" if getattr(llm, "last_provider", "") else ""),
                     "static": st, "tail": (" | ".join((r["scenario"] + ": " + _key_line(r["log"])) for r in runs[:1]) if runs and any(x["status"] == "UNKNOWN" for x in rows) else ""),
                     "raw": {k: diag[k] for k in ("chars", "fences", "head")} | ({"reask": True} if diag.get("reask") else {}) | {"finish": getattr(llm, "last_finish", "")}, "specs": [{"name": r["name"], "worst": r["worst"], "status": r["status"]} for r in rows]})
        if ok:
            break
        feedback = _feedback(st, runs, rows, files)
        sig = tuple(r["worst"] for r in rows) if runs and not st else None
        if sig is not None and sig == last_sig:
            feedback = ("⚠ 這一輪的所有指標數值與上一輪完全相同 → 你的修改沒有影響任何指標（多半是原樣重新輸出）。"
                        "請不要只微調：先在程式開頭用註解列出『每個未達標指標由哪些參數/公式決定』，再大幅改動這些關鍵參數（例如把差距最大的指標對應的參數改變 2 倍以上），"
                        "並確認新數值確實朝規格方向移動。\n") + feedback
        last_sig = sig if sig is not None else last_sig
        if gold and gold["applicable"] and not gold["ok"]:
            feedback += ("\n\n獨立驗收（harness 自己的 testbench，與你自己寫的 tb 無關）未通過：" + "；".join(gold["errors"][:6]) +
                         "。它以 harness 自己的 cycle-accurate 參考模型逐週期檢查（FIFO：旗標/資料/邊界/reset/吞吐；UART：frame 格式與位元時序；"
                         "計數器：逐週期計數與 reset；arbiter：one-hot/無請求不授權/持續請求必有授權）。請修正 DUT（不是改 tb）。")
    return {"issue_id": issue["id"], "title": issue["title"], "format": fmt, "tool": tool, "attempts": len(hist), "history": hist, "library": lib_ids,
            "passed": bool(best and best["ok"]), "best": best, "golden": (best or {}).get("golden"), "scenarios": [s[0] for s in SCEN[fmt]]}


def save(res: dict, issue: dict) -> Path:
    d = SOLUTIONS / issue["id"]
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    b = res["best"] or {"files": {}, "rows": [], "runs": [], "static": ["無輸出"]}
    for k, v in b["files"].items():
        (d / k).write_text(v, encoding="utf-8")
    figs = []
    sp = next((v for k, v in b["files"].items() if k.endswith(".sp")), None)
    if sp:
        from . import viz
        figs = viz.write_all(d, sp, issue["title"])
    L = [f"# 驗收報告 — {issue['id']}｜{issue['title']}", "",
         f"- 結論：{'✅ **全部 spec 在最差情境下 PASS**' if res['passed'] else '❌ **未通過驗收**'}（{res['attempts']} 輪；工具 `{res['tool']}`；情境 {', '.join(res['scenarios'])}）",
         "- 判定方式：程式依工具輸出，取各情境**最差值**比對 spec；LLM 的文字宣稱不算", ""]
    L += ["| Spec | 條件 | 目標 | 最差值 | 各情境 | 判定 |", "|---|---|---|---|---|---|"]
    for r in b["rows"]:
        L.append(f"| `{r['name']}` | {r['op']} | {r['target']} {r.get('unit', '')} | {r['worst'] if r['worst'] is not None else '—'} | "
                 f"{r['per_scenario']} | {'✅' if r['status'] == 'PASS' else ('❌' if r['status'] == 'FAIL' else '❔')} {r['status']}{' ⚠數值不合理' if r.get('why') else ''} |")
    ci = corner_invariant(b["rows"]) if fmt_of(b) == "sp" else []
    if ci:
        L += ["", f"- ⚠ 下列指標在所有 PVT 角落數值幾乎相同：{', '.join(f'`{x}`' for x in ci)}——真實電路不會如此，量到的很可能是激勵源/設計參數而非電路響應，即使判 PASS 也不可信"]
    py_src = "\n".join(v for k, v in b["files"].items() if k.endswith(".py"))
    cr = const_results(py_src) if py_src else []
    if cr:
        L += ["", f"- ⚠ 下列 RESULT 變數在程式裡只被指定過數字常數、沒有任何計算：{', '.join(f'`{x}`' for x in cr)}。"
                  "它們是「設計參數回報」而非量測結果，即使判 PASS 也不代表經過驗證（跨 seed 數值完全相同是典型徵兆）"]
    if res.get("library"):
        L += ["", f"- 參考範例庫：{', '.join(res['library'])}（僅示範寫法，設計與數值由解答自行完成）"]
    if figs:
        L += ["", "## 電路與響應圖", *[f"- `{x}`（瀏覽器直接開啟）" for x in figs],
              "- circuit.svg 為依網表連線自動排版的連接圖；response.svg 為 TT 情境 ngspice 重跑曲線"]
    g = b.get("golden")
    if g is not None:
        L += ["", "## 獨立驗收（harness 的 golden testbench）"]
        if not g["applicable"]:
            L += [f"- 未套用：{g['why']}（此題只有 agent 自己寫的 testbench 把關）"]
        else:
            kind = {"fifo": "同步 FIFO", "uart_tx": "UART TX", "counter": "計數器", "arbiter": "arbiter"}.get(g.get("kind"), g.get("kind", ""))
            L += [f"- 結論：{'✅ 通過' if g['ok'] else '❌ 未通過'}｜類型：{kind}｜DUT 模組 `{g['info']['module']}`｜{g.get('mode', '—')}",
                  "- 檢查：以 harness 自己的 cycle-accurate 參考模型逐週期驗證（不信任 DUT 輸出/旗標），3 組 seed、含中途 reset 與邊界情境"]
            L += [f"  - {x}" for x in g.get("errors", [])]
            if g["ok"] and g.get("runs"):
                L += [f"- 模擬統計（seed 1）：{', '.join(f'{k}={v}' for k, v in g['runs'][0].items() if k not in ('golden_done',))}"]
    L += ["", "## 嘗試紀錄"]
    for h in res["history"]:
        L.append(f"- 第 {h['attempt']} 輪" + (f"（LLM：{h['llm']}）" if h.get("llm") else "") + "：" + (("靜態檢查未過：" + "；".join(h["static"])) if h.get("static") else
                                              h.get("note") or "；".join(f"{s['name']}={s['worst']}({s['status']})" for s in h["specs"])))
        if h.get("tail"):
            L.append(f"  - 有指標量不到（UNKNOWN），第一個情境的輸出末行：`{h['tail']}`")
        if h.get("static") and h.get("raw") and any(k in " ".join(h["static"]) for k in ("沒有可用", "截斷", "空的")):
            L.append(f"  - LLM 原始回覆診斷：{h['raw']['chars']} 字元、{h['raw']['fences']} 個 ``` 標記、finish={h['raw'].get('finish') or '?'}；開頭：`{h['raw']['head'][:120]}`")
    if b["static"]:
        L += ["", "## 最後一輪的靜態檢查問題", *[f"- {x}" for x in b["static"]]]
    L += ["", "## 檔案", *[f"- `{k}`" for k in b["files"]], "", "## 各情境工具輸出（末段）"]
    for r in b["runs"]:
        L += [f"### {r['scenario']}（{'ok' if r['ok'] else '失敗'}）", "```", r["log"][-800:], "```"]
    L += ["", "> 開源工具、內嵌理想/level-1 模型；結果只代表此模型，不代表任何實際製程。"]
    (d / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    wjson(d / "result.json", {k: res[k] for k in ("issue_id", "title", "format", "tool", "attempts", "history", "passed", "scenarios")} |
          {"specs": [{k: r[k] for k in ("name", "op", "target", "worst", "per_scenario", "status")} for r in b["rows"]]})
    return d


# ---------------------------------------------------------------- selftest
def selftest_issue(fmt: str, date: dt.date) -> dict:
    sp = {"sp": [("f3db_hz", "between", [900, 1100], "Hz"), ("dc_gain_db", ">=", -0.5, "dB"), ("vout_ratio", "between", [0.99, 1.01], "ratio"), ("settle_dummy_x", "<=", 1000, "x")],
          "sv": [("max_err_lsb", "<=", 0.51, "LSB"), ("codes_tested", ">=", 1000, "count"), ("monotonic_violations", "<=", 0, "count"), ("neg_codes", "<=", 0, "count")],
          "py": [("sndr_db", "between", [46, 53], "dB"), ("enob_bits", "between", [7.4, 8.6], "bit"), ("samples", ">=", 1000, "count"), ("clip_count", "<=", 0, "count")]}[fmt]
    return {"id": f"ISS-{date:%Y%m%d}-SELFTEST-{fmt}", "title": f"pipeline self-test ({fmt})", "domain": {"sp": "analog", "sv": "digital", "py": "mixed"}[fmt],
            "theme": "selftest", "scenario": "管線自我測試（非真實難題）", "difficulty": 1, "process_assumption": "理想元件", "solver_format": fmt,
            "specs": [{"name": n, "op": o, "target": t, "unit": u, "cond": "selftest"} for n, o, t, u in sp], "constraints": ["無"], "tradeoffs": ["無"],
            "pitfalls": ["硬寫答案", "忽略 corner"], "corners": ["TT", "SS_hot", "FF_cold"], "deliverables": ["解答檔"], "date": date.isoformat(),
            "acceptance": {"tool": {"sp": "ngspice", "sv": "iverilog", "py": "python"}[fmt], "testbench_sketch": "selftest", "metrics": [x[0] for x in sp]}}
