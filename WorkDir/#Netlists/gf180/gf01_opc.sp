* ============================================================
* Circuit : OPC (two-stage op-amp, gf180mcuD)
* Source  : the user's GF_testingSpice/OPC.spice (2026-12-13)
* Changed : XC1 cap_mim_1f0fF -> cap_mim_2f0_m4m5_noshield: the generic MIM name names no
*           metal pair, so no pCell draws it (plan pce_model_devices.md Q11)
* ============================================================
.subckt OPC vdd vss VIN VIP OUT Bias
MPM0 Stage1 net3 vdd vdd pfet_03v3 L=4.8u W=4u nf=1 m=2
MPM1 net3 net3 vdd vdd pfet_03v3 L=4.8u W=4u nf=1 m=2
MPM2 OUT Stage1 vdd vdd pfet_03v3 L=0.28u W=0.28u nf=1 m=2
MNM0 net1 Bias vss vss nfet_03v3 L=5u W=1u nf=1 m=2
MNM3 OUT Bias vss vss nfet_03v3 L=5u W=1u nf=1 m=6
MNM1 net3 VIN net1 vss nfet_03v3 L=9.6u W=7.2u nf=1 m=2
MNM2 Stage1 VIP net1 vss nfet_03v3 L=9.6u W=7.2u nf=1 m=2
XC1 mc OUT cap_mim_2f0_m4m5_noshield c_width=20e-6 c_length=20e-6 m=2
XR1 net4 Stage1 vss ppolyf_u_1k r_width=1e-6 r_length=25e-6 m=2
XR2 mc net4 vss ppolyf_u_1k r_width=1e-6 r_length=25e-6 m=2
.ends
