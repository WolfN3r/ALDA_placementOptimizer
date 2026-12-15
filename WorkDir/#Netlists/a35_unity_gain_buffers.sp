* converted from gpdk090 2026-12-15 (plans/remove_gpdk090_sky130_pdkjson.md §3)
* ============================================================
* Circuit : unity_gain_buffers
* Source  : ALIGN analog layout examples
* File    : unity_gain_buffers\unity_gain_buffers.sp
* ============================================================
* Stats:
*   Subcircuits  : 5
*   Devices (M)  : 14
*   Device types : sky130_fd_pr__nfet_01v8 sky130_fd_pr__pfet_01v8
*   Passives     : 0 resistors, 0 capacitors
* Note: Converted from FinFET-style to CMOS-style netlist.
* SIZES CONVERTED 2026-07-10 scale=7.14286 source_L_ref=0.014um
*       Device/passive sizes are scaled from the real source-netlist values
*       (see marker above) -- not random placeholders.
* ============================================================

* --- DEVICE PARAMETERS ---
.param p_stack_4_mi4_L=0.3 p_stack_4_mi4_W=28.55 p_stack_4_mi4_Nf=2
.param p_stack_4_mi3_L=0.3 p_stack_4_mi3_W=28.55 p_stack_4_mi3_Nf=2
.param p_stack_4_mi2_L=0.3 p_stack_4_mi2_W=28.55 p_stack_4_mi2_Nf=2
.param p_stack_4_mi1_L=0.3 p_stack_4_mi1_W=28.55 p_stack_4_mi1_Nf=2
.param p_stack_2_mi2_L=0.3 p_stack_2_mi2_W=28.55 p_stack_2_mi2_Nf=2
.param p_stack_2_mi1_L=0.3 p_stack_2_mi1_W=28.55 p_stack_2_mi1_Nf=2
.param n_stack_4_mi1_L=0.3 n_stack_4_mi1_W=28.55 n_stack_4_mi1_Nf=2
.param n_stack_4_mi2_L=0.3 n_stack_4_mi2_W=28.55 n_stack_4_mi2_Nf=2
.param n_stack_4_mi3_L=0.3 n_stack_4_mi3_W=28.55 n_stack_4_mi3_Nf=2
.param n_stack_4_mi4_L=0.3 n_stack_4_mi4_W=28.55 n_stack_4_mi4_Nf=2
.param n_stack_2_mi1_L=0.3 n_stack_2_mi1_W=28.55 n_stack_2_mi1_Nf=2
.param n_stack_2_mi2_L=0.3 n_stack_2_mi2_W=28.55 n_stack_2_mi2_Nf=2
.param unity_gain_buffers_mmn42_L=0.3 unity_gain_buffers_mmn42_W=28.55 unity_gain_buffers_mmn42_Nf=2 unity_gain_buffers_mmn42_M=16
.param unity_gain_buffers_mmp33_L=0.3 unity_gain_buffers_mmp33_W=28.55 unity_gain_buffers_mmp33_Nf=2 unity_gain_buffers_mmp33_M=16


* --- CIRCUIT DEFINITION ---
.subckt p_stack_4 d g s b
.param m=1
Xmi4 inet3 g s b sky130_fd_pr__pfet_01v8 L={p_stack_4_mi4_L} W={p_stack_4_mi4_W} nf={p_stack_4_mi4_Nf}
Xmi3 inet2 g inet3 b sky130_fd_pr__pfet_01v8 L={p_stack_4_mi3_L} W={p_stack_4_mi3_W} nf={p_stack_4_mi3_Nf}
Xmi2 inet1 g inet2 b sky130_fd_pr__pfet_01v8 L={p_stack_4_mi2_L} W={p_stack_4_mi2_W} nf={p_stack_4_mi2_Nf}
Xmi1 d g inet1 b sky130_fd_pr__pfet_01v8 L={p_stack_4_mi1_L} W={p_stack_4_mi1_W} nf={p_stack_4_mi1_Nf}
.ends p_stack_4

.subckt p_stack_2 d g s b
.param m=1
Xmi2 inet1 g s b sky130_fd_pr__pfet_01v8 L={p_stack_2_mi2_L} W={p_stack_2_mi2_W} nf={p_stack_2_mi2_Nf}
Xmi1 d g inet1 b sky130_fd_pr__pfet_01v8 L={p_stack_2_mi1_L} W={p_stack_2_mi1_W} nf={p_stack_2_mi1_Nf}
.ends p_stack_2

.subckt n_stack_4 d g s b
.param m=1
Xmi1 d g inet1 b sky130_fd_pr__nfet_01v8 L={n_stack_4_mi1_L} W={n_stack_4_mi1_W} nf={n_stack_4_mi1_Nf}
Xmi2 inet1 g inet2 b sky130_fd_pr__nfet_01v8 L={n_stack_4_mi2_L} W={n_stack_4_mi2_W} nf={n_stack_4_mi2_Nf}
Xmi3 inet2 g inet3 b sky130_fd_pr__nfet_01v8 L={n_stack_4_mi3_L} W={n_stack_4_mi3_W} nf={n_stack_4_mi3_Nf}
Xmi4 inet3 g s b sky130_fd_pr__nfet_01v8 L={n_stack_4_mi4_L} W={n_stack_4_mi4_W} nf={n_stack_4_mi4_Nf}
.ends n_stack_4

.subckt n_stack_2 d g s b
.param m=1
Xmi1 d g inet1 b sky130_fd_pr__nfet_01v8 L={n_stack_2_mi1_L} W={n_stack_2_mi1_W} nf={n_stack_2_mi1_Nf}
Xmi2 inet1 g s b sky130_fd_pr__nfet_01v8 L={n_stack_2_mi2_L} W={n_stack_2_mi2_W} nf={n_stack_2_mi2_Nf}
.ends n_stack_2

.subckt unity_gain_buffers vbias_an VDDA vo_hs vo_ls vref_hs vref_ls VSSA
xmn1 v_p1 v_p2 VSSA VSSA n_stack_4 m=4
xmn0 v_p2 v_p2 VSSA VSSA n_stack_4 m=4
xmn43 vo_ls v_p1 VSSA VSSA n_stack_2 m=2
xmn22 v_n1 vo_hs vcom_n VSSA n_stack_2 m=10
xmn23 v_n2 vref_hs vcom_n VSSA n_stack_2 m=10
xmn41 vbias4 vbias_an VSSA VSSA n_stack_4 m=2
xmn3 VSSA vbias_an VSSA VSSA n_stack_4 m=2
xmn2 vcom_n vbias_an VSSA VSSA n_stack_4 m=4
Xmmn42 vbias_m vbias_m vbias4 VSSA sky130_fd_pr__nfet_01v8 L={unity_gain_buffers_mmn42_L} W={unity_gain_buffers_mmn42_W} nf={unity_gain_buffers_mmn42_Nf} mult={unity_gain_buffers_mmn42_M} m={unity_gain_buffers_mmn42_M}
Xmmp33 vbias_m vbias_m vbias_n1 VDDA sky130_fd_pr__pfet_01v8 L={unity_gain_buffers_mmp33_L} W={unity_gain_buffers_mmp33_W} nf={unity_gain_buffers_mmp33_Nf} mult={unity_gain_buffers_mmp33_M} m={unity_gain_buffers_mmp33_M}
xmp10 vcom_p vbias_n1 VDDA VDDA p_stack_4 m=2
xmp8 v_p2 vo_ls vcom_p VDDA p_stack_2 m=10
xmp22 v_n2 v_n1 VDDA VDDA p_stack_4 m=4
xmp28 v_n1 v_n1 VDDA VDDA p_stack_4 m=4
xmp7 vo_hs v_n2 VDDA VDDA p_stack_2 m=2
xmp34 vbias_n1 vbias_n1 VDDA VDDA p_stack_4 m=2
xmp9 v_p1 vref_ls vcom_p VDDA p_stack_2 m=10
.ends unity_gain_buffers
