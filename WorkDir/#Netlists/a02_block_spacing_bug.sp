* converted from gpdk090 2026-12-15 (plans/remove_gpdk090_sky130_pdkjson.md §3)
* ============================================================
* Circuit : block_spacing_bug
* Source  : ALIGN analog layout examples
* File    : block_spacing_bug\block_spacing_bug.sp
* ============================================================
* Stats:
*   Subcircuits  : 1
*   Devices (M)  : 3
*   Device types : sky130_fd_pr__nfet_01v8
*   Passives     : 0 resistors, 0 capacitors
* Note: Converted from FinFET-style to CMOS-style netlist.
* SIZES CONVERTED 2026-07-10 scale=7.14286 source_L_ref=0.014um
*       Device/passive sizes are scaled from the real source-netlist values
*       (see marker above) -- not random placeholders.
* ============================================================

* --- DEVICE PARAMETERS ---
.param mn1_L=0.15 mn1_W=28.55 mn1_Nf=2 mn1_M=16
.param mn2_L=0.15 mn2_W=28.55 mn2_Nf=2 mn2_M=16
.param mn3_L=0.15 mn3_W=28.55 mn3_Nf=2 mn3_M=16


* --- CIRCUIT DEFINITION ---
.subckt block_spacing_bug VSSA vin vip vin1 tail
Xmn1 von vin tail VSSA sky130_fd_pr__nfet_01v8 L={mn1_L} W={mn1_W} nf={mn1_Nf} mult={mn1_M} m={mn1_M}
Xmn2 vop vip tail VSSA sky130_fd_pr__nfet_01v8 L={mn2_L} W={mn2_W} nf={mn2_Nf} mult={mn2_M} m={mn2_M}
Xmn3 tail vin1 VSSA VSSA sky130_fd_pr__nfet_01v8 L={mn3_L} W={mn3_W} nf={mn3_Nf} mult={mn3_M} m={mn3_M}
.ends block_spacing_bug
