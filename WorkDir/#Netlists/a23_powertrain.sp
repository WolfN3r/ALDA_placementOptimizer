* converted from gpdk090 2026-12-15 (plans/remove_gpdk090_sky130_pdkjson.md §3)
* ============================================================
* Circuit : powertrain
* Source  : ALIGN analog layout examples
* File    : powertrain\powertrain.sp
* ============================================================
* Stats:
*   Subcircuits  : 1
*   Devices (M)  : 1
*   Device types : sky130_fd_pr__pfet_01v8_lvt
*   Passives     : 0 resistors, 0 capacitors
* Note: Converted from FinFET-style to CMOS-style netlist.
* SIZES CONVERTED 2026-07-10 scale=7.14286 source_L_ref=0.014um
*       Device/passive sizes are scaled from the real source-netlist values
*       (see marker above) -- not random placeholders.
* ============================================================

* --- DEVICE PARAMETERS ---
.param mmp0_L=0.35 mmp0_W=28.55 mmp0_Nf=8 mmp0_M=20


* --- CIRCUIT DEFINITION ---
.subckt powertrain VDDA vg vout
Xmmp0 vout vg VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={mmp0_L} W={mmp0_W} nf={mmp0_Nf} mult={mmp0_M} m={mmp0_M}
.ends powertrain
