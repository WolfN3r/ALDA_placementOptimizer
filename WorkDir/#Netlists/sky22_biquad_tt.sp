* ============================================================
* Circuit : biquad_tt
* Source  : textbook fully differential Tow-Thomas biquad, two-stage Miller opamps with CMFB
* File    : /foss/designs/09_hierarchical_tests/biquad_tt.spice
* ============================================================
* Stats:
*   Subcircuits  : 4
*   Devices (M)  : 32
*   Device types : sky130_fd_pr__nfet_01v8 sky130_fd_pr__pfet_01v8
*   Passives     : 16 resistors, 8 capacitors
* Note: 2 x fd_opamp (fd_core 13 + cmfb 7), RC network and bias at top level. No single
*       published schematic. Nested: biquad_tt > fd_opamp > fd_core, cmfb.
*       PDK sky130 (prefix 'sky' -> 012 generator, --pdk sky130). Sizes are estimates, not
*       simulated: W per copy, nf fingers per copy, M copies. Schematic: same name, .png.
* ============================================================

* --- DEVICE PARAMETERS ---
.param fd_core_M1_L=0.5 fd_core_M1_W=8 fd_core_M1_Nf=2 fd_core_M1_M=2
.param fd_core_M2_L=0.5 fd_core_M2_W=8 fd_core_M2_Nf=2 fd_core_M2_M=2
.param fd_core_M3_L=0.5 fd_core_M3_W=4 fd_core_M3_Nf=2 fd_core_M3_M=2
.param fd_core_M4_L=0.5 fd_core_M4_W=4 fd_core_M4_Nf=2 fd_core_M4_M=2
.param fd_core_M5_L=1 fd_core_M5_W=4 fd_core_M5_Nf=2 fd_core_M5_M=2
.param fd_core_M6_L=0.5 fd_core_M6_W=16 fd_core_M6_Nf=4 fd_core_M6_M=2
.param fd_core_M7_L=0.5 fd_core_M7_W=16 fd_core_M7_Nf=4 fd_core_M7_M=2
.param fd_core_M8_L=1 fd_core_M8_W=4 fd_core_M8_Nf=2 fd_core_M8_M=4
.param fd_core_M9_L=1 fd_core_M9_W=4 fd_core_M9_Nf=2 fd_core_M9_M=4
.param fd_core_R1_L=2
.param fd_core_R2_L=2
.param fd_core_C1_L=14 fd_core_C1_W=14
.param fd_core_C2_L=14 fd_core_C2_W=14
.param cmfb_M1_L=0.5 cmfb_M1_W=4 cmfb_M1_Nf=2 cmfb_M1_M=2
.param cmfb_M2_L=0.5 cmfb_M2_W=4 cmfb_M2_Nf=2 cmfb_M2_M=2
.param cmfb_M3_L=0.5 cmfb_M3_W=4 cmfb_M3_Nf=2 cmfb_M3_M=2
.param cmfb_M4_L=0.5 cmfb_M4_W=4 cmfb_M4_Nf=2 cmfb_M4_M=2
.param cmfb_M5_L=1 cmfb_M5_W=4 cmfb_M5_Nf=2 cmfb_M5_M=2
.param cmfb_R1_L=17.5
.param cmfb_R2_L=17.5
.param biquad_tt_R1A_L=17.5
.param biquad_tt_C1A_L=25 biquad_tt_C1A_W=25
.param biquad_tt_R2A_L=12.5
.param biquad_tt_R3A_L=17.5
.param biquad_tt_C2A_L=25 biquad_tt_C2A_W=25
.param biquad_tt_R4A_L=17.5
.param biquad_tt_R1B_L=17.5
.param biquad_tt_C1B_L=25 biquad_tt_C1B_W=25
.param biquad_tt_R2B_L=12.5
.param biquad_tt_R3B_L=17.5
.param biquad_tt_C2B_L=25 biquad_tt_C2B_W=25
.param biquad_tt_R4B_L=17.5
.param biquad_tt_MB1_L=1 biquad_tt_MB1_W=8 biquad_tt_MB1_Nf=2 biquad_tt_MB1_M=1
.param biquad_tt_MB2_L=1 biquad_tt_MB2_W=8 biquad_tt_MB2_Nf=2 biquad_tt_MB2_M=1
.param biquad_tt_MB3_L=1 biquad_tt_MB3_W=4 biquad_tt_MB3_Nf=2 biquad_tt_MB3_M=1
.param biquad_tt_MB4_L=4 biquad_tt_MB4_W=4 biquad_tt_MB4_Nf=1 biquad_tt_MB4_M=1


* --- CIRCUIT DEFINITION ---

.subckt fd_core inp inn vbn vcmfb outp outn VDD VSS
    XM1 d1 inp tail VSS sky130_fd_pr__nfet_01v8 L={fd_core_M1_L} W={fd_core_M1_W} nf={fd_core_M1_Nf} mult={fd_core_M1_M} m={fd_core_M1_M}
    XM2 d2 inn tail VSS sky130_fd_pr__nfet_01v8 L={fd_core_M2_L} W={fd_core_M2_W} nf={fd_core_M2_Nf} mult={fd_core_M2_M} m={fd_core_M2_M}
    XM3 d1 vcmfb VDD VDD sky130_fd_pr__pfet_01v8 L={fd_core_M3_L} W={fd_core_M3_W} nf={fd_core_M3_Nf} mult={fd_core_M3_M} m={fd_core_M3_M}
    XM4 d2 vcmfb VDD VDD sky130_fd_pr__pfet_01v8 L={fd_core_M4_L} W={fd_core_M4_W} nf={fd_core_M4_Nf} mult={fd_core_M4_M} m={fd_core_M4_M}
    XM5 tail vbn VSS VSS sky130_fd_pr__nfet_01v8 L={fd_core_M5_L} W={fd_core_M5_W} nf={fd_core_M5_Nf} mult={fd_core_M5_M} m={fd_core_M5_M}
    XM6 outp d1 VDD VDD sky130_fd_pr__pfet_01v8 L={fd_core_M6_L} W={fd_core_M6_W} nf={fd_core_M6_Nf} mult={fd_core_M6_M} m={fd_core_M6_M}
    XM7 outn d2 VDD VDD sky130_fd_pr__pfet_01v8 L={fd_core_M7_L} W={fd_core_M7_W} nf={fd_core_M7_Nf} mult={fd_core_M7_M} m={fd_core_M7_M}
    XM8 outp vbn VSS VSS sky130_fd_pr__nfet_01v8 L={fd_core_M8_L} W={fd_core_M8_W} nf={fd_core_M8_Nf} mult={fd_core_M8_M} m={fd_core_M8_M}
    XM9 outn vbn VSS VSS sky130_fd_pr__nfet_01v8 L={fd_core_M9_L} W={fd_core_M9_W} nf={fd_core_M9_Nf} mult={fd_core_M9_M} m={fd_core_M9_M}
    XR1 z1 d1 VSS sky130_fd_pr__res_xhigh_po_0p35 L={fd_core_R1_L} mult=1 m=1
    XR2 d2 z2 VSS sky130_fd_pr__res_xhigh_po_0p35 L={fd_core_R2_L} mult=1 m=1
    XC1 z1 outp sky130_fd_pr__cap_mim_m3_1 W={fd_core_C1_W} L={fd_core_C1_L} MF=1 m=1
    XC2 outn z2 sky130_fd_pr__cap_mim_m3_1 W={fd_core_C2_W} L={fd_core_C2_L} MF=1 m=1
.ends fd_core

.subckt cmfb outp outn vcm vbn vcmfb VDD VSS
    XM1 vcmfb sense tail VSS sky130_fd_pr__nfet_01v8 L={cmfb_M1_L} W={cmfb_M1_W} nf={cmfb_M1_Nf} mult={cmfb_M1_M} m={cmfb_M1_M}
    XM2 d2 vcm tail VSS sky130_fd_pr__nfet_01v8 L={cmfb_M2_L} W={cmfb_M2_W} nf={cmfb_M2_Nf} mult={cmfb_M2_M} m={cmfb_M2_M}
    XM3 vcmfb vcmfb VDD VDD sky130_fd_pr__pfet_01v8 L={cmfb_M3_L} W={cmfb_M3_W} nf={cmfb_M3_Nf} mult={cmfb_M3_M} m={cmfb_M3_M}
    XM4 d2 d2 VDD VDD sky130_fd_pr__pfet_01v8 L={cmfb_M4_L} W={cmfb_M4_W} nf={cmfb_M4_Nf} mult={cmfb_M4_M} m={cmfb_M4_M}
    XM5 tail vbn VSS VSS sky130_fd_pr__nfet_01v8 L={cmfb_M5_L} W={cmfb_M5_W} nf={cmfb_M5_Nf} mult={cmfb_M5_M} m={cmfb_M5_M}
    XR1 sense outp VSS sky130_fd_pr__res_xhigh_po_0p35 L={cmfb_R1_L} mult=1 m=1
    XR2 outn sense VSS sky130_fd_pr__res_xhigh_po_0p35 L={cmfb_R2_L} mult=1 m=1
.ends cmfb

.subckt fd_opamp inn inp outp outn VDD vcm vbn VSS
    x1 inp inn vbn vcmfb outp outn VDD VSS fd_core
    x2 outp outn vcm vbn vcmfb VDD VSS cmfb
.ends fd_opamp

.subckt biquad_tt VCM VINP BPP LPP VINN BPN LPN VDD IBIAS VSS
    x1 g1n g1p BPP BPN VDD VCM vbn VSS fd_opamp
    x2 g2n g2p LPP LPN VDD VCM vbn VSS fd_opamp
    XR1A VINP g1n VSS sky130_fd_pr__res_xhigh_po_0p35 L={biquad_tt_R1A_L} mult=1 m=1
    XC1A BPP g1n sky130_fd_pr__cap_mim_m3_1 W={biquad_tt_C1A_W} L={biquad_tt_C1A_L} MF=1 m=1
    XR2A g1n BPP VSS sky130_fd_pr__res_xhigh_po_0p35 L={biquad_tt_R2A_L} mult=1 m=1
    XR3A BPP g2n VSS sky130_fd_pr__res_xhigh_po_0p35 L={biquad_tt_R3A_L} mult=1 m=1
    XC2A LPP g2n sky130_fd_pr__cap_mim_m3_1 W={biquad_tt_C2A_W} L={biquad_tt_C2A_L} MF=1 m=1
    XR4A g1n LPN VSS sky130_fd_pr__res_xhigh_po_0p35 L={biquad_tt_R4A_L} mult=1 m=1
    XR1B VINN g1p VSS sky130_fd_pr__res_xhigh_po_0p35 L={biquad_tt_R1B_L} mult=1 m=1
    XC1B BPN g1p sky130_fd_pr__cap_mim_m3_1 W={biquad_tt_C1B_W} L={biquad_tt_C1B_L} MF=1 m=1
    XR2B g1p BPN VSS sky130_fd_pr__res_xhigh_po_0p35 L={biquad_tt_R2B_L} mult=1 m=1
    XR3B BPN g2p VSS sky130_fd_pr__res_xhigh_po_0p35 L={biquad_tt_R3B_L} mult=1 m=1
    XC2B LPN g2p sky130_fd_pr__cap_mim_m3_1 W={biquad_tt_C2B_W} L={biquad_tt_C2B_L} MF=1 m=1
    XR4B g1p LPP VSS sky130_fd_pr__res_xhigh_po_0p35 L={biquad_tt_R4B_L} mult=1 m=1
    XMB1 IBIAS IBIAS VDD VDD sky130_fd_pr__pfet_01v8 L={biquad_tt_MB1_L} W={biquad_tt_MB1_W} nf={biquad_tt_MB1_Nf} mult={biquad_tt_MB1_M} m={biquad_tt_MB1_M}
    XMB2 vbn IBIAS VDD VDD sky130_fd_pr__pfet_01v8 L={biquad_tt_MB2_L} W={biquad_tt_MB2_W} nf={biquad_tt_MB2_Nf} mult={biquad_tt_MB2_M} m={biquad_tt_MB2_M}
    XMB3 vbn vbn VSS VSS sky130_fd_pr__nfet_01v8 L={biquad_tt_MB3_L} W={biquad_tt_MB3_W} nf={biquad_tt_MB3_Nf} mult={biquad_tt_MB3_M} m={biquad_tt_MB3_M}
    XMB4 VSS vbn VSS VSS sky130_fd_pr__nfet_01v8 L={biquad_tt_MB4_L} W={biquad_tt_MB4_W} nf={biquad_tt_MB4_Nf} mult={biquad_tt_MB4_M} m={biquad_tt_MB4_M}
.ends biquad_tt
