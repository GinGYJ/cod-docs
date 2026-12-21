`timescale 1ns/1ps
module report_tb;
    logic clk = 0, pixels = 0, rst = 1, rx = 1;
    logic [3:0] keys = 0;
    always #12.5 clk = ~clk;
    always #10 pixels = ~pixels;
    initial begin repeat(8) @(negedge clk); rst = 0; end
    sim_top dut(.clk(clk),.clk_50M(pixels),.rst(rst),.rxd(rx),.dip_sw(32'h12345678),
                .touch_btn(keys),.probe(21'b0));

    integer cycle = 0;
    always @(posedge clk) if (!rst) cycle <= cycle + 1;
    initial begin
        wait(!rst);
        if ($test$plusargs("gpio")) begin
            repeat(8000) @(negedge clk); keys = 4;
            repeat(270000) @(negedge clk); keys = 5;
        end
        if ($test$plusargs("irq")) begin
            repeat(4000) @(negedge clk);
            rx = 0; #8680.556;
            for (integer k = 0; k < 8; k++) begin
                rx = (8'h58 >> k) & 1; #8680.556;
            end
            rx = 1;
        end
    end

    // 仅将层次信号引出到测试顶层，便于 WDB 和 VCD 共用名称。
    wire [31:0] id_pc = dut.id_pc, ex_pc = dut.ex_pc, mem_pc = dut.mem_pc;
    wire id_valid = dut.soc.cpu.pipeline.id.valid, ex_valid = dut.soc.cpu.pipeline.ex.valid;
    wire mem_valid = dut.soc.cpu.pipeline.mem.valid, wb_valid = dut.soc.cpu.pipeline.wb_valid;
    wire load_use = dut.soc.cpu.pipeline.load_use, id_advance = dut.soc.cpu.pipeline.id_advance;
    wire [31:0] a = dut.ex_a, b = dut.ex_b, result = dut.soc.cpu.pipeline.u_ex.result;
    wire [31:0] ex_insn = dut.insn_ex, wb_value = dut.wb_value;
    wire [4:0] wb_rd = dut.wb_rd;
    wire [31:0] predicted_pc = dut.soc.cpu.pipeline.ex.predicted_pc, ex_target = dut.soc.cpu.pipeline.ex_target;
    wire ex_redirect = dut.soc.cpu.pipeline.ex_redirect, branch = dut.soc.cpu.pipeline.update.branch;
    wire jalr = dut.soc.cpu.pipeline.update.jalr, taken = dut.soc.cpu.pipeline.update.taken;
    wire [31:0] i_va = dut.soc.cpu.i_va, d_va = dut.soc.cpu.d_va, d_read = dut.soc.cpu.d_read;
    wire i_req = dut.soc.cpu.i_req, i_hit = dut.soc.cpu.i_hit, i_done = dut.soc.cpu.i_done;
    wire d_req = dut.soc.cpu.d_req, d_write = dut.soc.cpu.d_write, d_done = dut.soc.cpu.d_done;
    wire d_hit = dut.soc.cpu.d_hit, d_fill = dut.soc.cpu.dcache.fill;
    wire dwalk = dut.soc.cpu.dwalk, pte_ok = dut.soc.cpu.dtlb.pte_ok, tlb_hit = dut.soc.cpu.dtlb.hit;
    wire [31:0] da = dut.soc.cpu.da, wb_addr = dut.soc.wb_addr;
    wire wb_req = dut.soc.wb_req, wb_we = dut.soc.wb_we, wb_ack = dut.soc.wb_ack;
    wire [3:0] wb_sel = dut.soc.wb_sel;
    wire [31:0] wb_data = dut.soc.wb_data, wb_read = dut.soc.wb_read;
    wire mem_ready = dut.soc.cpu.pipeline.mem_ready, retire = dut.soc.cpu.pipeline.retire;
    wire trap = dut.trap, mem_redirect = dut.soc.cpu.pipeline.mem_redirect;
    wire [31:0] trap_cause = dut.trap_cause, redirect_pc = dut.soc.cpu.pipeline.redirect_pc;
    wire external_irq = dut.soc.external_irq, timer_irq = dut.soc.timer_irq;
    wire [31:0] branches = dut.perf[0], misses = dut.perf[1];
    wire [3:0] pressed = dut.soc.gpio_port.pressed, pending = dut.soc.gpio_port.pending;
    wire [3:0] clear = dut.soc.gpio_port.clear;
    wire [15:0] leds = dut.gpio_leds;
    wire [7:0] display = dut.gpio_display;
    wire gpio_irq = dut.soc.gpio_irq, vga_cs = dut.soc.vga_cs, vga_ack = dut.soc.vga_ack;
    wire dma_busy = dut.soc.npu.dma_busy, core_busy = dut.soc.npu.core_busy;
    wire start_dma = dut.soc.npu.start_dma, start_core = dut.soc.npu.start_core;
    wire sync_advance = dut.soc.npu.dispatch.advance, dma_we = dut.soc.dma_we;
    wire dma_ack = dut.soc.dma_ack, dma_req = dut.soc.dma_req;
    wire tmul = dut.activity[6], l0c_wen = dut.activity[2];
    wire dma_write_valid = dut.soc.cpu.dma_write_valid;
    wire [31:0] dma_write_addr = dut.soc.cpu.dma_write_addr;
endmodule
