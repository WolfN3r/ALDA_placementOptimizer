* converted from gpdk090 2026-12-15 (plans/remove_gpdk090_sky130_pdkjson.md §3)
* ============================================================
* Circuit : telescopic_ota_guard_ring
* Source  : ALIGN analog layout examples
* File    : telescopic_ota_guard_ring\telescopic_ota_guard_ring.sp
* ============================================================
* Stats:
*   Subcircuits  : 1
*   Devices (M)  : 10
*   Device types : sky130_fd_pr__nfet_01v8 sky130_fd_pr__pfet_01v8
*   Passives     : 0 resistors, 0 capacitors
* Note: Converted from FinFET-style to CMOS-style netlist.
* SIZES CONVERTED 2026-07-10 scale=7.14286 source_L_ref=0.014um
*       Device/passive sizes are scaled from the real source-netlist values
*       (see marker above) -- not random placeholders.
* ============================================================

* --- DEVICE PARAMETERS ---
.param m1_L=0.15 m1_W=57.15 m1_Nf=4
.param m2_L=0.15 m2_W=57.15 m2_Nf=4
.param m5_L=0.15 m5_Nf=2
.param m6_L=0.15 m6_Nf=2
.param m8_L=0.15 m8_W=57.15 m8_Nf=2
.param m7_L=0.15 m7_W=57.15 m7_Nf=2
.param m10_L=0.15 m10_W=57.15 m10_Nf=4
.param m9_L=0.15 m9_W=57.15 m9_Nf=4
.param m4_L=0.15 m4_W=85.7 m4_Nf=6
.param m3_L=0.15 m3_W=85.7 m3_Nf=6


* --- CIRCUIT DEFINITION ---
.subckt telescopic_ota_guard_ring vbiasn vbiasp1 vbiasp2 vinn vinp voutn voutp VDDA VSSA
.param no_of_fin = 5
Xm1 id id VSSA VSSA sky130_fd_pr__nfet_01v8 L={m1_L} W={m1_W} nf={m1_Nf}
Xm2 net10 id VSSA VSSA sky130_fd_pr__nfet_01v8 L={m2_L} W={m2_W} nf={m2_Nf}
Xm5 voutn vbiasn net8 0 sky130_fd_pr__nfet_01v8 L={m5_L} W=no_of_fin nf={m5_Nf}
Xm6 voutp vbiasn net014 0 sky130_fd_pr__nfet_01v8 L={m6_L} W=no_of_fin nf={m6_Nf}
Xm8 voutp vbiasp1 net012 VDDA sky130_fd_pr__pfet_01v8 L={m8_L} W={m8_W} nf={m8_Nf}
Xm7 voutn vbiasp1 net06 VDDA sky130_fd_pr__pfet_01v8 L={m7_L} W={m7_W} nf={m7_Nf}
Xm10 net012 vbiasp2 VDDA VDDA sky130_fd_pr__pfet_01v8 L={m10_L} W={m10_W} nf={m10_Nf}
Xm9 net06 vbiasp2 VDDA VDDA sky130_fd_pr__pfet_01v8 L={m9_L} W={m9_W} nf={m9_Nf}
Xm4 net014 vinn net10 0 sky130_fd_pr__nfet_01v8 L={m4_L} W={m4_W} nf={m4_Nf}
Xm3 net8 vinp net10 0 sky130_fd_pr__nfet_01v8 L={m3_L} W={m3_W} nf={m3_Nf}
.ends telescopic_ota_guard_ring
** End of subcircuit definition.
