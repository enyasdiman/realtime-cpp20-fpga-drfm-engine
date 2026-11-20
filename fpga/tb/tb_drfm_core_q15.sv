// ============================================================================
// Self-Checking SystemVerilog Testbench for drfm_core_q15
// Compatible with Vivado XSim, Verilator, and Questa/ModelSim
// ============================================================================
`timescale 1ns / 1ps

module tb_drfm_core_q15;
    localparam int ADDR_WIDTH = 10;
    localparam int ADC_BITS   = 8;

    logic        clk = 0;
    logic        rst_n = 0;
    logic [ADDR_WIDTH-1:0] cfg_delay_samples = 10'd16;
    logic [31:0] cfg_freq_word = 32'h0400_0000; // fs / 64 Doppler shift
    logic        cfg_bypass = 1'b0;

    logic [31:0] s_axis_tdata = 32'd0;
    logic        s_axis_tvalid = 1'b0;
    logic        s_axis_tready;
    logic [31:0] m_axis_tdata;
    logic        m_axis_tvalid;
    logic        m_axis_tready = 1'b1;

    always #10 clk = ~clk; // 50 MHz clock (20 ns period)

    drfm_core_q15 #(
        .ADDR_WIDTH(ADDR_WIDTH),
        .LUT_BITS(10),
        .ADC_BITS(ADC_BITS)
    ) dut (.*);

    int out_count = 0;

    initial begin
        $display("[TB] Starting AEGIS-DRFM Q1.15 RTL Testbench...");
        repeat (5) @(posedge clk);
        rst_n = 1'b1;

        // Drive 128 constant-envelope Q1.15 samples (I = 16384, Q = 0)
        for (int n = 0; n < 128; n++) begin
            @(posedge clk);
            s_axis_tvalid <= 1'b1;
            s_axis_tdata  <= {16'sd0, 16'sd16384};
            if (m_axis_tvalid) out_count++;
        end

        @(posedge clk);
        s_axis_tvalid <= 1'b0;
        repeat (5) @(posedge clk);

        if (out_count < 100) begin
            $fatal(1, "[TB] FAIL: Expected >= 100 valid output samples, got %0d", out_count);
        end
        $display("[TB] PASS: drfm_core_q15 streamed %0d valid Q1.15 samples.", out_count);
        $finish;
    end
endmodule
