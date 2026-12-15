* converted from gpdk090 2026-12-15 (plans/remove_gpdk090_sky130_pdkjson.md §3)
* ============================================================
* Circuit : comparator1
* Source  : ALIGN analog layout examples
* File    : comparator1\comparator1.sp
* ============================================================
* Stats:
*   Subcircuits  : 6
*   Devices (M)  : 19
*   Device types : sky130_fd_pr__nfet_01v8 sky130_fd_pr__pfet_01v8
*   Passives     : 0 resistors, 0 capacitors
* Note: Converted from FinFET-style to CMOS-style netlist.
* SIZES CONVERTED 2026-07-10 scale=7.14286 source_L_ref=0.014um
*       Device/passive sizes are scaled from the real source-netlist values
*       (see marker above) -- not random placeholders.
* ============================================================

* --- DEVICE PARAMETERS ---
.param INVERTER_1_m0_M=1 INVERTER_1_m0_L=0.15 INVERTER_1_m0_W=14.3
.param INVERTER_1_m1_M=1 INVERTER_1_m1_L=0.15 INVERTER_1_m1_W=21.45
.param INVERTER_2_m0_M=1 INVERTER_2_m0_L=0.15 INVERTER_2_m0_W=28.55
.param INVERTER_2_m1_M=1 INVERTER_2_m1_L=0.15 INVERTER_2_m1_W=42.85
.param NAND_1_m1_M=1 NAND_1_m1_L=0.15 NAND_1_m1_W=28.55
.param NAND_1_m3_M=1 NAND_1_m3_L=0.15 NAND_1_m3_W=28.55
.param NAND_1_m4_M=1 NAND_1_m4_L=0.15 NAND_1_m4_W=42.85
.param comparator_m0_M=1 comparator_m0_L=0.15 comparator_m0_W=28.55
.param comparator_m1_M=1 comparator_m1_L=0.15 comparator_m1_W=28.55
.param comparator_m2_M=1 comparator_m2_L=0.15 comparator_m2_W=28.55
.param comparator_m3_M=1 comparator_m3_L=0.15 comparator_m3_W=28.55
.param comparator_m4_M=1 comparator_m4_L=0.15 comparator_m4_W=28.55
.param comparator_m5_M=1 comparator_m5_L=0.15 comparator_m5_W=28.55
.param comparator_m6_M=1 comparator_m6_L=0.15 comparator_m6_W=28.55
.param comparator_m7_M=1 comparator_m7_L=0.15 comparator_m7_W=28.55
.param comparator_m8_M=1 comparator_m8_L=0.15 comparator_m8_W=42.85
.param comparator_m9_M=1 comparator_m9_L=0.15 comparator_m9_W=42.85
.param comparator_m10_M=1 comparator_m10_L=0.15 comparator_m10_W=42.85
.param comparator_m11_M=1 comparator_m11_L=0.15 comparator_m11_W=42.85


* --- CIRCUIT DEFINITION ---
.param fck1=2 fck2=2 finnn=2 fninv=4 fpinv=4 fprst=4 fttt=4 fout1=1 fout2=2 frdynand=2 fckbuf1_seq=2 frstbuf1_compckgen=1 fpinn_latch_M=4 fpinn_latch_L=2 bit_M_Latch=2 bit_L_Latch=4
.param fs=1G vos=100u VCM=400m VDD=0.8

.subckt INVERTER_1 A VDDA VSSA Z
.param _par0=1 _par1=1
    Xm0 Z A VSSA VSSA sky130_fd_pr__nfet_01v8 L={INVERTER_1_m0_L} W={INVERTER_1_m0_W} nf=_par0 mult={INVERTER_1_m0_M} m={INVERTER_1_m0_M}
    Xm1 Z A VDDA VDDA sky130_fd_pr__pfet_01v8 L={INVERTER_1_m1_L} W={INVERTER_1_m1_W} nf=_par1 mult={INVERTER_1_m1_M} m={INVERTER_1_m1_M}
.ends INVERTER_1

.subckt INVERTER_2 A VDDA VSSA Z
.param _par0=1 _par1=1
    Xm0 Z A VSSA VSSA sky130_fd_pr__nfet_01v8 L={INVERTER_2_m0_L} W={INVERTER_2_m0_W} nf=_par0 mult={INVERTER_2_m0_M} m={INVERTER_2_m0_M}
    Xm1 Z A VDDA VDDA sky130_fd_pr__pfet_01v8 L={INVERTER_2_m1_L} W={INVERTER_2_m1_W} nf=_par1 mult={INVERTER_2_m1_M} m={INVERTER_2_m1_M}
.ends INVERTER_2
* End of subcircuit definition.

.subckt NAND_1 A B Z VDDA VSSA
.param fingern=1 fppp=1
    Xm1 Z A net47 VSSA sky130_fd_pr__nfet_01v8 L={NAND_1_m1_L} W={NAND_1_m1_W} nf=fingern mult={NAND_1_m1_M} m={NAND_1_m1_M}
    Xm3 net47 B VSSA VSSA sky130_fd_pr__nfet_01v8 L={NAND_1_m3_L} W={NAND_1_m3_W} nf=fingern mult={NAND_1_m3_M} m={NAND_1_m3_M}
    Xm4 Z B VDDA VDDA sky130_fd_pr__pfet_01v8 L={NAND_1_m4_L} W={NAND_1_m4_W} nf=fppp mult={NAND_1_m4_M} m={NAND_1_m4_M}
.ends NAND_1

.subckt NAND A B VDDA VSSA Z
.param fingern=1 fppp=1
xI0 A B Z VDDA VSSA NAND_1 fingern=fingern fppp=fppp
xI1 B A Z VDDA VSSA NAND_1 fingern=fingern fppp=fppp
.ends NAND

.subckt comparator AN AP BN BP CKi ON OP RDY VDDA VSSA oCK
.param _par0=2 _par1=2 _par2=2 _par3=2 _par4=2 _par5=2 _par6=2 _par7=2
    Xm0 OP ON net65 VSSA sky130_fd_pr__nfet_01v8 L={comparator_m0_L} W={comparator_m0_W} nf=_par0 mult={comparator_m0_M} m={comparator_m0_M}
    Xm1 ON OP net61 VSSA sky130_fd_pr__nfet_01v8 L={comparator_m1_L} W={comparator_m1_W} nf=_par0 mult={comparator_m1_M} m={comparator_m1_M}
    Xm2 net65 BN net67 VSSA sky130_fd_pr__nfet_01v8 L={comparator_m2_L} W={comparator_m2_W} nf=_par1 mult={comparator_m2_M} m={comparator_m2_M}
    Xm3 net67 oCK VSSA VSSA sky130_fd_pr__nfet_01v8 L={comparator_m3_L} W={comparator_m3_W} nf=_par2 mult={comparator_m3_M} m={comparator_m3_M}
    Xm4 net61 BP net67 VSSA sky130_fd_pr__nfet_01v8 L={comparator_m4_L} W={comparator_m4_W} nf=_par1 mult={comparator_m4_M} m={comparator_m4_M}
    Xm5 net65 AN net60 VSSA sky130_fd_pr__nfet_01v8 L={comparator_m5_L} W={comparator_m5_W} nf=_par1 mult={comparator_m5_M} m={comparator_m5_M}
    Xm6 net60 oCK VSSA VSSA sky130_fd_pr__nfet_01v8 L={comparator_m6_L} W={comparator_m6_W} nf=_par2 mult={comparator_m6_M} m={comparator_m6_M}
    Xm7 net61 AP net60 VSSA sky130_fd_pr__nfet_01v8 L={comparator_m7_L} W={comparator_m7_W} nf=_par1 mult={comparator_m7_M} m={comparator_m7_M}
    Xm8 OP oCK VDDA VDDA sky130_fd_pr__pfet_01v8 L={comparator_m8_L} W={comparator_m8_W} nf=_par3 mult={comparator_m8_M} m={comparator_m8_M}
    Xm9 ON oCK VDDA VDDA sky130_fd_pr__pfet_01v8 L={comparator_m9_L} W={comparator_m9_W} nf=_par3 mult={comparator_m9_M} m={comparator_m9_M}
    Xm10 OP ON VDDA VDDA sky130_fd_pr__pfet_01v8 L={comparator_m10_L} W={comparator_m10_W} nf=_par4 mult={comparator_m10_M} m={comparator_m10_M}
    Xm11 ON OP VDDA VDDA sky130_fd_pr__pfet_01v8 L={comparator_m11_L} W={comparator_m11_W} nf=_par4 mult={comparator_m11_M} m={comparator_m11_M}
    xI5 CKi VDDA VSSA net019 INVERTER_1 _par0=_par5 _par1=_par5
    xI4 net019 VDDA VSSA oCK INVERTER_2 _par0=_par6 _par1=_par6
    xI2 OP ON VDDA VSSA RDY NAND fingern=_par7 fppp=_par7
.ends comparator
* End of subcircuit definition.

.subckt comparator1 AN AP BN BP CKi ON OP RDY VDDA VSSA oCK
xI1 AN AP BN BP CKi ON OP RDY VDDA VSSA oCK comparator _par0=fninv _par1=finnn _par2=fttt _par3=fprst _par4=fpinv _par5=fck1 _par6=fck2 _par7=frdynand
.ends comparator1
