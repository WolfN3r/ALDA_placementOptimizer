* ============================================================
* Circuit : ex_ccm_bsrc
* Source  : bulk-aware wells examples (ALDA, 2026-11-19), plan .claude/plans/bulk_aware_wells.md
* File    : sky10_ex_cascode_mirror_bulk_src.sp
* ============================================================
* Stats:
*   Subcircuits  : 1
*   Devices (M)  : 4
*   Device types : sky130_fd_pr__pfet_01v8
*   Passives     : 0 resistors, 0 capacitors
* Note: Cascode current mirror, cascode bulks on their own sources (n1, n2).
*       Expected (012): one group, three wells — VDD (MP1, MP2), n1 (MP3), n2 (MP4); n1 | n2 mirrored.
*       PDK sky130 (prefix 'sky' -> 012 generator, --pdk sky130). Sizes are illustrative:
*       W per copy, nf fingers per copy, M copies. Schematic: same name, .png.
* ============================================================

* --- DEVICE PARAMETERS ---
.param MP1_L=0.5 MP1_W=4 MP1_Nf=2 MP1_M=2
.param MP2_L=0.5 MP2_W=4 MP2_Nf=2 MP2_M=2
.param MP3_L=0.5 MP3_W=4 MP3_Nf=2 MP3_M=2
.param MP4_L=0.5 MP4_W=4 MP4_Nf=2 MP4_M=2


* --- CIRCUIT DEFINITION ---

.subckt ex_ccm_bsrc iref iout vbc VDD VSS
    XMP1 n1 iref VDD VDD sky130_fd_pr__pfet_01v8 L={MP1_L} W={MP1_W} nf={MP1_Nf} mult={MP1_M} m={MP1_M}
    XMP2 n2 iref VDD VDD sky130_fd_pr__pfet_01v8 L={MP2_L} W={MP2_W} nf={MP2_Nf} mult={MP2_M} m={MP2_M}
    XMP3 iref vbc n1 n1 sky130_fd_pr__pfet_01v8 L={MP3_L} W={MP3_W} nf={MP3_Nf} mult={MP3_M} m={MP3_M}
    XMP4 iout vbc n2 n2 sky130_fd_pr__pfet_01v8 L={MP4_L} W={MP4_W} nf={MP4_Nf} mult={MP4_M} m={MP4_M}
.ends ex_ccm_bsrc
