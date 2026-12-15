* converted from gpdk090 2026-12-15 (plans/remove_gpdk090_sky130_pdkjson.md §3)
* ============================================================
* Circuit : inverter_current_starved
* Source  : ALIGN analog layout examples
* File    : inverter_current_starved\inverter_current_starved.sp
* ============================================================
* Stats:
*   Subcircuits  : 1
*   Devices (M)  : 7
*   Device types : sky130_fd_pr__nfet_01v8 sky130_fd_pr__pfet_01v8
*   Passives     : 0 resistors, 0 capacitors
* Note: Converted from FinFET-style to CMOS-style netlist.
* SIZES CONVERTED 2026-07-10 scale=7.14286 source_L_ref=0.014um
*       Device/passive sizes are scaled from the real source-netlist values
*       (see marker above) -- not random placeholders.
* ============================================================

* --- DEVICE PARAMETERS ---
.param mmp0_L=0.3 mmp0_W=28.55 mmp0_Nf=2 mmp0_M=4
.param mmn0_L=0.3 mmn0_W=28.55 mmn0_Nf=2 mmn0_M=4
.param mmp1_L=0.3 mmp1_W=28.55 mmp1_Nf=2 mmp1_M=4
.param mmn1_L=0.3 mmn1_W=28.55 mmn1_Nf=2 mmn1_M=4
.param mmp2_L=0.3 mmp2_W=28.55 mmp2_Nf=2 mmp2_M=8
.param mmn2_L=0.3 mmn2_W=28.55 mmn2_Nf=2 mmn2_M=8
.param mmp3_L=0.3 mmp3_W=28.55 mmp3_Nf=2 mmp3_M=8


* --- CIRCUIT DEFINITION ---
.subckt inverter_current_starved VDDA vin vip von vop VSSA
Xmmp0 vop vin VDDA VDDA sky130_fd_pr__pfet_01v8 L={mmp0_L} W={mmp0_W} nf={mmp0_Nf} mult={mmp0_M} m={mmp0_M}
Xmmn0 vop vin VSSA VSSA sky130_fd_pr__nfet_01v8 L={mmn0_L} W={mmn0_W} nf={mmn0_Nf} mult={mmn0_M} m={mmn0_M}
Xmmp1 von vip vxx VDDA sky130_fd_pr__pfet_01v8 L={mmp1_L} W={mmp1_W} nf={mmp1_Nf} mult={mmp1_M} m={mmp1_M}
Xmmn1 von vip VSSA VSSA sky130_fd_pr__nfet_01v8 L={mmn1_L} W={mmn1_W} nf={mmn1_Nf} mult={mmn1_M} m={mmn1_M}
Xmmp2 von vip vxx VDDA sky130_fd_pr__pfet_01v8 L={mmp2_L} W={mmp2_W} nf={mmp2_Nf} mult={mmp2_M} m={mmp2_M}
Xmmn2 von vip VSSA VSSA sky130_fd_pr__nfet_01v8 L={mmn2_L} W={mmn2_W} nf={mmn2_Nf} mult={mmn2_M} m={mmn2_M}
Xmmp3 vxx clk VDDA VDDA sky130_fd_pr__pfet_01v8 L={mmp3_L} W={mmp3_W} nf={mmp3_Nf} mult={mmp3_M} m={mmp3_M}
.ends inverter_current_starved
