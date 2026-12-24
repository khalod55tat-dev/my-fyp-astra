# Illustrative identifiers only. Replace with actual design objects before calling bs_attach.
set bs_cfg [dict create cell projection0 control ctrl_bridge/M00_AXI \
    hp {hp0_bridge/S00_AXI hp1_bridge/S00_AXI hp2_bridge/S00_AXI hp3_bridge/S00_AXI} \
    clk ps/pl_clk0 resetn reset/peripheral_aresetn irq intr/In0 isolate recovery/request \
    offset 0xA0000000 host_space ps/Data \
    ddr_segments {ps/SAXIGP2/HP0_DDR_LOW ps/SAXIGP3/HP1_DDR_LOW ps/SAXIGP4/HP2_DDR_LOW ps/SAXIGP5/HP3_DDR_LOW}]
