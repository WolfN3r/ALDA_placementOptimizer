* ============================================================
* Circuit : ex_ota_ccl
* Source  : bulk-aware wells examples (ALDA, 2026-11-19), plan .claude/plans/bulk_aware_wells.md
* File    : sky15_ex_ota_cascode_load.sp
* ============================================================
* Stats:
*   Subcircuits  : 1
*   Devices (M)  : 7
*   Device types : sky130_fd_pr__nfet_01v8 sky130_fd_pr__pfet_01v8
*   Passives     : 0 resistors, 0 capacitors
* Note: OTA: NMOS diff pair + PMOS cascode load with cascode bulk = source.
*       Expected (012): dp and tail on VSS; load = one group, three wells (VDD, p1, p2), p1 | p2 mirrored.
*       PDK sky130 (prefix 'sky' -> 012 generator, --pdk sky130). Sizes are illustrative:
*       W per copy, nf fingers per copy, M copies. Schematic: same name, .png.
* ============================================================

* --- DEVICE PARAMETERS ---
.param MN1_L=0.5 MN1_W=4 MN1_Nf=2 MN1_M=2
.param MN2_L=0.5 MN2_W=4 MN2_Nf=2 MN2_M=2
.param MN5_L=0.5 MN5_W=4 MN5_Nf=2 MN5_M=2
.param MP1_L=0.5 MP1_W=4 MP1_Nf=2 MP1_M=2
.param MP2_L=0.5 MP2_W=4 MP2_Nf=2 MP2_M=2
.param MP3_L=0.5 MP3_W=4 MP3_Nf=2 MP3_M=2
.param MP4_L=0.5 MP4_W=4 MP4_Nf=2 MP4_M=2


* --- CIRCUIT DEFINITION ---

.subckt ex_ota_ccl vinp vinn vout vbc vbn VDD VSS
    XMN1 x1 vinp tail VSS sky130_fd_pr__nfet_01v8 L={MN1_L} W={MN1_W} nf={MN1_Nf} mult={MN1_M} m={MN1_M}
    XMN2 vout vinn tail VSS sky130_fd_pr__nfet_01v8 L={MN2_L} W={MN2_W} nf={MN2_Nf} mult={MN2_M} m={MN2_M}
    XMN5 tail vbn VSS VSS sky130_fd_pr__nfet_01v8 L={MN5_L} W={MN5_W} nf={MN5_Nf} mult={MN5_M} m={MN5_M}
    XMP1 p1 x1 VDD VDD sky130_fd_pr__pfet_01v8 L={MP1_L} W={MP1_W} nf={MP1_Nf} mult={MP1_M} m={MP1_M}
    XMP2 p2 x1 VDD VDD sky130_fd_pr__pfet_01v8 L={MP2_L} W={MP2_W} nf={MP2_Nf} mult={MP2_M} m={MP2_M}
    XMP3 x1 vbc p1 p1 sky130_fd_pr__pfet_01v8 L={MP3_L} W={MP3_W} nf={MP3_Nf} mult={MP3_M} m={MP3_M}
    XMP4 vout vbc p2 p2 sky130_fd_pr__pfet_01v8 L={MP4_L} W={MP4_W} nf={MP4_Nf} mult={MP4_M} m={MP4_M}
.ends ex_ota_ccl
