// ============================================================================
// AEGIS-DRFM FPGA RTL Core: AXI-Stream Fixed-Point Q1.15 DRFM Engine
// Target: Xilinx Zynq-7000 / UltraScale+ RFSoC / Verilator
// Pipeline:
//   1. Configurable N-bit ADC quantization (1..15 bits)
//   2. Dual-Port BRAM circular delay line (programmable RGPO delay)
//   3. 32-bit Phase-Accumulator NCO + Complex Multiplier (programmable VGPO)
// ============================================================================

`timescale 1ns / 1ps

module drfm_core_q15 #(
    parameter int ADDR_WIDTH = 12,          // 4096-sample BRAM depth (81.9 us @ 50 MSPS)
    parameter int LUT_BITS   = 10,          // 1024-entry sin/cos NCO LUT
    parameter int ADC_BITS   = 8            // Quantization depth (1..15)
) (
    input  logic        clk,
    input  logic        rst_n,

    // Runtime ECM Control Registers (AXI-Lite ready)
    input  logic [ADDR_WIDTH-1:0] cfg_delay_samples, // RGPO range delay (samples)
    input  logic [31:0]           cfg_freq_word,     // VGPO NCO tuning word: round(fd/fs * 2^32)
    input  logic                  cfg_bypass,        // 1 = bypass ECM

    // AXI-Stream Slave Input (Q1.15 I in [15:0], Q in [31:16])
    input  logic [31:0] s_axis_tdata,
    input  logic        s_axis_tvalid,
    output logic        s_axis_tready,

    // AXI-Stream Master Output (Q1.15 I in [15:0], Q in [31:16])
    output logic [31:0] m_axis_tdata,
    output logic        m_axis_tvalid,
    input  logic        m_axis_tready
);

    localparam int MEM_DEPTH = (1 << ADDR_WIDTH);
    localparam int LUT_DEPTH = (1 << LUT_BITS);
    localparam int SHIFT_AMT = 16 - ADC_BITS;
    localparam logic signed [15:0] Q_MASK = (ADC_BITS == 1) ? 16'sh0000 : (16'shFFFF << SHIFT_AMT);

    assign s_axis_tready = m_axis_tready;
    wire pipe_en = s_axis_tvalid && m_axis_tready;

    // ------------------------------------------------------------------------
    // Stage 1: N-bit DRFM ADC Quantization
    // ------------------------------------------------------------------------
    logic signed [15:0] in_i, in_q;
    logic signed [15:0] quant_i, quant_q;

    assign in_i = s_axis_tdata[15:0];
    assign in_q = s_axis_tdata[31:16];

    always_comb begin
        if (ADC_BITS == 1) begin
            quant_i = (in_i >= 0) ? 16'sd23170 : -16'sd23170; // +/- 0.7071 Q1.15
            quant_q = (in_q >= 0) ? 16'sd23170 : -16'sd23170;
        end else begin
            quant_i = in_i & Q_MASK;
            quant_q = in_q & Q_MASK;
        end
    end

    // ------------------------------------------------------------------------
    // Stage 2: Dual-Port BRAM Circular Delay Line (RGPO)
    // ------------------------------------------------------------------------
    (* ram_style = "block" *)
    logic [31:0] delay_bram [0:MEM_DEPTH-1];

    logic [ADDR_WIDTH-1:0] wr_ptr;
    logic [ADDR_WIDTH-1:0] rd_ptr;
    logic [31:0]           bram_dout;
    logic                  s2_valid;

    assign rd_ptr = wr_ptr - cfg_delay_samples;

    always_ff @(posedge clk) begin
        if (!rst_n) begin
            wr_ptr    <= '0;
            bram_dout <= '0;
            s2_valid  <= 1'b0;
        end else if (pipe_en) begin
            delay_bram[wr_ptr] <= {quant_q, quant_i};
            bram_dout          <= (cfg_delay_samples == '0) ? {quant_q, quant_i} : delay_bram[rd_ptr];
            wr_ptr             <= wr_ptr + 1'b1;
            s2_valid           <= 1'b1;
        end else if (m_axis_tready) begin
            s2_valid           <= 1'b0;
        end
    end

    // ------------------------------------------------------------------------
    // Stage 3: 32-bit Phase-Accumulator NCO & Complex Mixer (VGPO)
    // ------------------------------------------------------------------------
    logic signed [15:0] cos_lut [0:LUT_DEPTH-1];
    logic signed [15:0] sin_lut [0:LUT_DEPTH-1];

    // Initialize quarter/full-wave NCO LUT for simulation & BRAM init
    initial begin
        for (int k = 0; k < LUT_DEPTH; k++) begin
            real ang;
            ang = 6.283185307179586 * real'(k) / real'(LUT_DEPTH);
            cos_lut[k] = $rtoi($cos(ang) * 32767.0);
            sin_lut[k] = $rtoi($sin(ang) * 32767.0);
        end
    end

    logic [31:0]        phase_acc;
    logic [LUT_BITS-1:0] lut_addr;
    logic signed [15:0] d_i, d_q, nco_c, nco_s;
    logic signed [31:0] prod_ic, prod_qs, prod_is, prod_qc;
    logic signed [31:0] mix_i, mix_q;

    assign lut_addr = phase_acc[31 -: LUT_BITS];
    assign d_i      = bram_dout[15:0];
    assign d_q      = bram_dout[31:16];
    assign nco_c    = cos_lut[lut_addr];
    assign nco_s    = sin_lut[lut_addr];

    always_ff @(posedge clk) begin
        if (!rst_n) begin
            phase_acc     <= 32'd0;
            m_axis_tdata  <= 32'd0;
            m_axis_tvalid <= 1'b0;
        end else if (s2_valid && m_axis_tready) begin
            if (cfg_bypass) begin
                m_axis_tdata <= bram_dout;
            end else begin
                prod_ic = d_i * nco_c;
                prod_qs = d_q * nco_s;
                prod_is = d_i * nco_s;
                prod_qc = d_q * nco_c;
                mix_i   = (prod_ic - prod_qs) >>> 15;
                mix_q   = (prod_is + prod_qc) >>> 15;
                m_axis_tdata <= {mix_q[15:0], mix_i[15:0]};
            end
            phase_acc     <= phase_acc + cfg_freq_word;
            m_axis_tvalid <= 1'b1;
        end else if (m_axis_tready) begin
            m_axis_tvalid <= 1'b0;
        end
    end

endmodule
