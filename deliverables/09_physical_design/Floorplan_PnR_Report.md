# Floorplan / P&R Report（OpenLane 2 Classic flow，sky130A）

- 設計：sar_ctrl，clock 20 ns，FP_CORE_UTIL=35
- run：`runs/day2`

## 關鍵 metrics（節錄自 final/metrics.json；完整檔已附）
| key | value |
|---|---|
| `antenna__violating__nets` | 0 |
| `antenna__violating__pins` | 0 |
| `antenna_diodes_count` | 0 |
| `design__core__area` | 3002.88 |
| `design__die__area` | 5132.97 |
| `design__instance__count` | 169 |
| `design__instance__count__class:clock_buffer` | 4 |
| `design__instance__count__class:fill_cell` | 236 |
| `design__instance__count__class:inverter` | 3 |
| `design__instance__count__class:multi_input_combinational_cell` | 46 |
| `design__instance__count__class:sequential_cell` | 23 |
| `design__instance__count__class:tap_cell` | 44 |
| `design__instance__count__class:timing_repair_buffer` | 49 |
| `design__instance__count__hold_buffer` | 21 |
| `design__instance__count__macros` | 0 |
| `design__instance__count__setup_buffer` | 0 |
| `design__instance__count__stdcell` | 169 |
| `design__instance__utilization` | 0.49875 |
| `design__instance__utilization__stdcell` | 0.49875 |
| `design__lvs_device_difference__count` | 0 |
| `design__lvs_error__count` | 0 |
| `design__lvs_net_difference__count` | 0 |
| `design__lvs_property_fail__count` | 0 |
| `design__lvs_unmatched_device__count` | 0 |
| `design__lvs_unmatched_net__count` | 0 |
| `design__lvs_unmatched_pin__count` | 0 |
| `design__max_cap_violation__count` | 0 |
| `design__max_cap_violation__count__corner:max_ff_n40C_1v95` | 0 |
| `design__max_cap_violation__count__corner:max_ss_100C_1v60` | 0 |
| `design__max_cap_violation__count__corner:max_tt_025C_1v80` | 0 |
| `design__max_cap_violation__count__corner:min_ff_n40C_1v95` | 0 |
| `design__max_cap_violation__count__corner:min_ss_100C_1v60` | 0 |
| `design__max_cap_violation__count__corner:min_tt_025C_1v80` | 0 |
| `design__max_cap_violation__count__corner:nom_ff_n40C_1v95` | 0 |
| `design__max_cap_violation__count__corner:nom_ss_100C_1v60` | 0 |
| `design__max_cap_violation__count__corner:nom_tt_025C_1v80` | 0 |
| `design__max_fanout_violation__count` | 2 |
| `design__max_fanout_violation__count__corner:max_ff_n40C_1v95` | 2 |
| `design__max_fanout_violation__count__corner:max_ss_100C_1v60` | 2 |
| `design__max_fanout_violation__count__corner:max_tt_025C_1v80` | 2 |
| `design__max_fanout_violation__count__corner:min_ff_n40C_1v95` | 2 |
| `design__max_fanout_violation__count__corner:min_ss_100C_1v60` | 2 |
| `design__max_fanout_violation__count__corner:min_tt_025C_1v80` | 2 |
| `design__max_fanout_violation__count__corner:nom_ff_n40C_1v95` | 2 |
| `design__max_fanout_violation__count__corner:nom_ss_100C_1v60` | 2 |
| `design__max_fanout_violation__count__corner:nom_tt_025C_1v80` | 2 |
| `design__max_slew_violation__count` | 0 |
| `design__max_slew_violation__count__corner:max_ff_n40C_1v95` | 0 |
| `design__max_slew_violation__count__corner:max_ss_100C_1v60` | 0 |
| `design__max_slew_violation__count__corner:max_tt_025C_1v80` | 0 |
| `design__max_slew_violation__count__corner:min_ff_n40C_1v95` | 0 |
| `design__max_slew_violation__count__corner:min_ss_100C_1v60` | 0 |
| `design__max_slew_violation__count__corner:min_tt_025C_1v80` | 0 |
| `design__max_slew_violation__count__corner:nom_ff_n40C_1v95` | 0 |
| `design__max_slew_violation__count__corner:nom_ss_100C_1v60` | 0 |
| `design__max_slew_violation__count__corner:nom_tt_025C_1v80` | 0 |
| `design__xor_difference__count` | 0 |
| `ir__drop__avg` | 4.38e-05 |
| `ir__drop__worst` | 0.000136 |
| `ir__voltage__worst` | 1.8 |
| `klayout__drc_error__count` | 0 |
| `magic__drc_error__count` | 0 |
| `power__total` | 0.0002540538553148508 |
| `route__antenna_violation__count` | 0 |
| `route__drc_errors` | 0 |
| `route__drc_errors__iter:1` | 14 |
| `route__drc_errors__iter:2` | 1 |
| `route__drc_errors__iter:3` | 1 |
| `route__drc_errors__iter:4` | 0 |
| `route__wirelength` | 2289 |
| `route__wirelength__estimated` | 2042.75 |
| `route__wirelength__iter:1` | 2274 |
| `route__wirelength__iter:2` | 2293 |
| `route__wirelength__iter:3` | 2293 |
| `route__wirelength__iter:4` | 2289 |
| `route__wirelength__max` | 163.52 |
| `timing__hold__ws` | 0.11332646253291395 |
| `timing__hold__ws__corner:max_ff_n40C_1v95` | 0.1203880640363336 |
| `timing__hold__ws__corner:max_ss_100C_1v60` | 0.9177476816044589 |
| `timing__hold__ws__corner:max_tt_025C_1v80` | 0.33347553440309247 |
| `timing__hold__ws__corner:min_ff_n40C_1v95` | 0.11332646253291395 |
| `timing__hold__ws__corner:min_ss_100C_1v60` | 0.9003560929429892 |
| `timing__hold__ws__corner:min_tt_025C_1v80` | 0.3230702463662677 |
| `timing__hold__ws__corner:nom_ff_n40C_1v95` | 0.11659817885671228 |
| `timing__hold__ws__corner:nom_ss_100C_1v60` | 0.9085785159182116 |
| `timing__hold__ws__corner:nom_tt_025C_1v80` | 0.32795295185551027 |
| `timing__setup__ws` | 13.851993721910663 |
| `timing__setup__ws__corner:max_ff_n40C_1v95` | 15.136086590292942 |
| `timing__setup__ws__corner:max_ss_100C_1v60` | 13.851993721910663 |
| `timing__setup__ws__corner:max_tt_025C_1v80` | 14.838335424808534 |
| `timing__setup__ws__corner:min_ff_n40C_1v95` | 15.150196193067345 |
| `timing__setup__ws__corner:min_ss_100C_1v60` | 13.87095455535067 |
| `timing__setup__ws__corner:min_tt_025C_1v80` | 14.85668785601384 |
| `timing__setup__ws__corner:nom_ff_n40C_1v95` | 15.144357307971102 |
| `timing__setup__ws__corner:nom_ss_100C_1v60` | 13.861681084208309 |
| `timing__setup__ws__corner:nom_tt_025C_1v80` | 14.849299099531386 |

## 附帶的原始報告
- `floorplan_0_config.json`
- `floorplan_1_openroad-floorplan.log`
- `floorplan_2_openroad-floorplan.process_stats.json`
- `floorplan_3_or_metrics_out.json`
- `floorplan_4_runtime.txt`
- `floorplan_5_state_in.json`
- `pnr_0_config.json`
- `pnr_1_runtime.txt`
- `pnr_2_state_in.json`
- `pnr_3_state_out.json`
- `pnr_4_config.json`
- `pnr_5_runtime.txt`
- `pnr_6_state_in.json`
- `pnr_7_state_out.json`
- `pnr_8_config.json`
- `pnr_9_openroad-globalplacementskipio.log`
