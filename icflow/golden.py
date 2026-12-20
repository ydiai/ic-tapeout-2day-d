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


def check(files: dict, seeds=(1, 2, 3)) -> dict:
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
