* converted from gpdk090 2026-12-15 (plans/remove_gpdk090_sky130_pdkjson.md §3)
* ============================================================
* Circuit : comp
* Source  : MAGICAL analog layout examples
* File    : MAGICALexamples/comp.sp
* ============================================================
* Stats:
*   Subcircuits  : 1
*   Devices (M)  : 17
*   Device types : sky130_fd_pr__nfet_01v8_lvt sky130_fd_pr__pfet_01v8_lvt
*   Passives     : 0 resistors, 0 capacitors
* Note: Converted from Spectre/HSPICE format to ALIGN SPICE format.
* SIZES CONVERTED 2026-07-10 scale=2.5 source_L_ref=0.04um
*       Device/passive sizes are scaled from the real source-netlist values
*       (see marker above) -- not random placeholders.
* ============================================================

* --- DEVICE PARAMETERS ---
.param M0_L=2.5 M0_W=2.6 M0_M=1 M0_Nf=1
.param M22_L=2.5 M22_W=2.6 M22_M=1 M22_Nf=1
.param M16_L=0.15 M16_W=3.6 M16_M=1 M16_Nf=3
.param M17_L=0.15 M17_W=3.6 M17_M=1 M17_Nf=3
.param M4_L=0.15 M4_W=4.8 M4_M=1 M4_Nf=4
.param M3_L=0.15 M3_W=4.8 M3_M=1 M3_Nf=4
.param M7_L=0.15 M7_W=21.6 M7_M=1 M7_Nf=18
.param M5_L=0.15 M5_W=24 M5_M=1 M5_Nf=10
.param M6_L=0.15 M6_W=24 M6_M=1 M6_Nf=10
.param M8_L=0.35 M8_W=7.2 M8_M=1 M8_Nf=3
.param M18_L=0.35 M18_W=4.8 M18_M=1 M18_Nf=2
.param M15_L=0.35 M15_W=7.2 M15_M=1 M15_Nf=3
.param M19_L=0.35 M19_W=4.8 M19_M=1 M19_Nf=2
.param M10_L=0.35 M10_W=4.8 M10_M=1 M10_Nf=2
.param M12_L=0.35 M12_W=4.8 M12_M=1 M12_Nf=2
.param M14_L=0.35 M14_W=9.6 M14_M=1 M14_Nf=4
.param M13_L=0.35 M13_W=9.6 M13_M=1 M13_Nf=4


* --- CIRCUIT DEFINITION ---
.subckt COMPARATOR_PRE_AMP_2018_Modify_test_flow CLK CROSSN CROSSP VSSA INTERN INTERP OUTM OUTP VDDA VIP VIM
XM0 VSSA INTERN VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={M0_L} W={M0_W} nf={M0_Nf} mult={M0_M} m={M0_M}
XM22 VSSA INTERP VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={M22_L} W={M22_W} nf={M22_Nf} mult={M22_M} m={M22_M}
XM16 OUTM CROSSP VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={M16_L} W={M16_W} nf={M16_Nf} mult={M16_M} m={M16_M}
XM17 OUTP CROSSN VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={M17_L} W={M17_W} nf={M17_Nf} mult={M17_M} m={M17_M}
XM4 CROSSN CROSSP INTERN VSSA sky130_fd_pr__nfet_01v8_lvt L={M4_L} W={M4_W} nf={M4_Nf} mult={M4_M} m={M4_M}
XM3 CROSSP CROSSN INTERP VSSA sky130_fd_pr__nfet_01v8_lvt L={M3_L} W={M3_W} nf={M3_Nf} mult={M3_M} m={M3_M}
XM7 net050 CLK VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={M7_L} W={M7_W} nf={M7_Nf} mult={M7_M} m={M7_M}
XM5 INTERN VIP net050 VSSA sky130_fd_pr__nfet_01v8_lvt L={M5_L} W={M5_W} nf={M5_Nf} mult={M5_M} m={M5_M}
XM6 INTERP VIM net050 VSSA sky130_fd_pr__nfet_01v8_lvt L={M6_L} W={M6_W} nf={M6_Nf} mult={M6_M} m={M6_M}
XM8 OUTM CROSSP VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={M8_L} W={M8_W} nf={M8_Nf} mult={M8_M} m={M8_M}
XM18 INTERN CLK VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={M18_L} W={M18_W} nf={M18_Nf} mult={M18_M} m={M18_M}
XM15 OUTP CROSSN VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={M15_L} W={M15_W} nf={M15_Nf} mult={M15_M} m={M15_M}
XM19 INTERP CLK VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={M19_L} W={M19_W} nf={M19_Nf} mult={M19_M} m={M19_M}
XM10 CROSSN CLK VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={M10_L} W={M10_W} nf={M10_Nf} mult={M10_M} m={M10_M}
XM12 CROSSP CLK VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={M12_L} W={M12_W} nf={M12_Nf} mult={M12_M} m={M12_M}
XM14 CROSSN CROSSP VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={M14_L} W={M14_W} nf={M14_Nf} mult={M14_M} m={M14_M}
XM13 CROSSP CROSSN VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={M13_L} W={M13_W} nf={M13_Nf} mult={M13_M} m={M13_M}
.ends COMPARATOR_PRE_AMP_2018_Modify_test_flow
