###############################################################################
# Created by write_sdc
###############################################################################
current_design sar_ctrl
###############################################################################
# Timing Constraints
###############################################################################
create_clock -name clk -period 20.0000 [get_ports {clk}]
set_clock_transition 0.1500 [get_clocks {clk}]
set_clock_uncertainty 0.2500 clk
set_propagated_clock [get_clocks {clk}]
set_input_delay 4.0000 -clock [get_clocks {clk}] -add_delay [get_ports {cmp}]
set_input_delay 4.0000 -clock [get_clocks {clk}] -add_delay [get_ports {rst_n}]
set_input_delay 4.0000 -clock [get_clocks {clk}] -add_delay [get_ports {start}]
set_output_delay 4.0000 -clock [get_clocks {clk}] -add_delay [get_ports {busy}]
set_output_delay 4.0000 -clock [get_clocks {clk}] -add_delay [get_ports {dac[0]}]
set_output_delay 4.0000 -clock [get_clocks {clk}] -add_delay [get_ports {dac[1]}]
set_output_delay 4.0000 -clock [get_clocks {clk}] -add_delay [get_ports {dac[2]}]
set_output_delay 4.0000 -clock [get_clocks {clk}] -add_delay [get_ports {dac[3]}]
set_output_delay 4.0000 -clock [get_clocks {clk}] -add_delay [get_ports {dac[4]}]
set_output_delay 4.0000 -clock [get_clocks {clk}] -add_delay [get_ports {dac[5]}]
set_output_delay 4.0000 -clock [get_clocks {clk}] -add_delay [get_ports {dac[6]}]
set_output_delay 4.0000 -clock [get_clocks {clk}] -add_delay [get_ports {dac[7]}]
set_output_delay 4.0000 -clock [get_clocks {clk}] -add_delay [get_ports {done}]
set_output_delay 4.0000 -clock [get_clocks {clk}] -add_delay [get_ports {result[0]}]
set_output_delay 4.0000 -clock [get_clocks {clk}] -add_delay [get_ports {result[1]}]
set_output_delay 4.0000 -clock [get_clocks {clk}] -add_delay [get_ports {result[2]}]
set_output_delay 4.0000 -clock [get_clocks {clk}] -add_delay [get_ports {result[3]}]
set_output_delay 4.0000 -clock [get_clocks {clk}] -add_delay [get_ports {result[4]}]
set_output_delay 4.0000 -clock [get_clocks {clk}] -add_delay [get_ports {result[5]}]
set_output_delay 4.0000 -clock [get_clocks {clk}] -add_delay [get_ports {result[6]}]
set_output_delay 4.0000 -clock [get_clocks {clk}] -add_delay [get_ports {result[7]}]
###############################################################################
# Environment
###############################################################################
set_load -pin_load 0.0334 [get_ports {busy}]
set_load -pin_load 0.0334 [get_ports {done}]
set_load -pin_load 0.0334 [get_ports {dac[7]}]
set_load -pin_load 0.0334 [get_ports {dac[6]}]
set_load -pin_load 0.0334 [get_ports {dac[5]}]
set_load -pin_load 0.0334 [get_ports {dac[4]}]
set_load -pin_load 0.0334 [get_ports {dac[3]}]
set_load -pin_load 0.0334 [get_ports {dac[2]}]
set_load -pin_load 0.0334 [get_ports {dac[1]}]
set_load -pin_load 0.0334 [get_ports {dac[0]}]
set_load -pin_load 0.0334 [get_ports {result[7]}]
set_load -pin_load 0.0334 [get_ports {result[6]}]
set_load -pin_load 0.0334 [get_ports {result[5]}]
set_load -pin_load 0.0334 [get_ports {result[4]}]
set_load -pin_load 0.0334 [get_ports {result[3]}]
set_load -pin_load 0.0334 [get_ports {result[2]}]
set_load -pin_load 0.0334 [get_ports {result[1]}]
set_load -pin_load 0.0334 [get_ports {result[0]}]
set_driving_cell -lib_cell sky130_fd_sc_hd__inv_2 -pin {Y} -input_transition_rise 0.0000 -input_transition_fall 0.0000 [get_ports {clk}]
set_driving_cell -lib_cell sky130_fd_sc_hd__inv_2 -pin {Y} -input_transition_rise 0.0000 -input_transition_fall 0.0000 [get_ports {cmp}]
set_driving_cell -lib_cell sky130_fd_sc_hd__inv_2 -pin {Y} -input_transition_rise 0.0000 -input_transition_fall 0.0000 [get_ports {rst_n}]
set_driving_cell -lib_cell sky130_fd_sc_hd__inv_2 -pin {Y} -input_transition_rise 0.0000 -input_transition_fall 0.0000 [get_ports {start}]
###############################################################################
# Design Rules
###############################################################################
set_max_transition 0.7500 [current_design]
set_max_capacitance 0.2000 [current_design]
set_max_fanout 10.0000 [current_design]
