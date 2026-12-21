"""獨立驗收（harness 自己寫的 testbench，不是 agent 寫的）。

目前涵蓋：同步 FIFO。做法：從解答檔偵測 DUT 模組與埠名（clk/rst/wr/rd/wdata/rdata/full/empty），
產生一個包裝用的 `gtb`，以 harness 固定的 cycle-accurate 參考模型逐週期驗證。
參考模型的「接受/拒絕」決定只看模型自己的計數，**不看 DUT 的旗標**；因此 agent 的旗標邏輯寫錯時無法自圓其說。
偵測不到或不適用 → 回報「未套用」，不影響原判定。
"""
from __future__ import annotations

import re
import tempfile
from pathlib import Path

from .common import sh

ALIAS = {
    "clk": r"clk|clock|clk_i|clock_i",
    "rst": r"rst|rst_n|rstn|reset|reset_n|resetn|rst_i|arst_n|rst_ni",
    "wr": r"wr_en|wen|we|push|write|wr|winc|wr_i|wr_en_i|write_en|w_en",
    "rd": r"rd_en|ren|re|pop|read|rd|rinc|rd_i|rd_en_i|read_en|r_en",
    "wdata": r"wdata|din|data_in|wr_data|d|data_i|wdata_i|write_data|din_i",
    "rdata": r"rdata|dout|data_out|rd_data|q|data_o|rdata_o|read_data|dout_o",
    "full": r"full|wfull|fifo_full|full_o",
    "empty": r"empty|rempty|fifo_empty|empty_o",
}
DEPTH_NAMES = {"DEPTH", "D", "FIFO_DEPTH", "DEPTH_P", "N", "SIZE", "ENTRIES", "DEPTH_I"}
WIDTH_NAMES = {"WIDTH", "W", "DATA_WIDTH", "DATA_W", "DW", "WIDTH_P"}


def _strip(src: str) -> str:
    src = re.sub(r"/\*.*?\*/", " ", src, flags=re.S)
    return re.sub(r"//[^\n]*", " ", src)


def detect(src: str):
    """回傳 (info, 原因)；info = {module, ports{role:name}, rst_active_low, D, W}"""
    s = _strip(src)
    for m in re.finditer(r"\bmodule\s+(\w+)\s*(#\s*\((.*?)\))?\s*\((.*?)\)\s*;", s, re.S):
        name, _, params, ports = m.groups()
        if re.search(r"tb|test|bench|golden", name, re.I):
            continue
        roles: dict[str, str] = {}
        extra_in = []
        for p in re.split(r",", re.sub(r"\[[^\]]*\]", " ", ports)):
            mm = re.search(r"\b(input|output|inout)\b(?:\s+(?:logic|reg|wire|signed))*\s+(\w+)\s*$", p.strip(), re.S)
            if not mm:
                continue
            d, pn = mm.groups()
            for role, pat in ALIAS.items():
                if re.fullmatch(pat, pn, re.I) and role not in roles:
                    roles[role] = pn
                    break
            else:
                if d == "input":
                    extra_in.append(pn)
        # ANSI 的 "input a, b," 省略方向的後續埠不處理 → 找不到就視為不適用
        if not {"clk", "wr", "rd", "wdata", "rdata", "full", "empty"} <= set(roles):
            continue
        if extra_in:
            return None, f"DUT 有 harness 不認得的輸入埠：{', '.join(extra_in)}"
        D = W = None
        for pm in re.finditer(r"\b(\w+)\s*=\s*(\d+)\b", params or ""):
            n, v = pm.group(1).upper(), int(pm.group(2))
            if n in DEPTH_NAMES and D is None:
                D = v
            elif n in WIDTH_NAMES and W is None:
                W = v
        if not D or not W or D < 2 or D > 4096 or W > 64:
            return None, "讀不到 DUT 的深度/位寬預設值（需為整數常數的 parameter）"
        rst = roles.get("rst")
        low = bool(rst and re.search(r"n$|n_|_ni$|resetn|rstn", rst, re.I))
        return {"module": name, "ports": roles, "low": low, "D": D, "W": W}, ""
    return None, "找不到像 FIFO 的 DUT 模組（需有 clk/wr/rd/wdata/rdata/full/empty 埠）"


TB = r"""
module gtb;
  parameter SEED = 1;
  localparam W = @W@;
  localparam D = @D@;
  localparam RSTV = @RSTV@;
  reg clk = 0; reg rst = ~RSTV; reg wr = 0, rd = 0; reg [W-1:0] wd = 0;
  wire [W-1:0] rq; wire fl, em;
  @DUT@ dut(@CONN@);
  always #5 clk = ~clk;

  reg [W-1:0] q [0:D-1];
  integer qh, qc, seed, errs_flag, errs_data, errs_rst, errs_cap, cyc, mode, i, k, xfers, xcyc;
  reg [W-1:0] popped, exp_d, tmp;
  reg wr_acc, rd_acc, have_pop;
  reg [W-1:0] pop_val;

  function [W-1:0] rnd(input integer dummy);
    begin rnd = {$random(seed), $random(seed)}; end
  endfunction

  // 在 negedge 呼叫：先依「上個 posedge 施加的輸入」更新模型，再比對輸出
  task settle;
    begin
      wr_acc = wr && (qc < D);
      rd_acc = rd && (qc > 0);
      have_pop = 0;
      if (rd_acc) begin pop_val = q[qh]; have_pop = 1; qh = (qh + 1) % D; qc = qc - 1; end
      if (wr_acc) begin q[(qh + qc) % D] = wd; qc = qc + 1; end
      if (fl !== (qc == D)) errs_flag = errs_flag + 1;
      if (em !== (qc == 0)) errs_flag = errs_flag + 1;
      if (mode == 1) begin
        if (qc > 0 && rq !== q[qh]) errs_data = errs_data + 1;
      end else if (mode == 2) begin
        if (have_pop && rq !== pop_val) errs_data = errs_data + 1;
      end
    end
  endtask

  task step(input w, input r, input [W-1:0] d);
    begin
      wr = w; rd = r; wd = d;
      @(posedge clk); @(negedge clk);
      settle;
      cyc = cyc + 1;
    end
  endtask

  task do_reset;
    begin
      wr = 0; rd = 0; rst = RSTV;
      @(posedge clk); @(negedge clk); @(posedge clk); @(negedge clk);
      rst = ~RSTV; qh = 0; qc = 0;
      @(posedge clk); @(negedge clk);
      if (fl !== 1'b0 || em !== 1'b1) errs_rst = errs_rst + 1;
    end
  endtask

  integer ph, pw, pr, n;
  initial begin
    seed = SEED; errs_flag = 0; errs_data = 0; errs_rst = 0; errs_cap = 0; cyc = 0; qh = 0; qc = 0; mode = 0;
    @(negedge clk);
    do_reset;
    // --- 模式偵測：寫入 1 筆、不讀，看 rdata 是否已出現（FWFT=1；暫存讀出=2）---
    tmp = rnd(0) | 1;
    wr = 1; rd = 0; wd = tmp; @(posedge clk); @(negedge clk); wr = 0;
    if (em !== 1'b0) errs_flag = errs_flag + 1;
    @(posedge clk); @(negedge clk);
    mode = (rq === tmp) ? 1 : 2;
    qh = 0; qc = 1; q[0] = tmp;
    // --- 1. 容量：連續寫到滿，旗標必須在剛好 D 筆時才拉起；滿了再寫必須被忽略 ---
    for (i = 1; i < D; i = i + 1) begin
      step(1, 0, rnd(0));
      if (fl !== (qc == D)) errs_cap = errs_cap + 1;
    end
    if (qc != D || fl !== 1'b1) errs_cap = errs_cap + 1;
    for (i = 0; i < 3; i = i + 1) step(1, 0, rnd(0));          // 滿了硬寫：應被丟棄
    // --- 2. 全部讀空，順序與資料需完全一致；空了再讀必須被忽略 ---
    if (mode == 2) begin
      for (i = 0; i < D; i = i + 1) step(0, 1, 0);
      step(0, 0, 0);
    end else begin
      for (i = 0; i < D; i = i + 1) step(0, 1, 0);
    end
    if (em !== 1'b1) errs_cap = errs_cap + 1;
    for (i = 0; i < 3; i = i + 1) step(0, 1, 0);               // 空了硬讀
    // --- 3. 隨機流量（多種占空比），資料與旗標逐週期比對 ---
    for (ph = 0; ph < 8; ph = ph + 1) begin
      case (ph)
        0: begin pw = 90; pr = 10; end
        1: begin pw = 10; pr = 90; end
        2: begin pw = 50; pr = 50; end
        3: begin pw = 100; pr = 100; end
        4: begin pw = 100; pr = 30; end
        5: begin pw = 30; pr = 100; end
        6: begin pw = 70; pr = 70; end
        default: begin pw = 55; pr = 45; end
      endcase
      for (n = 0; n < 3000; n = n + 1)
        step((($random(seed) & 32'h7fffffff) % 100) < pw, (($random(seed) & 32'h7fffffff) % 100) < pr, rnd(0));
    end
    // --- 4. 中途 reset：必須回到空、且不得吐出舊資料 ---
    for (i = 0; i < 5; i = i + 1) step(1, 0, rnd(0));
    do_reset;
    if (mode == 2) begin
      step(1, 0, rnd(0)); step(1, 0, rnd(0)); step(0, 1, 0); step(0, 1, 0); step(0, 0, 0);
    end else begin
      step(1, 0, rnd(0)); step(1, 0, rnd(0)); step(0, 1, 0); step(0, 1, 0);
    end
    // --- 5. 吞吐量：預填一半後，讀寫每週期都開 2000 週期，必須每週期各傳 1 筆、且全程資料/旗標無錯 ---
    do_reset;
    for (i = 0; i < D / 2; i = i + 1) step(1, 0, rnd(0));
    i = errs_flag + errs_data;
    xfers = 0;
    for (n = 0; n < 2000; n = n + 1) begin
      step(1, 1, rnd(0));
      if (wr_acc && rd_acc) xfers = xfers + 1;
    end
    if (errs_flag + errs_data != i) xfers = 0;
    $display("GOLDEN fifo_mode = %0d", mode);
    $display("GOLDEN golden_data_errors = %0d", errs_data);
    $display("GOLDEN golden_flag_errors = %0d", errs_flag);
    $display("GOLDEN golden_capacity_errors = %0d", errs_cap);
    $display("GOLDEN golden_reset_errors = %0d", errs_rst);
    $display("GOLDEN golden_stream_pct = %0d", xfers * 100 / 2000);
    $display("GOLDEN golden_cycles = %0d", cyc);
    $finish;
  end
  initial begin #50000000; $display("GOLDEN timeout = 1"); $finish; end
endmodule
"""

GRE = re.compile(r"GOLDEN\s+(\w+)\s*=\s*(-?\d+)")


def check_fifo(files: dict, seeds=(1, 2, 3)) -> dict:
    src = "\n".join(v for k, v in files.items() if k.endswith(".sv"))
    info, why = detect(src)
    if not info:
        return {"applicable": False, "ok": True, "why": why}
    p = info["ports"]
    conn = [f".{p['clk']}(clk)", f".{p['wr']}(wr)", f".{p['rd']}(rd)", f".{p['wdata']}(wd)",
            f".{p['rdata']}(rq)", f".{p['full']}(fl)", f".{p['empty']}(em)"]
    if "rst" in p:
        conn.append(f".{p['rst']}(rst)")
    tb = (TB.replace("@W@", str(info["W"])).replace("@D@", str(info["D"])).replace("@RSTV@", "0" if info["low"] else "1")
          .replace("@DUT@", info["module"]).replace("@CONN@", ", ".join(conn)))
    runs = []
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        for k, v in files.items():
            (d / k).write_text(v, encoding="utf-8")
        (d / "golden_tb.sv").write_text(tb, encoding="utf-8")
        srcs = [k for k in files if k.endswith(".sv")] + ["golden_tb.sv"]
        for sd in seeds:
            rc, log = sh(["iverilog", "-g2012", "-s", "gtb", f"-Pgtb.SEED={sd}", "-o", "g.vvp", *srcs], d, 60)
            if rc != 0:
                return {"applicable": True, "ok": False, "info": info, "errors": ["golden testbench 編譯失敗（DUT 的埠或語法與 harness 不相容）：" + log[-300:]], "runs": []}
            rc, log = sh(["vvp", "g.vvp"], d, 120)
            res = {m.group(1): int(m.group(2)) for m in GRE.finditer(log)}
            runs.append(res)
    errs = []
    for sd, r in zip(seeds, runs):
        if not r or "timeout" in r or "golden_cycles" not in r:
            errs.append(f"seed {sd}：golden 模擬未正常結束")
            continue
        for k in ("golden_data_errors", "golden_flag_errors", "golden_capacity_errors", "golden_reset_errors"):
            if r.get(k, 1):
                errs.append(f"seed {sd}：{k} = {r.get(k)}")
        if r.get("golden_stream_pct", 0) < 100:
            errs.append(f"seed {sd}：連續讀寫吞吐 {r.get('golden_stream_pct')}%（應為 100%，或期間有資料/旗標錯誤）")
    return {"applicable": True, "ok": not errs, "info": info, "errors": errs, "runs": runs,
            "mode": {1: "FWFT（資料在 rd_en 前已出現）", 2: "暫存讀出（rd_en 後下一拍出資料）"}.get((runs[0] or {}).get("fifo_mode") if runs else 0, "未知")}


# ====================================================================== 通用模組解析（UART / 計數器 / arbiter 用）
def _ev(expr: str, params: dict):
    e = expr.strip()
    e = re.sub(r"\$clog2\s*\(([^)]*)\)", lambda m: str(max(1, (int(_ev(m.group(1), params)) - 1).bit_length())), e)
    for k, v in sorted(params.items(), key=lambda kv: -len(kv[0])):
        e = re.sub(rf"\b{re.escape(k)}\b", str(v), e)
    if not re.fullmatch(r"[\d\s+\-*/()%]+", e):
        raise ValueError(expr)
    return int(eval(e, {"__builtins__": {}}, {}))


def parse_modules(src: str):
    s = _strip(src)
    out = []
    for m in re.finditer(r"\bmodule\s+(\w+)\s*(#\s*\((.*?)\))?\s*\((.*?)\)\s*;", s, re.S):
        name, _, ptxt, ports = m.groups()
        params = {}
        for pm in re.finditer(r"\b(\w+)\s*=\s*([^,\)]+)", ptxt or ""):
            try:
                params[pm.group(1)] = _ev(pm.group(2), params)
            except Exception:
                pass
        plist, cur = [], (None, 1)
        for tok in re.split(r",", ports):
            t = tok.strip()
            mm = re.match(r"(?:(input|output|inout)\b)?\s*(?:(?:logic|reg|wire|signed)\s+)*(?:\[([^\]]*)\]\s*)?(\w+)\s*$", re.sub(r"\s+", " ", t))
            if not mm:
                continue
            d, rng, pn = mm.groups()
            if d:
                w = 1
                if rng:
                    hi, lo = rng.split(":")
                    try:
                        w = _ev(hi, params) - _ev(lo, params) + 1
                    except Exception:
                        w = None
                cur = (d, w)
            plist.append({"dir": cur[0], "w": cur[1], "name": pn})
        out.append({"name": name, "params": params, "ports": plist})
    return [m for m in out if not re.search(r"tb|test|bench|golden", m["name"], re.I)]


def _role(pn: str, table: dict):
    for r, pat in table.items():
        if re.fullmatch(pat, pn, re.I):
            return r
    return None


def _rst_low(name: str) -> bool:
    return bool(re.search(r"n$|n_|_ni$|resetn|rstn", name, re.I))


def _build(tb: str, mod: dict, conn: dict[str, str], seeds, extra_defs: dict) -> tuple:
    for k, v in extra_defs.items():
        tb = tb.replace(f"@{k}@", str(v))
    return tb


def _run_tb(files: dict, tb: str, seeds) -> tuple[list[dict], str]:
    runs = []
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        for k, v in files.items():
            (d / k).write_text(v, encoding="utf-8")
        (d / "golden_tb.sv").write_text(tb, encoding="utf-8")
        srcs = [k for k in files if k.endswith(".sv")] + ["golden_tb.sv"]
        for sd in seeds:
            rc, log = sh(["iverilog", "-g2012", "-s", "gtb", f"-Pgtb.SEED={sd}", "-o", "g.vvp", *srcs], d, 60)
            if rc != 0:
                return [], "golden testbench 編譯失敗（DUT 的埠或語法與 harness 不相容）：" + log[-300:]
            rc, log = sh(["vvp", "g.vvp"], d, 120)
            runs.append({m.group(1): int(m.group(2)) for m in GRE.finditer(log)})
    return runs, ""


def _finish(kind, info, runs, err, zero_keys, extra_errs=()):
    if err:
        return {"applicable": True, "kind": kind, "ok": False, "info": info, "errors": [err], "runs": []}
    errs = list(extra_errs)
    for i, r in enumerate(runs, 1):
        if not r or "timeout" in r or "golden_done" not in r:
            errs.append(f"seed {i}：golden 模擬未正常結束（可能 timeout/卡死）")
            continue
        for k in zero_keys:
            if r.get(k, 1):
                errs.append(f"seed {i}：{k} = {r.get(k)}")
    return {"applicable": True, "kind": kind, "ok": not errs, "info": info, "errors": errs, "runs": runs}


# ---------------------------------------------------------------------- UART TX
UART_ROLES = {"clk": r"clk|clock|clk_i", "rst": ALIAS["rst"], "data": r"data|din|tx_data|data_in|wdata|d|tx_din|data_i",
              "valid": r"valid|start|send|tx_valid|tx_start|en|wr|go|data_valid|wr_en|tx_en", "ready": r"ready|tx_ready|idle|tx_idle|busy|tx_busy",
              "tx": r"tx|txd|tx_o|uart_tx|serial_out|dout|tx_out|txd_o"}
CPB_NAMES = {"CPB", "CLKS_PER_BIT", "CLK_PER_BIT", "CLKS", "BAUD_DIV", "CLK_DIV", "DIV", "CLKS_PER_BAUD", "BIT_CYCLES", "CLOCKS_PER_BIT"}

UART_TB = r"""
module gtb;
  parameter SEED = 1;
  localparam CPB = @CPB@;
  localparam RSTV = @RSTV@;
  reg clk = 0; reg rst = ~RSTV; reg [7:0] dd = 0; reg vv = 0;
  wire rdy_w, tx_w;
  @DUT@ dut(@CONN@);
  always #5 clk = ~clk;
  wire rdy = @RDYEXPR@;
  integer seed, ferr, berr, ierr, rerr, tmo, frames, sd, t, i, j, nxt, gap, start_dly;
  reg [9:0] exp;
  reg [7:0] b;
  reg ok;
  task negs; begin @(negedge clk); end endtask
  task wait_rdy(input integer lim);
    integer w;
    begin
      w = 0;
      while (!rdy && w < lim) begin negs; w = w + 1; end
      if (!rdy) tmo = tmo + 1;
    end
  endtask
  // 送一個 byte 並逐週期檢查整個 frame
  task send(input [7:0] byte_v, input integer garbage);
    begin
      wait_rdy(40 * CPB + 100);
      dd = byte_v; vv = 1;
      @(posedge clk); negs; vv = 0; dd = $random(seed);
      // 此刻已是 handshake 之後第一個 negedge
      exp = {1'b1, byte_v, 1'b0};
      start_dly = 0;
      while (tx_w !== 1'b0 && start_dly < 3) begin negs; start_dly = start_dly + 1; end
      if (tx_w !== 1'b0) begin ferr = ferr + 1; end
      else begin
        for (i = 0; i < 10; i = i + 1)
          for (j = 0; j < CPB; j = j + 1) begin
            if (tx_w !== exp[i]) berr = berr + 1;
            // 忙碌期間硬塞 valid（ready 為 0 時才塞）：不得影響目前 frame
            if (garbage && !(i == 9 && j == CPB - 1) && !rdy) begin vv = 1; dd = $random(seed); end
            else vv = 0;
            if (!(i == 9 && j == CPB - 1)) negs;
          end
        vv = 0;
        frames = frames + 1;
      end
    end
  endtask
  task do_reset;
    begin
      vv = 0; rst = RSTV; negs; negs; rst = ~RSTV; negs;
      if (tx_w !== 1'b1 || !rdy) rerr = rerr + 1;
    end
  endtask
  initial begin
    seed = SEED; ferr = 0; berr = 0; ierr = 0; rerr = 0; tmo = 0; frames = 0; start_dly = 0;
    negs; do_reset;
    for (i = 0; i < 5; i = i + 1) begin negs; if (tx_w !== 1'b1) ierr = ierr + 1; end
    send(8'h55, 0); send(8'hAA, 0); send(8'h00, 0); send(8'hFF, 0); send(8'h01, 0); send(8'h80, 0);
    for (nxt = 0; nxt < 60; nxt = nxt + 1) begin
      b = $random(seed);
      send(b, nxt % 2);
      gap = ($random(seed) & 7);
      for (t = 0; t < gap; t = t + 1) begin negs; if (rdy && tx_w !== 1'b1) ierr = ierr + 1; end
    end
    // 空閒期間 tx 必須維持 1
    wait_rdy(40 * CPB + 100);
    for (i = 0; i < 20; i = i + 1) begin negs; if (tx_w !== 1'b1) ierr = ierr + 1; end
    // 中途 reset：傳到一半 reset，之後必須回到 idle 並能正常再傳
    wait_rdy(40 * CPB + 100);
    dd = 8'h3C; vv = 1; @(posedge clk); negs; vv = 0;
    for (i = 0; i < 3 * CPB + 1; i = i + 1) negs;
    do_reset;
    send(8'hA5, 0); send(8'h5A, 0);
    $display("GOLDEN uart_frames = %0d", frames);
    $display("GOLDEN uart_frame_errors = %0d", ferr);
    $display("GOLDEN uart_bit_errors = %0d", berr);
    $display("GOLDEN uart_idle_errors = %0d", ierr);
    $display("GOLDEN uart_reset_errors = %0d", rerr);
    $display("GOLDEN uart_timeouts = %0d", tmo);
    $display("GOLDEN uart_start_delay = %0d", start_dly);
    $display("GOLDEN golden_done = 1");
    $finish;
  end
  initial begin #200000000; $display("GOLDEN timeout = 1"); $finish; end
endmodule
"""


def detect_uart(src: str):
    for m in parse_modules(src):
        roles = {}
        extra = []
        for p in m["ports"]:
            r = _role(p["name"], UART_ROLES)
            if r and r not in roles and not (r == "data" and p["w"] != 8) and not (r in ("valid", "ready", "tx", "clk") and p["w"] != 1):
                roles[r] = p
            elif p["dir"] == "input":
                extra.append(p["name"])
        if not {"clk", "data", "valid", "ready", "tx"} <= set(roles):
            continue
        if extra:
            return None, f"UART DUT 有 harness 不認得的輸入埠：{', '.join(extra)}"
        cpb = next((v for k, v in m["params"].items() if k.upper() in CPB_NAMES), None)
        if not cpb or not 2 <= cpb <= 1024:
            return None, "讀不到 UART 每位元週期數（CPB/CLKS_PER_BIT）的預設值"
        return {"module": m["name"], "roles": roles, "cpb": cpb}, ""
    return None, ""


def check_uart(files: dict, seeds=(1, 2, 3)) -> dict | None:
    src = "\n".join(v for k, v in files.items() if k.endswith(".sv"))
    info, why = detect_uart(src)
    if not info:
        return {"applicable": False, "ok": True, "why": why} if why else None
    r = info["roles"]
    rst = r.get("rst")
    low = bool(rst and _rst_low(rst["name"]))
    conn = [f".{r['clk']['name']}(clk)", f".{r['data']['name']}(dd)", f".{r['valid']['name']}(vv)", f".{r['ready']['name']}(rdy_w)", f".{r['tx']['name']}(tx_w)"]
    if rst:
        conn.append(f".{rst['name']}(rst)")
    inv = re.fullmatch(r"busy|tx_busy", r["ready"]["name"], re.I) is not None
    tb = (UART_TB.replace("@CPB@", str(info["cpb"])).replace("@RSTV@", "0" if low else "1").replace("@DUT@", info["module"])
          .replace("@CONN@", ", ".join(conn)).replace("@RDYEXPR@", "~rdy_w" if inv else "rdy_w"))
    runs, err = _run_tb(files, tb, seeds)
    res = _finish("uart_tx", info, runs, err, ("uart_frame_errors", "uart_bit_errors", "uart_idle_errors", "uart_reset_errors", "uart_timeouts"))
    res["mode"] = f"UART TX 8N1，每位元 {info['cpb']} 週期，LSB first；start 延遲 {(runs[0] or {}).get('uart_start_delay', '?') if runs else '?'} 週期"
    return res


# ---------------------------------------------------------------------- 計數器
CNT_ROLES = {"clk": r"clk|clock|clk_i", "rst": ALIAS["rst"], "en": r"en|enable|cnt_en|count_en|ce|inc|en_i", "q": r"count|cnt|q|out|count_o|cnt_o|value|counter|q_o"}
CNT_BAD_PARAMS = {"MOD", "MAX", "LIMIT", "MODULUS", "TOP", "MAX_COUNT", "MAX_VAL", "TERMINAL"}

CNT_TB = r"""
module gtb;
  parameter SEED = 1;
  localparam W = @W@;
  localparam RSTV = @RSTV@;
  reg clk = 0; reg rst = ~RSTV; reg en = 1;
  wire [W-1:0] q;
  @DUT@ dut(@CONN@);
  always #5 clk = ~clk;
  integer seed, errs, rerr, n, wraps, ph, pe;
  reg [W-1:0] m;
  reg [W:0] nx;
  task step(input e);
    begin
      en = e; @(posedge clk); @(negedge clk);
      if (e) begin nx = m + 1; m = nx[W-1:0]; if (m == 0) wraps = wraps + 1; end
      if (q !== m) errs = errs + 1;
    end
  endtask
  task do_reset;
    begin en = 1; rst = RSTV; @(posedge clk); @(negedge clk); rst = ~RSTV; m = 0; if (q !== 0) rerr = rerr + 1; end
  endtask
  initial begin
    seed = SEED; errs = 0; rerr = 0; wraps = 0; m = 0;
    @(negedge clk); do_reset;
    for (n = 0; n < ((W <= 8) ? 3 * (1 << W) + 7 : 6000); n = n + 1) step(@ENEXPR@);
    for (ph = 0; ph < 4; ph = ph + 1) begin
      case (ph) 0: pe = 20; 1: pe = 90; 2: pe = 50; default: pe = 100; endcase
      for (n = 0; n < 1500; n = n + 1) step(@RNDEN@);
    end
    do_reset;
    for (n = 0; n < 5; n = n + 1) step(@ENEXPR@);
    // reset 優先於 enable：reset 期間 en=1 也必須清零
    rst = RSTV; en = 1; @(posedge clk); @(negedge clk); if (q !== 0) rerr = rerr + 1; rst = ~RSTV; m = 0;
    $display("GOLDEN cnt_errors = %0d", errs);
    $display("GOLDEN cnt_reset_errors = %0d", rerr);
    $display("GOLDEN cnt_wraps = %0d", wraps);
    $display("GOLDEN golden_done = 1");
    $finish;
  end
  initial begin #100000000; $display("GOLDEN timeout = 1"); $finish; end
endmodule
"""


def detect_counter(src: str):
    for m in parse_modules(src):
        roles, extra = {}, []
        for p in m["ports"]:
            r = _role(p["name"], CNT_ROLES)
            if r and r not in roles and not (r == "q" and p["dir"] != "output") and not (r != "q" and p["w"] != 1):
                roles[r] = p
            elif p["dir"] == "input":
                extra.append(p["name"])
        if not {"clk", "q"} <= set(roles) or re.search(r"fifo|uart|arb", m["name"], re.I):
            continue
        if extra:
            return None, f"計數器 DUT 有 harness 不認得的輸入埠：{', '.join(extra)}（load/up_down 等需另外驗收）"
        if any(k.upper() in CNT_BAD_PARAMS for k in m["params"]):
            return None, "計數器含模數/上限參數，harness 無法得知規格上限"
        w = roles["q"]["w"]
        if not w or w < 2 or w > 24:
            return None, "讀不到計數器位寬"
        return {"module": m["name"], "roles": roles, "W": w}, ""
    return None, ""


def check_counter(files: dict, seeds=(1, 2, 3)) -> dict | None:
    src = "\n".join(v for k, v in files.items() if k.endswith(".sv"))
    info, why = detect_counter(src)
    if not info:
        return {"applicable": False, "ok": True, "why": why} if why else None
    r = info["roles"]
    rst = r.get("rst")
    low = bool(rst and _rst_low(rst["name"]))
    conn = [f".{r['clk']['name']}(clk)", f".{r['q']['name']}(q)"]
    if rst:
        conn.append(f".{rst['name']}(rst)")
    if "en" in r:
        conn.append(f".{r['en']['name']}(en)")
    has_en = "en" in r
    tb = (CNT_TB.replace("@W@", str(info["W"])).replace("@RSTV@", "0" if low else "1").replace("@DUT@", info["module"]).replace("@CONN@", ", ".join(conn))
          .replace("@ENEXPR@", "1").replace("@RNDEN@", "(((($random(seed) & 32'h7fffffff) % 100) < pe))" if has_en else "1"))
    runs, err = _run_tb(files, tb, seeds)
    res = _finish("counter", info, runs, err, ("cnt_errors", "cnt_reset_errors"))
    if res["ok"] and runs and runs[0].get("cnt_wraps", 0) < 1 and info["W"] <= 8:
        res["ok"] = False
        res["errors"].append("計數器沒有回繞（wrap）過")
    res["mode"] = f"{info['W']} 位元上數計數器（{'有' if has_en else '無'} enable），逐週期比對"
    return res


# ---------------------------------------------------------------------- arbiter
ARB_ROLES = {"clk": r"clk|clock|clk_i", "rst": ALIAS["rst"], "req": r"req|request|requests|req_i|reqs|r", "grant": r"grant|gnt|grants|grant_o|gnts|g"}
FAIR_RE = re.compile(r"round|robin|輪詢|公平|fair|rr\b", re.I)

ARB_TB = r"""
module gtb;
  parameter SEED = 1;
  localparam N = @N@;
  localparam RSTV = @RSTV@;
  localparam FAIR = @FAIR@;
  reg clk = 0; reg rst = ~RSTV; reg [N-1:0] rq = 0, rq1 = 0;
  wire [N-1:0] gt;
  @DUT@ dut(@CONN@);
  always #5 clk = ~clk;
  integer seed, e_onehot, e_sub, e_idle, e_live, e_starve, e_rst, n, k, ph, hold, cnt;
  integer wait_c [0:N-1];
  integer seen [0:N-1];
  reg [N-1:0] stable_hist [0:3];
  reg [N-1:0] prev;
  integer pr;
  task step(input [N-1:0] r);
    integer i, ones;
    begin
      rq1 = rq; rq = r;
      @(posedge clk); @(negedge clk);
      ones = 0;
      for (i = 0; i < N; i = i + 1) if (gt[i] === 1'b1) ones = ones + 1;
      if (^gt === 1'bx || ones > 1) e_onehot = e_onehot + 1;
      if ((gt & ~(rq | rq1)) !== 0) e_sub = e_sub + 1;
      if (r == 0 && rq1 == 0 && gt !== 0) e_idle = e_idle + 1;
      // 持續請求 4 個週期後必須有人被授權（work-conserving）
      stable_hist[3] = stable_hist[2]; stable_hist[2] = stable_hist[1]; stable_hist[1] = stable_hist[0]; stable_hist[0] = r;
      cnt = (stable_hist[0] == stable_hist[1] && stable_hist[1] == stable_hist[2] && stable_hist[2] == stable_hist[3]) ? cnt + 1 : 0;
      if (cnt >= 1 && r != 0 && gt == 0) e_live = e_live + 1;
      for (i = 0; i < N; i = i + 1) begin
        if (r[i] && gt[i] !== 1'b1) wait_c[i] = wait_c[i] + 1; else wait_c[i] = 0;
        if (FAIR && wait_c[i] > 4 * N + 8) begin e_starve = e_starve + 1; wait_c[i] = 0; end
      end
    end
  endtask
  initial begin
    seed = SEED; e_onehot = 0; e_sub = 0; e_idle = 0; e_live = 0; e_starve = 0; e_rst = 0; cnt = 0;
    for (k = 0; k < N; k = k + 1) begin wait_c[k] = 0; seen[k] = 0; end
    for (k = 0; k < 4; k = k + 1) stable_hist[k] = 0;
    @(negedge clk); rst = RSTV; @(negedge clk); @(negedge clk); rst = ~RSTV; @(negedge clk);
    if (gt !== 0) e_rst = e_rst + 1;
    for (n = 0; n < 6; n = n + 1) step(0);
    for (n = 0; n < 40 * N; n = n + 1) step({N{1'b1}});       // 全部同時請求（持續競爭）
    for (n = 0; n < 8; n = n + 1) step(0);
    for (k = 0; k < N; k = k + 1) begin
      for (n = 0; n < 12; n = n + 1) step(1 << k);             // 單一請求者
      for (n = 0; n < 4; n = n + 1) step(0);
    end
    for (ph = 0; ph < 6; ph = ph + 1)
      for (hold = 0; hold < 400; hold = hold + 1) begin
        if (ph < 3) step($random(seed));                       // 每週期隨機（含快速變化）
        else if (hold % 8 == 0) begin pr = $random(seed); step(pr); end   // 持續幾週期再變
        else step(pr);
      end
    // 中途 reset：必須清掉授權
    for (n = 0; n < 5; n = n + 1) step({N{1'b1}});
    rq = 0; rq1 = 0; rst = RSTV; @(negedge clk); @(negedge clk); rst = ~RSTV; @(negedge clk);
    if (gt !== 0) e_rst = e_rst + 1;
    for (n = 0; n < 10 * N; n = n + 1) step({N{1'b1}});
    $display("GOLDEN arb_onehot_errors = %0d", e_onehot);
    $display("GOLDEN arb_grant_without_req = %0d", e_sub);
    $display("GOLDEN arb_grant_when_idle = %0d", e_idle);
    $display("GOLDEN arb_not_work_conserving = %0d", e_live);
    $display("GOLDEN arb_starvation = %0d", e_starve);
    $display("GOLDEN arb_reset_errors = %0d", e_rst);
    $display("GOLDEN golden_done = 1");
    $finish;
  end
  initial begin #100000000; $display("GOLDEN timeout = 1"); $finish; end
endmodule
"""


def detect_arbiter(src: str):
    for m in parse_modules(src):
        roles, extra = {}, []
        for p in m["ports"]:
            r = _role(p["name"], ARB_ROLES)
            if r and r not in roles and (r in ("clk", "rst") and p["w"] == 1 or r in ("req", "grant") and (p["w"] or 0) >= 2):
                roles[r] = p
            elif p["dir"] == "input":
                extra.append(p["name"])
        if not {"clk", "req", "grant"} <= set(roles):
            continue
        if extra:
            return None, f"arbiter DUT 有 harness 不認得的輸入埠：{', '.join(extra)}（優先權/遮罩等需另外驗收）"
        if roles["req"]["w"] != roles["grant"]["w"] or roles["req"]["w"] > 16:
            return None, "req/grant 位寬不一致或過大"
        return {"module": m["name"], "roles": roles, "N": roles["req"]["w"]}, ""
    return None, ""


def check_arbiter(files: dict, text: str = "", seeds=(1, 2, 3)) -> dict | None:
    src = "\n".join(v for k, v in files.items() if k.endswith(".sv"))
    info, why = detect_arbiter(src)
    if not info:
        return {"applicable": False, "ok": True, "why": why} if why else None
    r = info["roles"]
    rst = r.get("rst")
    low = bool(rst and _rst_low(rst["name"]))
    fair = bool(FAIR_RE.search(text or "") or FAIR_RE.search(info["module"]))
    conn = [f".{r['clk']['name']}(clk)", f".{r['req']['name']}(rq)", f".{r['grant']['name']}(gt)"]
    if rst:
        conn.append(f".{rst['name']}(rst)")
    tb = (ARB_TB.replace("@N@", str(info["N"])).replace("@RSTV@", "0" if low else "1").replace("@DUT@", info["module"])
          .replace("@CONN@", ", ".join(conn)).replace("@FAIR@", "1" if fair else "0"))
    runs, err = _run_tb(files, tb, seeds)
    keys = ["arb_onehot_errors", "arb_grant_without_req", "arb_grant_when_idle", "arb_not_work_conserving", "arb_reset_errors"] + (["arb_starvation"] if fair else [])
    res = _finish("arbiter", info, runs, err, keys)
    res["mode"] = f"{info['N']} 埠 arbiter；檢查 one-hot、無請求不授權、持續請求必有授權、reset" + ("、公平性（題目要求 round-robin：持續請求者不得餓死）" if fair else "（未要求公平性，不檢查）")
    return res


# ====================================================================== 入口
def check(files: dict, seeds=(1, 2, 3), text: str = "") -> dict:
    """依解答檔的埠特徵挑適用的 golden testbench；都不適用 → applicable=False。"""
    r = check_fifo(files, seeds)
    if r["applicable"]:
        r["kind"] = "fifo"
        return r
    why = [r.get("why", "")]
    for fn in (check_uart, check_arbiter, check_counter):
        x = fn(files, seeds=seeds) if fn is not check_arbiter else fn(files, text, seeds)
        if x is not None:
            if x["applicable"]:
                return x
            why.append(x.get("why", ""))
    return {"applicable": False, "ok": True, "why": next((w for w in why if w and "找不到像 FIFO" not in w), "") or "目前 golden 涵蓋 FIFO、UART TX、計數器、arbiter；此題不屬於這些類型"}
