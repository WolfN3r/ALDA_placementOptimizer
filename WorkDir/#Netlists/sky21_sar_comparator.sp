* ============================================================
* Circuit : sar_comparator
* Source  : JKU SKY130 SAR-ADC, M. Moser 2023, github.com/w32agobot/SKY130_SAR-ADC (adc_comp_circuit, adc_nor_latch)
* File    : /foss/designs/09_hierarchical_tests/sar_comparator.spice
* ============================================================
* Stats:
*   Subcircuits  : 5
*   Devices (M)  : 37
*   Device types : sky130_fd_pr__nfet_01v8 sky130_fd_pr__pfet_01v8
*   Passives     : 0 resistors, 0 capacitors
* Note: comp_core (13), 2 x comp_buffer (4), nor_latch (2 x nor2, 12); clock inverter (not in
*       the source) and the two MOS caps of adc_noise_decoup_cell2 (nf 1 -> 4, its shorted
*       MIM cap dropped) at top level. Other sizes as in the source.
*       PDK sky130 (prefix 'sky' -> 012 generator, --pdk sky130). Sizes are estimates, not
*       simulated: W per copy, nf fingers per copy, M copies. Schematic: same name, .png.
* ============================================================

* --- DEVICE PARAMETERS ---
.param comp_core_M1_L=0.15 comp_core_M1_W=2 comp_core_M1_Nf=4 comp_core_M1_M=1
.param comp_core_M2_L=0.15 comp_core_M2_W=2 comp_core_M2_Nf=4 comp_core_M2_M=1
.param comp_core_M3_L=0.15 comp_core_M3_W=8 comp_core_M3_Nf=4 comp_core_M3_M=1
.param comp_core_M4_L=0.15 comp_core_M4_W=8 comp_core_M4_Nf=4 comp_core_M4_M=1
.param comp_core_M5_L=0.15 comp_core_M5_W=4 comp_core_M5_Nf=8 comp_core_M5_M=1
.param comp_core_M6_L=0.15 comp_core_M6_W=4 comp_core_M6_Nf=2 comp_core_M6_M=1
.param comp_core_M7_L=0.15 comp_core_M7_W=4 comp_core_M7_Nf=2 comp_core_M7_M=1
.param comp_core_M8_L=0.15 comp_core_M8_W=4 comp_core_M8_Nf=2 comp_core_M8_M=1
.param comp_core_M9_L=0.15 comp_core_M9_W=4 comp_core_M9_Nf=2 comp_core_M9_M=1
.param comp_core_M10_L=0.15 comp_core_M10_W=2 comp_core_M10_Nf=1 comp_core_M10_M=1
.param comp_core_M11_L=0.15 comp_core_M11_W=2 comp_core_M11_Nf=1 comp_core_M11_M=1
.param comp_core_M12_L=0.15 comp_core_M12_W=2 comp_core_M12_Nf=1 comp_core_M12_M=1
.param comp_core_M13_L=0.15 comp_core_M13_W=2 comp_core_M13_Nf=1 comp_core_M13_M=1
.param comp_buffer_M1_L=0.15 comp_buffer_M1_W=1 comp_buffer_M1_Nf=1 comp_buffer_M1_M=1
.param comp_buffer_M5_L=0.15 comp_buffer_M5_W=0.5 comp_buffer_M5_Nf=1 comp_buffer_M5_M=1
.param comp_buffer_M2_L=0.15 comp_buffer_M2_W=2 comp_buffer_M2_Nf=2 comp_buffer_M2_M=1
.param comp_buffer_M6_L=0.15 comp_buffer_M6_W=1 comp_buffer_M6_Nf=2 comp_buffer_M6_M=1
.param nor2_M3_L=0.15 nor2_M3_W=0.8 nor2_M3_Nf=1 nor2_M3_M=1
.param nor2_M2_L=0.15 nor2_M2_W=0.8 nor2_M2_Nf=1 nor2_M2_M=1
.param nor2_M4_L=0.15 nor2_M4_W=0.8 nor2_M4_Nf=1 nor2_M4_M=1
.param nor2_M1_L=0.15 nor2_M1_W=0.8 nor2_M1_Nf=1 nor2_M1_M=1
.param nor2_M6_L=0.15 nor2_M6_W=0.42 nor2_M6_Nf=1 nor2_M6_M=1
.param nor2_M5_L=0.15 nor2_M5_W=0.42 nor2_M5_Nf=1 nor2_M5_M=1
.param sar_comparator_MIP_L=0.15 sar_comparator_MIP_W=2 sar_comparator_MIP_Nf=2 sar_comparator_MIP_M=1
.param sar_comparator_MIN_L=0.15 sar_comparator_MIN_W=1 sar_comparator_MIN_Nf=2 sar_comparator_MIN_M=1
.param sar_comparator_MC1_L=3.9 sar_comparator_MC1_W=18.4 sar_comparator_MC1_Nf=4 sar_comparator_MC1_M=1
.param sar_comparator_MC2_L=3.9 sar_comparator_MC2_W=18.4 sar_comparator_MC2_Nf=4 sar_comparator_MC2_M=1


* --- CIRCUIT DEFINITION ---

.subckt comp_core inp inn clk nclk bp bn on op VDD VSS
    XM1 on clk VDD VDD sky130_fd_pr__pfet_01v8 L={comp_core_M1_L} W={comp_core_M1_W} nf={comp_core_M1_Nf} mult={comp_core_M1_M} m={comp_core_M1_M}
    XM2 op clk VDD VDD sky130_fd_pr__pfet_01v8 L={comp_core_M2_L} W={comp_core_M2_W} nf={comp_core_M2_Nf} mult={comp_core_M2_M} m={comp_core_M2_M}
    XM3 on inp tail VSS sky130_fd_pr__nfet_01v8 L={comp_core_M3_L} W={comp_core_M3_W} nf={comp_core_M3_Nf} mult={comp_core_M3_M} m={comp_core_M3_M}
    XM4 op inn tail VSS sky130_fd_pr__nfet_01v8 L={comp_core_M4_L} W={comp_core_M4_W} nf={comp_core_M4_Nf} mult={comp_core_M4_M} m={comp_core_M4_M}
    XM5 tail clk VSS VSS sky130_fd_pr__nfet_01v8 L={comp_core_M5_L} W={comp_core_M5_W} nf={comp_core_M5_Nf} mult={comp_core_M5_M} m={comp_core_M5_M}
    XM6 net3 bp VDD VDD sky130_fd_pr__pfet_01v8 L={comp_core_M6_L} W={comp_core_M6_W} nf={comp_core_M6_Nf} mult={comp_core_M6_M} m={comp_core_M6_M}
    XM7 net2 bn VDD VDD sky130_fd_pr__pfet_01v8 L={comp_core_M7_L} W={comp_core_M7_W} nf={comp_core_M7_Nf} mult={comp_core_M7_M} m={comp_core_M7_M}
    XM8 bn op net3 VDD sky130_fd_pr__pfet_01v8 L={comp_core_M8_L} W={comp_core_M8_W} nf={comp_core_M8_Nf} mult={comp_core_M8_M} m={comp_core_M8_M}
    XM9 bp on net2 VDD sky130_fd_pr__pfet_01v8 L={comp_core_M9_L} W={comp_core_M9_W} nf={comp_core_M9_Nf} mult={comp_core_M9_M} m={comp_core_M9_M}
    XM10 bn bp VSS VSS sky130_fd_pr__nfet_01v8 L={comp_core_M10_L} W={comp_core_M10_W} nf={comp_core_M10_Nf} mult={comp_core_M10_M} m={comp_core_M10_M}
    XM11 bn nclk VSS VSS sky130_fd_pr__nfet_01v8 L={comp_core_M11_L} W={comp_core_M11_W} nf={comp_core_M11_Nf} mult={comp_core_M11_M} m={comp_core_M11_M}
    XM12 bp nclk VSS VSS sky130_fd_pr__nfet_01v8 L={comp_core_M12_L} W={comp_core_M12_W} nf={comp_core_M12_Nf} mult={comp_core_M12_M} m={comp_core_M12_M}
    XM13 bp bn VSS VSS sky130_fd_pr__nfet_01v8 L={comp_core_M13_L} W={comp_core_M13_W} nf={comp_core_M13_Nf} mult={comp_core_M13_M} m={comp_core_M13_M}
.ends comp_core

.subckt comp_buffer in out VDD VSS
    XM1 net1 in VDD VDD sky130_fd_pr__pfet_01v8 L={comp_buffer_M1_L} W={comp_buffer_M1_W} nf={comp_buffer_M1_Nf} mult={comp_buffer_M1_M} m={comp_buffer_M1_M}
    XM5 net1 in VSS VSS sky130_fd_pr__nfet_01v8 L={comp_buffer_M5_L} W={comp_buffer_M5_W} nf={comp_buffer_M5_Nf} mult={comp_buffer_M5_M} m={comp_buffer_M5_M}
    XM2 out net1 VDD VDD sky130_fd_pr__pfet_01v8 L={comp_buffer_M2_L} W={comp_buffer_M2_W} nf={comp_buffer_M2_Nf} mult={comp_buffer_M2_M} m={comp_buffer_M2_M}
    XM6 out net1 VSS VSS sky130_fd_pr__nfet_01v8 L={comp_buffer_M6_L} W={comp_buffer_M6_W} nf={comp_buffer_M6_Nf} mult={comp_buffer_M6_M} m={comp_buffer_M6_M}
.ends comp_buffer

.subckt nor2 a b q VDD VSS
    XM3 net2 b VDD VDD sky130_fd_pr__pfet_01v8 L={nor2_M3_L} W={nor2_M3_W} nf={nor2_M3_Nf} mult={nor2_M3_M} m={nor2_M3_M}
    XM2 q a net2 VDD sky130_fd_pr__pfet_01v8 L={nor2_M2_L} W={nor2_M2_W} nf={nor2_M2_Nf} mult={nor2_M2_M} m={nor2_M2_M}
    XM4 net1 a VDD VDD sky130_fd_pr__pfet_01v8 L={nor2_M4_L} W={nor2_M4_W} nf={nor2_M4_Nf} mult={nor2_M4_M} m={nor2_M4_M}
    XM1 q b net1 VDD sky130_fd_pr__pfet_01v8 L={nor2_M1_L} W={nor2_M1_W} nf={nor2_M1_Nf} mult={nor2_M1_M} m={nor2_M1_M}
    XM6 q a VSS VSS sky130_fd_pr__nfet_01v8 L={nor2_M6_L} W={nor2_M6_W} nf={nor2_M6_Nf} mult={nor2_M6_M} m={nor2_M6_M}
    XM5 q b VSS VSS sky130_fd_pr__nfet_01v8 L={nor2_M5_L} W={nor2_M5_W} nf={nor2_M5_Nf} mult={nor2_M5_M} m={nor2_M5_M}
.ends nor2

.subckt nor_latch s r q qn VDD VSS
    x1 s q qn VDD VSS nor2
    x2 r qn q VDD VSS nor2
.ends nor_latch

.subckt sar_comparator VDD VSS VINP VINN CLK Q QN
    x1 VINP VINN CLK nclk bp bn on op VDD VSS comp_core
    XMIP nclk CLK VDD VDD sky130_fd_pr__pfet_01v8 L={sar_comparator_MIP_L} W={sar_comparator_MIP_W} nf={sar_comparator_MIP_Nf} mult={sar_comparator_MIP_M} m={sar_comparator_MIP_M}
    XMIN nclk CLK VSS VSS sky130_fd_pr__nfet_01v8 L={sar_comparator_MIN_L} W={sar_comparator_MIN_W} nf={sar_comparator_MIN_Nf} mult={sar_comparator_MIN_M} m={sar_comparator_MIN_M}
    x2 bp set VDD VSS comp_buffer
    x3 bn rst VDD VSS comp_buffer
    x4 set rst Q QN VDD VSS nor_latch
    XMC1 VSS on VSS VSS sky130_fd_pr__nfet_01v8 L={sar_comparator_MC1_L} W={sar_comparator_MC1_W} nf={sar_comparator_MC1_Nf} mult={sar_comparator_MC1_M} m={sar_comparator_MC1_M}
    XMC2 VSS op VSS VSS sky130_fd_pr__nfet_01v8 L={sar_comparator_MC2_L} W={sar_comparator_MC2_W} nf={sar_comparator_MC2_Nf} mult={sar_comparator_MC2_M} m={sar_comparator_MC2_M}
.ends sar_comparator
