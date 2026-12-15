* converted from gpdk090 2026-12-15 (plans/remove_gpdk090_sky130_pdkjson.md §3)
* ============================================================
* Circuit : common_source
* Source  : ALIGN analog layout examples
* File    : common_source\common_source.sp
* ============================================================
* Stats:
*   Subcircuits  : 1
*   Devices (M)  : 2
*   Device types : sky130_fd_pr__nfet_01v8 sky130_fd_pr__pfet_01v8
*   Passives     : 0 resistors, 0 capacitors
* Note: Converted from FinFET-style to CMOS-style netlist.
* SIZES CONVERTED 2026-07-10 scale=7.14286 source_L_ref=0.014um
*       Device/passive sizes are scaled from the real source-netlist values
*       (see marker above) -- not random placeholders.
* ============================================================

* --- DEVICE PARAMETERS ---
.param mp0_W=4 mp0_Nf=2 mp0_M=4
.param mn0_W=4 mn0_Nf=2 mn0_M=4


* --- CIRCUIT DEFINITION ---
.subckt common_source vin vop VDDA VSSA
Xmp0 vop vop VDDA VDDA sky130_fd_pr__pfet_01v8 W={mp0_W} nf={mp0_Nf} mult={mp0_M} m={mp0_M}
Xmn0 vop vin VSSA VSSA sky130_fd_pr__nfet_01v8 W={mn0_W} nf={mn0_Nf} mult={mn0_M} m={mn0_M}
.ends common_source
