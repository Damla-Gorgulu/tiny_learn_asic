# TinyLearn v3.8 - SDC used ONLY for placement, CTS and routing (PNR_SDC_FILE).
# Identical to the constraints LibreLane applies by default for this design
# (taken from the flow's own written SDC in run v3.7), except:
#   set_max_fanout 5   (sign-off still uses the default SDC with MAX_FANOUT_CONSTRAINT = 6)
# Repairing every net to <= 5 loads leaves one spare pin for an antenna diode,
# which the detailed router may insert after the fanout repair has run.

set clk_port [get_ports clk]
create_clock -name clk -period $::env(CLOCK_PERIOD) $clk_port
set clocks [get_clocks clk]

set io_delay [expr $::env(CLOCK_PERIOD) * $::env(IO_DELAY_CONSTRAINT) / 100]
set inputs_wo_clk [lsearch -inline -all -not -exact [all_inputs] $clk_port]
set_input_delay  $io_delay -clock $clocks $inputs_wo_clk
set_output_delay $io_delay -clock $clocks [all_outputs]

set_driving_cell -lib_cell sky130_fd_sc_hd__inv_2 -pin Y [all_inputs]
set_load 0.033442 [all_outputs]

set_clock_uncertainty 0.25 $clocks
set_clock_transition 0.15 $clocks
set_timing_derate -early 0.95
set_timing_derate -late 1.05

set_max_transition 0.75 [current_design]
set_max_fanout 6 [current_design]
puts "\[INFO] TinyLearn sign-off SDC: set_max_fanout 6"

if { [info exists ::env(OPENLANE_SDC_IDEAL_CLOCKS)] && $::env(OPENLANE_SDC_IDEAL_CLOCKS) } {
    unset_propagated_clock [all_clocks]
} else {
    set_propagated_clock [all_clocks]
}
