* converted from gpdk090 2026-12-15 (plans/remove_gpdk090_sky130_pdkjson.md §3)
* ============================================================
* Circuit : ring_oscillator
* Source  : ALIGN analog layout examples
* File    : ring_oscillator\ring_oscillator.sp
* ============================================================
* Stats:
*   Subcircuits  : 2
*   Devices (M)  : 2
*   Device types : sky130_fd_pr__nfet_01v8 sky130_fd_pr__pfet_01v8
*   Passives     : 0 resistors, 0 capacitors
* Note: Converted from FinFET-style to CMOS-style netlist.
* SIZES CONVERTED 2026-07-10 scale=7.14286 source_L_ref=0.014um
*       Device/passive sizes are scaled from the real source-netlist values
*       (see marker above) -- not random placeholders.
* ============================================================

* --- DEVICE PARAMETERS ---
.param ring_oscillator_stage_mp0_W=14.3 ring_oscillator_stage_mp0_L=0.3 ring_oscillator_stage_mp0_M=1 ring_oscillator_stage_mp0_Nf=4
.param ring_oscillator_stage_mn0_W=14.3 ring_oscillator_stage_mn0_L=0.3 ring_oscillator_stage_mn0_M=1 ring_oscillator_stage_mn0_Nf=4


* --- CIRCUIT DEFINITION ---
.subckt ring_oscillator_stage vi vo VSSA VDDA vctl
Xmp0 vo vi vctl VDDA sky130_fd_pr__pfet_01v8 L={ring_oscillator_stage_mp0_L} W={ring_oscillator_stage_mp0_W} nf={ring_oscillator_stage_mp0_Nf} mult={ring_oscillator_stage_mp0_M} m={ring_oscillator_stage_mp0_M}
Xmn0 vo vi VSSA VSSA sky130_fd_pr__nfet_01v8 L={ring_oscillator_stage_mn0_L} W={ring_oscillator_stage_mn0_W} nf={ring_oscillator_stage_mn0_Nf} mult={ring_oscillator_stage_mn0_M} m={ring_oscillator_stage_mn0_M}
.ends ring_oscillator_stage

.subckt ring_oscillator vctl vo VDDA VSSA
xi0 vo n1 VSSA VDDA vctl ring_oscillator_stage
xi1 n1 n2 VSSA VDDA vctl ring_oscillator_stage
xi2 n2 n3 VSSA VDDA vctl ring_oscillator_stage
xi3 n3 n4 VSSA VDDA vctl ring_oscillator_stage
xi4 n4 vo VSSA VDDA vctl ring_oscillator_stage
.ends ring_oscillator
