* converted from gpdk090 2026-12-15 (plans/remove_gpdk090_sky130_pdkjson.md §3)
* ============================================================
* Circuit : vco_dtype_12_hierarchical_res_constrained
* Source  : ALIGN analog layout examples
* File    : vco_dtype_12_hierarchical_res_constrained\vco_dtype_12_hierarchical_res_constrained.sp
* ============================================================
* Stats:
*   Subcircuits  : 6
*   Devices (M)  : 14
*   Device types : sky130_fd_pr__nfet_01v8_lvt sky130_fd_pr__pfet_01v8_lvt sky130_fd_pr__res_xhigh_po_0p35
*   Passives     : 14 resistors, 0 capacitors
* Note: Converted from FinFET-style to CMOS-style netlist.
* SIZES CONVERTED 2026-07-10 scale=7.14286 source_L_ref=0.014um
*       Device/passive sizes are scaled from the real source-netlist values
*       (see marker above) -- not random placeholders.
* ============================================================

* --- DEVICE PARAMETERS ---
.param diff2sing_v1_MP2_M=1 diff2sing_v1_MP2_L=0.35
.param diff2sing_v1_MP5_M=1 diff2sing_v1_MP5_L=0.35
.param diff2sing_v1_MP1_M=1 diff2sing_v1_MP1_L=0.35
.param diff2sing_v1_MP4_M=1 diff2sing_v1_MP4_L=0.35
.param diff2sing_v1_MP0_M=1 diff2sing_v1_MP0_L=0.35
.param diff2sing_v1_MP3_M=1 diff2sing_v1_MP3_L=0.35
.param diff2sing_v1_MN1_M=1 diff2sing_v1_MN1_L=0.15
.param diff2sing_v1_MN3_M=1 diff2sing_v1_MN3_L=0.15
.param diff2sing_v1_MN0_M=1 diff2sing_v1_MN0_L=0.15
.param diff2sing_v1_MN2_M=1 diff2sing_v1_MN2_L=0.15
.param three_terminal_inv_MN34_M=1 three_terminal_inv_MN34_L=0.15
.param three_terminal_inv_MN33_M=1 three_terminal_inv_MN33_L=0.15
.param three_terminal_inv_MP34_M=1 three_terminal_inv_MP34_L=0.35
.param three_terminal_inv_MP33_M=1 three_terminal_inv_MP33_L=0.35


* --- CIRCUIT DEFINITION ---
* 
.param nfin=14 rres=2k lastt=60n fin_n_diff2sing=12 fin_p_diff2sing=12 width_n_diff2sing=10 width_p_diff2sing=16 fin_n_vco_type_2=12 fin_p_vco_type_2=12 fnnn=36 fppp=8 VDD=0.8 VBIAS=0.7 wpppn=1 wnnn=1

* Library name: CAD_modules
* Cell name: diff2sing_v1
* View name: schematic
.subckt diff2sing_v1 VDDA VSSA in1 in2 o
.param _ar0=1 _ar1=1 _ar2=1 _ar3=1
    XMP2 net3 VSSA net1 VDDA sky130_fd_pr__pfet_01v8_lvt L={diff2sing_v1_MP2_L} W=_ar0 nf=_ar1 mult={diff2sing_v1_MP2_M} m={diff2sing_v1_MP2_M}
    XMP5 net1 VSSA VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={diff2sing_v1_MP5_L} W=_ar0 nf=_ar1 mult={diff2sing_v1_MP5_M} m={diff2sing_v1_MP5_M}
    XMP1 o in2 net2 VDDA sky130_fd_pr__pfet_01v8_lvt L={diff2sing_v1_MP1_L} W=_ar0 nf=_ar1 mult={diff2sing_v1_MP1_M} m={diff2sing_v1_MP1_M}
    XMP4 net2 in2 net3 VDDA sky130_fd_pr__pfet_01v8_lvt L={diff2sing_v1_MP4_L} W=_ar0 nf=_ar1 mult={diff2sing_v1_MP4_M} m={diff2sing_v1_MP4_M}
    XMP0 net8 in1 net4 VDDA sky130_fd_pr__pfet_01v8_lvt L={diff2sing_v1_MP0_L} W=_ar0 nf=_ar1 mult={diff2sing_v1_MP0_M} m={diff2sing_v1_MP0_M}
    XMP3 net4 in1 net3 VDDA sky130_fd_pr__pfet_01v8_lvt L={diff2sing_v1_MP3_L} W=_ar0 nf=_ar1 mult={diff2sing_v1_MP3_M} m={diff2sing_v1_MP3_M}
    XMN1 net8 net8 net5 VSSA sky130_fd_pr__nfet_01v8_lvt L={diff2sing_v1_MN1_L} W=_ar2 nf=_ar3 mult={diff2sing_v1_MN1_M} m={diff2sing_v1_MN1_M}
    XMN3 net5 net8 VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={diff2sing_v1_MN3_L} W=_ar2 nf=_ar3 mult={diff2sing_v1_MN3_M} m={diff2sing_v1_MN3_M}
    XMN0 o net8 net6 VSSA sky130_fd_pr__nfet_01v8_lvt L={diff2sing_v1_MN0_L} W=_ar2 nf=_ar3 mult={diff2sing_v1_MN0_M} m={diff2sing_v1_MN0_M}
    XMN2 net6 net8 VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={diff2sing_v1_MN2_L} W=_ar2 nf=_ar3 mult={diff2sing_v1_MN2_M} m={diff2sing_v1_MN2_M}
.ends diff2sing_v1

.subckt three_terminal_inv VDDA VSSA VBIAS VIN VOUT
.param _ar0=1 _ar1=1 _ar2=1 _ar3=1 _ar4=1 _ar5=1
    XMN34 VOUT VIN net1 VSSA sky130_fd_pr__nfet_01v8_lvt L={three_terminal_inv_MN34_L} W=_ar0 nf=_ar2 mult={three_terminal_inv_MN34_M} m={three_terminal_inv_MN34_M}
    XMN33 net1 VIN VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={three_terminal_inv_MN33_L} W=_ar0 nf=_ar2 mult={three_terminal_inv_MN33_M} m={three_terminal_inv_MN33_M}
    XMP34 VOUT VBIAS net2 VDDA sky130_fd_pr__pfet_01v8_lvt L={three_terminal_inv_MP34_L} W=_ar3 nf=_ar4 mult={three_terminal_inv_MP34_M} m={three_terminal_inv_MP34_M}
    XMP33 net2 VBIAS VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={three_terminal_inv_MP33_L} W=_ar3 nf=_ar4 mult={three_terminal_inv_MP33_M} m={three_terminal_inv_MP33_M}
.ends three_terminal_inv
* End of subcircuit definition.

* Library name: CAD_modules
* Cell name: VCO_type2_12
* View name: schematic
.subckt VCO_type2_65 VDDA VSSA o<1> o<2> o<3> o<4> o<5> o<6> o<7> o<8> op<1> VBIAS
.param _ar0=1 _ar1=1 _ar2=1 _ar3=1 _ar4=1 _ar5=1
    xI1<1> VDDA VSSA VBIAS o<1> o<2> three_terminal_inv _ar0=_ar0 _ar1=_ar1 _ar2=_ar2 _ar3=_ar3 _ar4=_ar4 _ar5=_ar5
    xI1<2> VDDA VSSA VBIAS o<2> o<3> three_terminal_inv _ar0=_ar0 _ar1=_ar1 _ar2=_ar2 _ar3=_ar3 _ar4=_ar4 _ar5=_ar5
    xI1<3> VDDA VSSA VBIAS o<3> o<4> three_terminal_inv _ar0=_ar0 _ar1=_ar1 _ar2=_ar2 _ar3=_ar3 _ar4=_ar4 _ar5=_ar5
    xI1<4> VDDA VSSA VBIAS o<4> o<5> three_terminal_inv _ar0=_ar0 _ar1=_ar1 _ar2=_ar2 _ar3=_ar3 _ar4=_ar4 _ar5=_ar5
    xI1<5> VDDA VSSA VBIAS o<5> o<6> three_terminal_inv _ar0=_ar0 _ar1=_ar1 _ar2=_ar2 _ar3=_ar3 _ar4=_ar4 _ar5=_ar5
    xI1<6> VDDA VSSA VBIAS o<6> o<7> three_terminal_inv _ar0=_ar0 _ar1=_ar1 _ar2=_ar2 _ar3=_ar3 _ar4=_ar4 _ar5=_ar5
    xI1<7> VDDA VSSA VBIAS o<7> o<8> three_terminal_inv _ar0=_ar0 _ar1=_ar1 _ar2=_ar2 _ar3=_ar3 _ar4=_ar4 _ar5=_ar5
    xI1<8> VDDA VSSA VBIAS o<8> op<1> three_terminal_inv _ar0=_ar0 _ar1=_ar1 _ar2=_ar2 _ar3=_ar3 _ar4=_ar4 _ar5=_ar5
.ends VCO_type2_65
* End of subcircuit definition.

.subckt vco_res on<1> on<2> on<3> on<4> on<5> on<6> on<7> on<8> op<1> op<2> op<3> op<4> op<5> op<6> op<7> op<8>
    XR0<1> op<1> on<2> VSS sky130_fd_pr__res_xhigh_po_0p35 L=0.875 mult=1 m=1
    XR0<2> op<2> on<3> VSS sky130_fd_pr__res_xhigh_po_0p35 L=0.875 mult=1 m=1
    XR0<3> op<3> on<4> VSS sky130_fd_pr__res_xhigh_po_0p35 L=0.875 mult=1 m=1
    XR0<4> op<4> on<5> VSS sky130_fd_pr__res_xhigh_po_0p35 L=0.875 mult=1 m=1
    XR0<5> op<5> on<6> VSS sky130_fd_pr__res_xhigh_po_0p35 L=0.875 mult=1 m=1
    XR0<6> op<6> on<7> VSS sky130_fd_pr__res_xhigh_po_0p35 L=0.875 mult=1 m=1
    XR0<7> op<7> on<8> VSS sky130_fd_pr__res_xhigh_po_0p35 L=0.875 mult=1 m=1
    XR1<1> on<1> op<2> VSS sky130_fd_pr__res_xhigh_po_0p35 L=0.875 mult=1 m=1
    XR1<2> on<2> op<3> VSS sky130_fd_pr__res_xhigh_po_0p35 L=0.875 mult=1 m=1
    XR1<3> on<3> op<4> VSS sky130_fd_pr__res_xhigh_po_0p35 L=0.875 mult=1 m=1
    XR1<4> on<4> op<5> VSS sky130_fd_pr__res_xhigh_po_0p35 L=0.875 mult=1 m=1
    XR1<5> on<5> op<6> VSS sky130_fd_pr__res_xhigh_po_0p35 L=0.875 mult=1 m=1
    XR1<6> on<6> op<7> VSS sky130_fd_pr__res_xhigh_po_0p35 L=0.875 mult=1 m=1
    XR1<7> on<7> op<8> VSS sky130_fd_pr__res_xhigh_po_0p35 L=0.875 mult=1 m=1
.ends vco_res

.subckt vco_buffer_amp VDDA VSSA oo<1> oo<2> oo<3> oo<4> oo<5> oo<6> oo<7> oo<8> on<1> on<2> on<3> on<4> on<5> on<6> on<7> on<8> op<1> op<2> op<3> op<4> op<5> op<6> op<7> op<8>
    xI6<1> VDDA VSSA on<1> op<1> oo<1> diff2sing_v1 _ar0=fin_p_diff2sing _ar1=width_p_diff2sing _ar2=fin_n_diff2sing _ar3=width_n_diff2sing
    xI6<2> VDDA VSSA on<2> op<2> oo<2> diff2sing_v1 _ar0=fin_p_diff2sing _ar1=width_p_diff2sing _ar2=fin_n_diff2sing _ar3=width_n_diff2sing
    xI6<3> VDDA VSSA on<3> op<3> oo<3> diff2sing_v1 _ar0=fin_p_diff2sing _ar1=width_p_diff2sing _ar2=fin_n_diff2sing _ar3=width_n_diff2sing
    xI6<4> VDDA VSSA on<4> op<4> oo<4> diff2sing_v1 _ar0=fin_p_diff2sing _ar1=width_p_diff2sing _ar2=fin_n_diff2sing _ar3=width_n_diff2sing
    xI6<5> VDDA VSSA on<5> op<5> oo<5> diff2sing_v1 _ar0=fin_p_diff2sing _ar1=width_p_diff2sing _ar2=fin_n_diff2sing _ar3=width_n_diff2sing
    xI6<6> VDDA VSSA on<6> op<6> oo<6> diff2sing_v1 _ar0=fin_p_diff2sing _ar1=width_p_diff2sing _ar2=fin_n_diff2sing _ar3=width_n_diff2sing
    xI6<7> VDDA VSSA on<7> op<7> oo<7> diff2sing_v1 _ar0=fin_p_diff2sing _ar1=width_p_diff2sing _ar2=fin_n_diff2sing _ar3=width_n_diff2sing
    xI6<8> VDDA VSSA on<8> op<8> oo<8> diff2sing_v1 _ar0=fin_p_diff2sing _ar1=width_p_diff2sing _ar2=fin_n_diff2sing _ar3=width_n_diff2sing
.ends vco_buffer_amp

* Main body of circuit:
.subckt vco_dtype_12_hierarchical_res_constrained VDDA VSSA vbias oo<1> oo<2> oo<3> oo<4> oo<5> oo<6> oo<7> oo<8> on<1> on<2> on<3> on<4> on<5> on<6> on<7> on<8> op<1> op<2> op<3> op<4> op<5> op<6> op<7> op<8>

xI1 VDDA VSSA op<1> op<2> op<3> op<4> op<5> op<6> op<7> op<8> on<1> vbias VCO_type2_65 _ar0=fin_n_vco_type_2 _ar1=wnnn _ar2=fnnn _ar3=fin_p_vco_type_2 _ar4=fppp _ar5=wpppn

xI0 VDDA VSSA on<1> on<2> on<3> on<4> on<5> on<6> on<7> on<8> op<1> vbias VCO_type2_65 _ar0=fin_n_vco_type_2 _ar1=wnnn _ar2=fnnn _ar3=fin_p_vco_type_2 _ar4=fppp _ar5=wpppn

xI2 on<1> on<2> on<3> on<4> on<5> on<6> on<7> on<8> op<1> op<2> op<3> op<4> op<5> op<6> op<7> op<8> vco_res

xI3 VDDA VSSA oo<1> oo<2> oo<3> oo<4> oo<5> oo<6> oo<7> oo<8> on<1> on<2> on<3> on<4> on<5> on<6> on<7> on<8> op<1> op<2> op<3> op<4> op<5> op<6> op<7> op<8> vco_buffer_amp
.ends vco_dtype_12_hierarchical_res_constrained
