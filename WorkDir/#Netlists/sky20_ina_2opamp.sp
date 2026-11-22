* ============================================================
* Circuit : ina_2opamp
* Source  : 05_miller_ota_tutorial opamp (Miller, sky130); two-opamp INA = textbook topology
* File    : /foss/designs/09_hierarchical_tests/ina_2opamp.spice
* ============================================================
* Stats:
*   Subcircuits  : 2
*   Devices (M)  : 17
*   Device types : sky130_fd_pr__nfet_01v8 sky130_fd_pr__pfet_01v8
*   Passives     : 6 resistors, 2 capacitors
* Note: 2 x miller_opamp (9 devices each), gain network and bias mirror at top level.
*       PDK sky130 (prefix 'sky' -> 012 generator, --pdk sky130). Sizes are estimates, not
*       simulated: W per copy, nf fingers per copy, M copies. Schematic: same name, .png.
* ============================================================

* --- DEVICE PARAMETERS ---
.param miller_opamp_M1_L=0.6 miller_opamp_M1_W=2.2 miller_opamp_M1_Nf=1 miller_opamp_M1_M=2
.param miller_opamp_M2_L=0.6 miller_opamp_M2_W=2.2 miller_opamp_M2_Nf=1 miller_opamp_M2_M=2
.param miller_opamp_M3_L=0.85 miller_opamp_M3_W=1.6 miller_opamp_M3_Nf=1 miller_opamp_M3_M=2
.param miller_opamp_M4_L=0.85 miller_opamp_M4_W=1.6 miller_opamp_M4_Nf=1 miller_opamp_M4_M=2
.param miller_opamp_M5_L=0.5 miller_opamp_M5_W=2.2 miller_opamp_M5_Nf=1 miller_opamp_M5_M=4
.param miller_opamp_M6_L=0.4 miller_opamp_M6_W=11.4 miller_opamp_M6_Nf=4 miller_opamp_M6_M=1
.param miller_opamp_M7_L=0.5 miller_opamp_M7_W=2.2 miller_opamp_M7_Nf=1 miller_opamp_M7_M=12
.param miller_opamp_R1_L=5.1
.param miller_opamp_C1_L=12.6 miller_opamp_C1_W=8
.param ina_2opamp_R1_L=60
.param ina_2opamp_R2_L=20
.param ina_2opamp_R3_L=20
.param ina_2opamp_R4_L=60
.param ina_2opamp_MB1_L=1 ina_2opamp_MB1_W=4 ina_2opamp_MB1_Nf=2 ina_2opamp_MB1_M=1
.param ina_2opamp_MB2_L=1 ina_2opamp_MB2_W=4 ina_2opamp_MB2_Nf=2 ina_2opamp_MB2_M=1
.param ina_2opamp_MB3_L=0.5 ina_2opamp_MB3_W=2.2 ina_2opamp_MB3_Nf=1 ina_2opamp_MB3_M=4


* --- CIRCUIT DEFINITION ---

.subckt miller_opamp inp inn out bias VDD VSS
    XM1 n1 inn tail VSS sky130_fd_pr__nfet_01v8 L={miller_opamp_M1_L} W={miller_opamp_M1_W} nf={miller_opamp_M1_Nf} mult={miller_opamp_M1_M} m={miller_opamp_M1_M}
    XM2 n2 inp tail VSS sky130_fd_pr__nfet_01v8 L={miller_opamp_M2_L} W={miller_opamp_M2_W} nf={miller_opamp_M2_Nf} mult={miller_opamp_M2_M} m={miller_opamp_M2_M}
    XM3 n1 n1 VDD VDD sky130_fd_pr__pfet_01v8 L={miller_opamp_M3_L} W={miller_opamp_M3_W} nf={miller_opamp_M3_Nf} mult={miller_opamp_M3_M} m={miller_opamp_M3_M}
    XM4 n2 n1 VDD VDD sky130_fd_pr__pfet_01v8 L={miller_opamp_M4_L} W={miller_opamp_M4_W} nf={miller_opamp_M4_Nf} mult={miller_opamp_M4_M} m={miller_opamp_M4_M}
    XM5 tail bias VSS VSS sky130_fd_pr__nfet_01v8 L={miller_opamp_M5_L} W={miller_opamp_M5_W} nf={miller_opamp_M5_Nf} mult={miller_opamp_M5_M} m={miller_opamp_M5_M}
    XM6 out n2 VDD VDD sky130_fd_pr__pfet_01v8 L={miller_opamp_M6_L} W={miller_opamp_M6_W} nf={miller_opamp_M6_Nf} mult={miller_opamp_M6_M} m={miller_opamp_M6_M}
    XM7 out bias VSS VSS sky130_fd_pr__nfet_01v8 L={miller_opamp_M7_L} W={miller_opamp_M7_W} nf={miller_opamp_M7_Nf} mult={miller_opamp_M7_M} m={miller_opamp_M7_M}
    XR1 n2 nz VSS sky130_fd_pr__res_xhigh_po_0p35 L={miller_opamp_R1_L} mult=1 m=1
    XC1 nz out sky130_fd_pr__cap_mim_m3_1 W={miller_opamp_C1_W} L={miller_opamp_C1_L} MF=1 m=1
.ends miller_opamp

.subckt ina_2opamp VREF OUT VINN VINP VDD IBIAS VSS
    x1 VINN fb1 out1 nbias VDD VSS miller_opamp
    x2 VINP fb2 OUT nbias VDD VSS miller_opamp
    XR1 VREF fb1 VSS sky130_fd_pr__res_high_po_0p69 L={ina_2opamp_R1_L} mult=1 m=1
    XR2 fb1 out1 VSS sky130_fd_pr__res_high_po_0p69 L={ina_2opamp_R2_L} mult=1 m=1
    XR3 out1 fb2 VSS sky130_fd_pr__res_high_po_0p69 L={ina_2opamp_R3_L} mult=1 m=1
    XR4 fb2 OUT VSS sky130_fd_pr__res_high_po_0p69 L={ina_2opamp_R4_L} mult=1 m=1
    XMB1 IBIAS IBIAS VDD VDD sky130_fd_pr__pfet_01v8 L={ina_2opamp_MB1_L} W={ina_2opamp_MB1_W} nf={ina_2opamp_MB1_Nf} mult={ina_2opamp_MB1_M} m={ina_2opamp_MB1_M}
    XMB2 nbias IBIAS VDD VDD sky130_fd_pr__pfet_01v8 L={ina_2opamp_MB2_L} W={ina_2opamp_MB2_W} nf={ina_2opamp_MB2_Nf} mult={ina_2opamp_MB2_M} m={ina_2opamp_MB2_M}
    XMB3 nbias nbias VSS VSS sky130_fd_pr__nfet_01v8 L={ina_2opamp_MB3_L} W={ina_2opamp_MB3_W} nf={ina_2opamp_MB3_Nf} mult={ina_2opamp_MB3_M} m={ina_2opamp_MB3_M}
.ends ina_2opamp
