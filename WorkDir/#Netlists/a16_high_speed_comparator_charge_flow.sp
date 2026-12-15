* converted from gpdk090 2026-12-15 (plans/remove_gpdk090_sky130_pdkjson.md §3)
* ============================================================
* Circuit : high_speed_comparator_charge_flow
* Source  : ALIGN analog layout examples
* File    : high_speed_comparator_charge_flow\high_speed_comparator_charge_flow.sp
* ============================================================
* Stats:
*   Subcircuits  : 1
*   Devices (M)  : 15
*   Device types : sky130_fd_pr__nfet_01v8 sky130_fd_pr__pfet_01v8
*   Passives     : 0 resistors, 0 capacitors
* Note: Converted from FinFET-style to CMOS-style netlist.
* SIZES CONVERTED 2026-07-10 scale=7.14286 source_L_ref=0.014um
*       Device/passive sizes are scaled from the real source-netlist values
*       (see marker above) -- not random placeholders.
* ============================================================

* --- DEVICE PARAMETERS ---
.param mn0_W=42.85 mn0_Nf=2 mn0_L=0.15 mn0_M=8
.param mn1_W=42.85 mn1_Nf=2 mn1_L=0.15 mn1_M=16
.param mn2_W=42.85 mn2_Nf=2 mn2_L=0.15 mn2_M=16
.param mn3_W=42.85 mn3_Nf=2 mn3_L=0.15 mn3_M=8
.param mn4_W=42.85 mn4_Nf=2 mn4_L=0.15 mn4_M=8
.param mp5_W=42.85 mp5_Nf=2 mp5_L=0.15 mp5_M=4
.param mp6_W=42.85 mp6_Nf=2 mp6_L=0.15 mp6_M=4
.param mp7_W=42.85 mp7_Nf=2 mp7_L=0.15 mp7_M=1
.param mp8_W=42.85 mp8_Nf=2 mp8_L=0.15 mp8_M=1
.param mp9_W=42.85 mp9_Nf=2 mp9_L=0.15 mp9_M=1
.param mp10_W=42.85 mp10_Nf=2 mp10_L=0.15 mp10_M=1
.param mp11_W=42.85 mp11_Nf=2 mp11_L=0.15 mp11_M=1
.param mn13_W=42.85 mn13_Nf=2 mn13_L=0.15 mn13_M=1
.param mp12_W=42.85 mp12_Nf=2 mp12_L=0.15 mp12_M=1
.param mn14_W=42.85 mn14_Nf=2 mn14_L=0.15 mn14_M=1


* --- CIRCUIT DEFINITION ---
.subckt high_speed_comparator_charge_flow clk VDDA vin vip von vop VSSA

Xmn0 vcom clk VSSA VSSA sky130_fd_pr__nfet_01v8 L={mn0_L} W={mn0_W} nf={mn0_Nf} mult={mn0_M} m={mn0_M}

Xmn1 vin_d vin vcom VSSA sky130_fd_pr__nfet_01v8 L={mn1_L} W={mn1_W} nf={mn1_Nf} mult={mn1_M} m={mn1_M}
Xmn2 vip_d vip vcom VSSA sky130_fd_pr__nfet_01v8 L={mn2_L} W={mn2_W} nf={mn2_Nf} mult={mn2_M} m={mn2_M}

Xmn3 vin_o vip_o vin_d VSSA sky130_fd_pr__nfet_01v8 L={mn3_L} W={mn3_W} nf={mn3_Nf} mult={mn3_M} m={mn3_M}
Xmn4 vip_o vin_o vip_d VSSA sky130_fd_pr__nfet_01v8 L={mn4_L} W={mn4_W} nf={mn4_Nf} mult={mn4_M} m={mn4_M}

Xmp5 vin_o vip_o VDDA VDDA sky130_fd_pr__pfet_01v8 L={mp5_L} W={mp5_W} nf={mp5_Nf} mult={mp5_M} m={mp5_M}
Xmp6 vip_o vin_o VDDA VDDA sky130_fd_pr__pfet_01v8 L={mp6_L} W={mp6_W} nf={mp6_Nf} mult={mp6_M} m={mp6_M}

Xmp7 vin_d clk VDDA VDDA sky130_fd_pr__pfet_01v8 L={mp7_L} W={mp7_W} nf={mp7_Nf} mult={mp7_M} m={mp7_M}
Xmp8 vip_d clk VDDA VDDA sky130_fd_pr__pfet_01v8 L={mp8_L} W={mp8_W} nf={mp8_Nf} mult={mp8_M} m={mp8_M}

Xmp9 vin_o clk VDDA VDDA sky130_fd_pr__pfet_01v8 L={mp9_L} W={mp9_W} nf={mp9_Nf} mult={mp9_M} m={mp9_M}
Xmp10 vip_o clk VDDA VDDA sky130_fd_pr__pfet_01v8 L={mp10_L} W={mp10_W} nf={mp10_Nf} mult={mp10_M} m={mp10_M}

Xmp11 vop vip_o VDDA VDDA sky130_fd_pr__pfet_01v8 L={mp11_L} W={mp11_W} nf={mp11_Nf} mult={mp11_M} m={mp11_M}
Xmn13 vop vip_o VSSA VSSA sky130_fd_pr__nfet_01v8 L={mn13_L} W={mn13_W} nf={mn13_Nf} mult={mn13_M} m={mn13_M}

Xmp12 von vin_o VDDA VDDA sky130_fd_pr__pfet_01v8 L={mp12_L} W={mp12_W} nf={mp12_Nf} mult={mp12_M} m={mp12_M}
Xmn14 von vin_o VSSA VSSA sky130_fd_pr__nfet_01v8 L={mn14_L} W={mn14_W} nf={mn14_Nf} mult={mn14_M} m={mn14_M}

.ends high_speed_comparator_charge_flow
