* converted from gpdk090 2026-12-15 (plans/remove_gpdk090_sky130_pdkjson.md §3)
* ============================================================
* Circuit : double_tail_sense_amplifier
* Source  : ALIGN analog layout examples
* File    : double_tail_sense_amplifier\double_tail_sense_amplifier.sp
* ============================================================
* Stats:
*   Subcircuits  : 1
*   Devices (M)  : 14
*   Device types : sky130_fd_pr__nfet_01v8 sky130_fd_pr__pfet_01v8
*   Passives     : 0 resistors, 0 capacitors
* Note: Converted from FinFET-style to CMOS-style netlist.
* SIZES CONVERTED 2026-07-10 scale=7.14286 source_L_ref=0.014um
*       Device/passive sizes are scaled from the real source-netlist values
*       (see marker above) -- not random placeholders.
* ============================================================

* --- DEVICE PARAMETERS ---
.param MTAIL_P_1_W=14.3 MTAIL_P_1_L=0.45 MTAIL_P_1_Nf=12
.param MTAIL_P_2_W=14.3 MTAIL_P_2_L=0.45 MTAIL_P_2_Nf=12
.param MINV_P_P_W=14.3 MINV_P_P_L=0.45 MINV_P_P_Nf=12
.param MINV_P_N_W=14.3 MINV_P_N_L=0.45 MINV_P_N_Nf=12
.param MLOAD_P_W=14.3 MLOAD_P_L=0.45 MLOAD_P_Nf=16
.param MLOAD_N_W=14.3 MLOAD_N_L=0.45 MLOAD_N_Nf=16
.param MRESET_P_W=14.3 MRESET_P_L=0.45 MRESET_P_Nf=8
.param MRESET_N_W=14.3 MRESET_N_L=0.45 MRESET_N_Nf=8
.param MINV_N_P_W=14.3 MINV_N_P_L=0.45 MINV_N_P_Nf=8
.param MINV_N_N_W=14.3 MINV_N_N_L=0.45 MINV_N_N_Nf=8
.param MIN_P_W=14.3 MIN_P_L=0.45 MIN_P_Nf=12
.param MIN_N_W=14.3 MIN_N_L=0.45 MIN_N_Nf=12
.param MTAIL_2_W=14.3 MTAIL_2_L=0.45 MTAIL_2_Nf=8
.param MTAIL_1_W=14.3 MTAIL_1_L=0.45 MTAIL_1_Nf=8


* --- CIRCUIT DEFINITION ---
.subckt double_tail_sense_amplifier CLK CLK_B DIN DIP VDDA VIN VIP VON VOP VSSA
XMTAIL_P_1 REGEN_SOURCE CLK_B VDDA VDDA sky130_fd_pr__pfet_01v8 L={MTAIL_P_1_L} W={MTAIL_P_1_W} nf={MTAIL_P_1_Nf}
XMTAIL_P_2 REGEN_SOURCE CLK_B VDDA VDDA sky130_fd_pr__pfet_01v8 L={MTAIL_P_2_L} W={MTAIL_P_2_W} nf={MTAIL_P_2_Nf}
XMINV_P_P VOP VON REGEN_SOURCE VDDA sky130_fd_pr__pfet_01v8 L={MINV_P_P_L} W={MINV_P_P_W} nf={MINV_P_P_Nf}
XMINV_P_N VON VOP REGEN_SOURCE VDDA sky130_fd_pr__pfet_01v8 L={MINV_P_N_L} W={MINV_P_N_W} nf={MINV_P_N_Nf}
XMLOAD_P DIN CLK VDDA VDDA sky130_fd_pr__pfet_01v8 L={MLOAD_P_L} W={MLOAD_P_W} nf={MLOAD_P_Nf}
XMLOAD_N DIP CLK VDDA VDDA sky130_fd_pr__pfet_01v8 L={MLOAD_N_L} W={MLOAD_N_W} nf={MLOAD_N_Nf}
XMRESET_P VOP DIN VSSA VSSA sky130_fd_pr__nfet_01v8 L={MRESET_P_L} W={MRESET_P_W} nf={MRESET_P_Nf}
XMRESET_N VON DIP VSSA VSSA sky130_fd_pr__nfet_01v8 L={MRESET_N_L} W={MRESET_N_W} nf={MRESET_N_Nf}
XMINV_N_P VOP VON VSSA VSSA sky130_fd_pr__nfet_01v8 L={MINV_N_P_L} W={MINV_N_P_W} nf={MINV_N_P_Nf}
XMINV_N_N VON VOP VSSA VSSA sky130_fd_pr__nfet_01v8 L={MINV_N_N_L} W={MINV_N_N_W} nf={MINV_N_N_Nf}
XMIN_P DIN VIP PRE_AMP_SOURCE VSSA sky130_fd_pr__nfet_01v8 L={MIN_P_L} W={MIN_P_W} nf={MIN_P_Nf}
XMIN_N DIP VIN PRE_AMP_SOURCE VSSA sky130_fd_pr__nfet_01v8 L={MIN_N_L} W={MIN_N_W} nf={MIN_N_Nf}
XMTAIL_2 PRE_AMP_SOURCE CLK VSSA VSSA sky130_fd_pr__nfet_01v8 L={MTAIL_2_L} W={MTAIL_2_W} nf={MTAIL_2_Nf}
XMTAIL_1 PRE_AMP_SOURCE CLK VSSA VSSA sky130_fd_pr__nfet_01v8 L={MTAIL_1_L} W={MTAIL_1_W} nf={MTAIL_1_Nf}
.ends double_tail_sense_amplifier
