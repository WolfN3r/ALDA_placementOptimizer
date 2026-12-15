* converted from gpdk090 2026-12-15 (plans/remove_gpdk090_sky130_pdkjson.md §3)
* ============================================================
* Circuit : buffer
* Source  : ALIGN analog layout examples
* File    : buffer\buffer.sp
* ============================================================
* Stats:
*   Subcircuits  : 1
*   Devices (M)  : 4
*   Device types : sky130_fd_pr__nfet_01v8 sky130_fd_pr__pfet_01v8
*   Passives     : 0 resistors, 0 capacitors
* Note: Converted from FinFET-style to CMOS-style netlist.
* SIZES CONVERTED 2026-07-10 scale=7.14286 source_L_ref=0.014um
*       Device/passive sizes are scaled from the real source-netlist values
*       (see marker above) -- not random placeholders.
* ============================================================

* --- DEVICE PARAMETERS ---
.param mp1_L=0.15 mp1_W=42.85 mp1_Nf=2
.param mn1_L=0.15 mn1_W=42.85 mn1_Nf=2
.param mp2_L=0.15 mp2_W=85.7 mp2_Nf=2
.param mn2_L=0.15 mn2_W=85.7 mn2_Nf=4


* --- CIRCUIT DEFINITION ---
.subckt buffer vin vout VDDA VSSA
Xmp1 vxx vin VDDA VDDA sky130_fd_pr__pfet_01v8 L={mp1_L} W={mp1_W} nf={mp1_Nf}
Xmn1 vxx vin VSSA VSSA sky130_fd_pr__nfet_01v8 L={mn1_L} W={mn1_W} nf={mn1_Nf}
Xmp2 vout vxx VDDA VDDA sky130_fd_pr__pfet_01v8 L={mp2_L} W={mp2_W} nf={mp2_Nf}
Xmn2 vout vxx VSSA VSSA sky130_fd_pr__nfet_01v8 L={mn2_L} W={mn2_W} nf={mn2_Nf}
.ends buffer
