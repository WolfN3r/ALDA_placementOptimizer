* ============================================================
* Circuit : OTA_vbgen (bandgap-style bias generator with OTA, gf180mcuD)
* Source  : the user's GF_testingSpice (2026-12-13): subckt OTA_vbgen of VBgen_OTA_tb.spice
*           + the .params of vbgen_ota.cir (inlined for its .include)
* Changed : testbench, analysis and model lines dropped; .params written as .param name=value
*           (the reader takes .param only); every ppolyf_u_1k longer than 100 um (the pCell's
*           r_length range end) split into equal series segments <= 100 um, nets <inst>_s<i>
*           (plan pce_model_devices.md Q12): XR1/XR2 198.65, XR3 158.62, XR4 120,
*           XRSENSE/XRPULLUP 1000 um
* ============================================================
.param pl=0.8u
.param pw=3u
.param pm=2
.param pl_o=0.8u
.param pw_o=3u
.param pm_o=2
.param q2n=8
.param pl9=0.8u
.param pw9=1u
.param pm9=2
.param pl13=0.8u
.param pw13=3u
.param pm13=2
.param r1w=1u
.param r1l=198.65u
.param r3w=1u
.param r3l=158.62u
.param row=1u
.param rol=98.575u
.param rstw=1u
.param rstl=120u
.param rotw=1u
.param rotl=80u
.param nl_st=2u
.param nw_st=1u
.param nm_st=2
.param pl_ot=0.8u
.param pw_ot=1u
.param pm_ot=2
.param nl_ot=2u
.param nw_ot=1u
.param nm_ot=2
.param nl_dis=0.8u
.param nw_dis=1u
.param nm_dis=1
.param nl_kick=0.8u
.param nw_kick=10u
.param nm_kick=1
.param pl_sense=0.8u
.param pw_sense=1u
.param pm_sense=1
.param rsensew=1u
.param rsensel=500u
.param rupw=1u
.param rupl=1000u
.subckt OTA_vbgen vdd vss vb1v2
*.iopin vdd
*.iopin vss
*.iopin vb1v2
XM2 vy vg vdd vdd pfet_03v3 L={pl} W={pw} nf=1 ad='int((nf+1)/2) * W/nf * 0.18u' as='int((nf+2)/2) * W/nf * 0.18u' pd='2*int((nf+1)/2) * (W/nf + 0.18u)' ps='2*int((nf+2)/2) * (W/nf + 0.18u)' nrd='0.18u / W' nrs='0.18u / W' sa=0 sb=0 sd=0 m={pm}
XM3 vx vg vdd vdd pfet_03v3 L={pl} W={pw} nf=1 ad='int((nf+1)/2) * W/nf * 0.18u' as='int((nf+2)/2) * W/nf * 0.18u' pd='2*int((nf+1)/2) * (W/nf + 0.18u)' ps='2*int((nf+2)/2) * (W/nf + 0.18u)' nrd='0.18u / W' nrs='0.18u / W' sa=0 sb=0 sd=0 m={pm}
XR2_0 vss xr2_s1 vss ppolyf_u_1k r_width={r1w} r_length={r1l/2}
XR2_1 xr2_s1 vy vss ppolyf_u_1k r_width={r1w} r_length={r1l/2}
XR3_0 vq2 xr3_s1 vss ppolyf_u_1k r_width={r3w} r_length={r3l/2}
XR3_1 xr3_s1 vy vss ppolyf_u_1k r_width={r3w} r_length={r3l/2}
XQ1 vss vss vx pnp_05p00x05p00
XQ2_0 vss vss vq2 pnp_05p00x05p00
XQ2_1 vss vss vq2 pnp_05p00x05p00
XQ2_2 vss vss vq2 pnp_05p00x05p00
XQ2_3 vss vss vq2 pnp_05p00x05p00
XQ2_4 vss vss vq2 pnp_05p00x05p00
XQ2_5 vss vss vq2 pnp_05p00x05p00
XQ2_6 vss vss vq2 pnp_05p00x05p00
XQ2_7 vss vss vq2 pnp_05p00x05p00
XM7 vb1v2 vg vdd vdd pfet_03v3 L={pl} W={pw} nf=1 ad='int((nf+1)/2) * W/nf * 0.18u' as='int((nf+2)/2) * W/nf * 0.18u' pd='2*int((nf+1)/2) * (W/nf + 0.18u)' ps='2*int((nf+2)/2) * (W/nf + 0.18u)' nrd='0.18u / W' nrs='0.18u / W' sa=0 sb=0 sd=0 m={pm}
XR1_0 vss xr1_s1 vss ppolyf_u_1k r_width={r1w} r_length={r1l/2}
XR1_1 xr1_s1 vx vss ppolyf_u_1k r_width={r1w} r_length={r1l/2}
XR19 vss vb1v2 vss ppolyf_u_1k r_width={row} r_length={rol}
XM5 ota vy ota_tail vss nfet_03v3 L={nl_ot} W={nw_ot} nf=1 ad='int((nf+1)/2) * W/nf * 0.18u' as='int((nf+2)/2) * W/nf * 0.18u' pd='2*int((nf+1)/2) * (W/nf + 0.18u)' ps='2*int((nf+2)/2) * (W/nf + 0.18u)' nrd='0.18u / W' nrs='0.18u / W' sa=0 sb=0 sd=0 m={nm_ot}
XM1 vg ota vdd vdd pfet_03v3 L={pl_ot} W={pw_ot} nf=1 ad='int((nf+1)/2) * W/nf * 0.18u' as='int((nf+2)/2) * W/nf * 0.18u' pd='2*int((nf+1)/2) * (W/nf + 0.18u)' ps='2*int((nf+2)/2) * (W/nf + 0.18u)' nrd='0.18u / W' nrs='0.18u / W' sa=0 sb=0 sd=0 m={pm_ot}
XM4 ota ota vdd vdd pfet_03v3 L={pl_ot} W={pw_ot} nf=1 ad='int((nf+1)/2) * W/nf * 0.18u' as='int((nf+2)/2) * W/nf * 0.18u' pd='2*int((nf+1)/2) * (W/nf + 0.18u)' ps='2*int((nf+2)/2) * (W/nf + 0.18u)' nrd='0.18u / W' nrs='0.18u / W' sa=0 sb=0 sd=0 m={pm_ot}
XM6 vg vx ota_tail vss nfet_03v3 L={nl_ot} W={nw_ot} nf=1 ad='int((nf+1)/2) * W/nf * 0.18u' as='int((nf+2)/2) * W/nf * 0.18u' pd='2*int((nf+1)/2) * (W/nf + 0.18u)' ps='2*int((nf+2)/2) * (W/nf + 0.18u)' nrd='0.18u / W' nrs='0.18u / W' sa=0 sb=0 sd=0 m={nm_ot}
XM8 ota_tail ota_bias vss vss nfet_03v3 L={nl_ot} W={nw_ot} nf=1 ad='int((nf+1)/2) * W/nf * 0.18u' as='int((nf+2)/2) * W/nf * 0.18u' pd='2*int((nf+1)/2) * (W/nf + 0.18u)' ps='2*int((nf+2)/2) * (W/nf + 0.18u)' nrd='0.18u / W' nrs='0.18u / W' sa=0 sb=0 sd=0 m={nm_ot}
XM9 net2 vg vdd vdd pfet_03v3 L={pl9} W={pw9} nf=1 ad='int((nf+1)/2) * W/nf * 0.18u' as='int((nf+2)/2) * W/nf * 0.18u' pd='2*int((nf+1)/2) * (W/nf + 0.18u)' ps='2*int((nf+2)/2) * (W/nf + 0.18u)' nrd='0.18u / W' nrs='0.18u / W' sa=0 sb=0 sd=0 m={pm9}
XM10 ota net2 vdd vdd pfet_03v3 L={pl_o} W={pw_o} nf=1 ad='int((nf+1)/2) * W/nf * 0.18u' as='int((nf+2)/2) * W/nf * 0.18u' pd='2*int((nf+1)/2) * (W/nf + 0.18u)' ps='2*int((nf+2)/2) * (W/nf + 0.18u)' nrd='0.18u / W' nrs='0.18u / W' sa=0 sb=0 sd=0 m={pm_o}
XM11 net2 net2 vdd vdd pfet_03v3 L={pl_o} W={pw_o} nf=1 ad='int((nf+1)/2) * W/nf * 0.18u' as='int((nf+2)/2) * W/nf * 0.18u' pd='2*int((nf+1)/2) * (W/nf + 0.18u)' ps='2*int((nf+2)/2) * (W/nf + 0.18u)' nrd='0.18u / W' nrs='0.18u / W' sa=0 sb=0 sd=0 m={pm_o}
XM12 net1 net1 vss vss nfet_03v3 L={nl_st} W={nw_st} nf=1 ad='int((nf+1)/2) * W/nf * 0.18u' as='int((nf+2)/2) * W/nf * 0.18u' pd='2*int((nf+1)/2) * (W/nf + 0.18u)' ps='2*int((nf+2)/2) * (W/nf + 0.18u)' nrd='0.18u / W' nrs='0.18u / W' sa=0 sb=0 sd=0 m={nm_st}
XR4_0 net1 xr4_s1 vss ppolyf_u_1k r_width={rstw} r_length={rstl/2}
XR4_1 xr4_s1 net2 vss ppolyf_u_1k r_width={rstw} r_length={rstl/2}
XM13 ota_bias vg vdd vdd pfet_03v3 L={pl13} W={pw13} nf=1 ad='int((nf+1)/2) * W/nf * 0.18u' as='int((nf+2)/2) * W/nf * 0.18u' pd='2*int((nf+1)/2) * (W/nf + 0.18u)' ps='2*int((nf+2)/2) * (W/nf + 0.18u)' nrd='0.18u / W' nrs='0.18u / W' sa=0 sb=0 sd=0 m={pm13}
XR5 vss ota_bias vss ppolyf_u_1k r_width={rotw} r_length={rotl}
MSENSE vsense vg vdd vdd pfet_03v3 L=0.8u W=1u nf=1 ad='int((1+1)/2)*1u*0.18u' as='int((1+2)/2)*1u*0.18u' pd='2*int((1+1)/2)*(1u+0.18u)' ps='2*int((1+2)/2)*(1u+0.18u)' nrd='0.18u/1u' nrs='0.18u/1u' sa=0 sb=0 sd=0 m=1
XRSENSE_0 vsense xrsense_s1 vss ppolyf_u_1k r_width=1u r_length=100u
XRSENSE_1 xrsense_s1 xrsense_s2 vss ppolyf_u_1k r_width=1u r_length=100u
XRSENSE_2 xrsense_s2 xrsense_s3 vss ppolyf_u_1k r_width=1u r_length=100u
XRSENSE_3 xrsense_s3 xrsense_s4 vss ppolyf_u_1k r_width=1u r_length=100u
XRSENSE_4 xrsense_s4 xrsense_s5 vss ppolyf_u_1k r_width=1u r_length=100u
XRSENSE_5 xrsense_s5 xrsense_s6 vss ppolyf_u_1k r_width=1u r_length=100u
XRSENSE_6 xrsense_s6 xrsense_s7 vss ppolyf_u_1k r_width=1u r_length=100u
XRSENSE_7 xrsense_s7 xrsense_s8 vss ppolyf_u_1k r_width=1u r_length=100u
XRSENSE_8 xrsense_s8 xrsense_s9 vss ppolyf_u_1k r_width=1u r_length=100u
XRSENSE_9 xrsense_s9 vss vss ppolyf_u_1k r_width=1u r_length=100u
XRPULLUP_0 vdd xrpullup_s1 vss ppolyf_u_1k r_width=1u r_length=100u
XRPULLUP_1 xrpullup_s1 xrpullup_s2 vss ppolyf_u_1k r_width=1u r_length=100u
XRPULLUP_2 xrpullup_s2 xrpullup_s3 vss ppolyf_u_1k r_width=1u r_length=100u
XRPULLUP_3 xrpullup_s3 xrpullup_s4 vss ppolyf_u_1k r_width=1u r_length=100u
XRPULLUP_4 xrpullup_s4 xrpullup_s5 vss ppolyf_u_1k r_width=1u r_length=100u
XRPULLUP_5 xrpullup_s5 xrpullup_s6 vss ppolyf_u_1k r_width=1u r_length=100u
XRPULLUP_6 xrpullup_s6 xrpullup_s7 vss ppolyf_u_1k r_width=1u r_length=100u
XRPULLUP_7 xrpullup_s7 xrpullup_s8 vss ppolyf_u_1k r_width=1u r_length=100u
XRPULLUP_8 xrpullup_s8 xrpullup_s9 vss ppolyf_u_1k r_width=1u r_length=100u
XRPULLUP_9 xrpullup_s9 nodeK vss ppolyf_u_1k r_width=1u r_length=100u
MDISABLE nodeK vsense vss vss nfet_03v3 L=0.8u W=1u nf=1 ad='int((1+1)/2)*1u*0.18u' as='int((1+2)/2)*1u*0.18u' pd='2*int((1+1)/2)*(1u+0.18u)' ps='2*int((1+2)/2)*(1u+0.18u)' nrd='0.18u/1u' nrs='0.18u/1u' sa=0 sb=0 sd=0 m=1
MKICKER vg nodeK vss vss nfet_03v3 L=0.8u W=3u nf=1 ad='int((1+1)/2)*3u*0.18u' as='int((1+2)/2)*3u*0.18u' pd='2*int((1+1)/2)*(3u+0.18u)' ps='2*int((1+2)/2)*(3u+0.18u)' nrd='0.18u/3u' nrs='0.18u/3u' sa=0 sb=0 sd=0 m=1
.ends
