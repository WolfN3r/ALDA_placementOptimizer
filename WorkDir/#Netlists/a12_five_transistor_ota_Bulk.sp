* converted from gpdk090 2026-12-15 (plans/remove_gpdk090_sky130_pdkjson.md §3)
* ============================================================
* Circuit : five_transistor_ota_Bulk
* Source  : ALIGN analog layout examples
* File    : five_transistor_ota_Bulk\five_transistor_ota_Bulk.sp
* ============================================================
* Stats:
*   Subcircuits  : 1
*   Devices (M)  : 5
*   Device types : sky130_fd_pr__nfet_01v8 sky130_fd_pr__pfet_01v8
*   Passives     : 0 resistors, 0 capacitors
* Note: Converted from FinFET-style to CMOS-style netlist.
* SIZES CONVERTED 2026-07-10 scale=7.14286 source_L_ref=0.014um
*       Device/passive sizes are scaled from the real source-netlist values
*       (see marker above) -- not random placeholders.
* ============================================================

* --- DEVICE PARAMETERS ---
.param mn1_W=2.85 mn1_L=0.45 mn1_Nf=2 mn1_M=24
.param mn2_W=2.85 mn2_L=0.45 mn2_Nf=2 mn2_M=16
.param mn3_W=2.85 mn3_L=0.45 mn3_Nf=2 mn3_M=16
.param mp4_W=2.85 mp4_L=0.45 mp4_Nf=2 mp4_M=4
.param mp5_W=2.85 mp5_L=0.45 mp5_Nf=2 mp5_M=4


* --- CIRCUIT DEFINITION ---
.subckt five_transistor_ota_Bulk vbias VSSA VDDA von vin vip
Xmn1 tail vbias VSSA VSSA sky130_fd_pr__nfet_01v8 L={mn1_L} W={mn1_W} nf={mn1_Nf} mult={mn1_M} m={mn1_M}
Xmn2 von vin tail VSSA sky130_fd_pr__nfet_01v8 L={mn2_L} W={mn2_W} nf={mn2_Nf} mult={mn2_M} m={mn2_M}
Xmn3 vop vip tail VSSA sky130_fd_pr__nfet_01v8 L={mn3_L} W={mn3_W} nf={mn3_Nf} mult={mn3_M} m={mn3_M}
Xmp4 von vop VDDA VDDA sky130_fd_pr__pfet_01v8 L={mp4_L} W={mp4_W} nf={mp4_Nf} mult={mp4_M} m={mp4_M}
Xmp5 vop vop VDDA VDDA sky130_fd_pr__pfet_01v8 L={mp5_L} W={mp5_W} nf={mp5_Nf} mult={mp5_M} m={mp5_M}
.ends five_transistor_ota_Bulk
