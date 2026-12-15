* converted from gpdk090 2026-12-15 (plans/remove_gpdk090_sky130_pdkjson.md §3)
* ============================================================
* Circuit : telescopic_ota_multi_connection
* Source  : ALIGN analog layout examples
* File    : telescopic_ota_multi_connection\telescopic_ota_multi_connection.sp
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
.param m9_L=0.15 m9_W=64.3 m9_Nf=4
.param m8_L=0.15 m8_W=64.3 m8_Nf=4
.param m5_L=0.15 m5_W=64.3 m5_Nf=2
.param m4_L=0.15 m4_W=64.3 m4_Nf=4
.param m3_L=0.15 m3_W=64.3 m3_Nf=12
.param m0_L=0.15 m0_W=64.3 m0_Nf=12
.param m7_L=0.15 m7_W=85.7 m7_Nf=2
.param m6_L=0.15 m6_W=85.7 m6_Nf=2
.param m2_L=0.15 m2_W=42.85 m2_Nf=2
.param m1_L=0.15 m1_W=42.85 m1_Nf=2


* --- CIRCUIT DEFINITION ---
.subckt telescopic_ota_multi_connection d1 VDDA vinn vinp VSSA vbiasn vbiasp1 vbiasp2 voutn voutp
Xm9 voutn vbiasn net8 VSSA sky130_fd_pr__nfet_01v8 L={m9_L} W={m9_W} nf={m9_Nf}
Xm8 voutp vbiasn net014 VSSA sky130_fd_pr__nfet_01v8 L={m8_L} W={m8_W} nf={m8_Nf}
Xm5 d1 d1 VSSA VSSA sky130_fd_pr__nfet_01v8 L={m5_L} W={m5_W} nf={m5_Nf}
Xm4 net10 d1 VSSA VSSA sky130_fd_pr__nfet_01v8 L={m4_L} W={m4_W} nf={m4_Nf}
Xm3 net014 vinn net10 VSSA sky130_fd_pr__nfet_01v8 L={m3_L} W={m3_W} nf={m3_Nf}
Xm0 net8 vinp net10 VSSA sky130_fd_pr__nfet_01v8 L={m0_L} W={m0_W} nf={m0_Nf}
Xm7 voutp vbiasp2 net06 VDDA sky130_fd_pr__pfet_01v8 L={m7_L} W={m7_W} nf={m7_Nf}
Xm6 voutn vbiasp2 net06 VDDA sky130_fd_pr__pfet_01v8 L={m6_L} W={m6_W} nf={m6_Nf}
Xm2 net06 vbiasp1 VDDA VDDA sky130_fd_pr__pfet_01v8 L={m2_L} W={m2_W} nf={m2_Nf}
Xm1 net06 vbiasp1 VDDA VDDA sky130_fd_pr__pfet_01v8 L={m1_L} W={m1_W} nf={m1_Nf}
.ends telescopic_ota_multi_connection
