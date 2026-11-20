"""Bit-True Fixed-Point Q1.15 DRFM Golden Model matching C++20 DRFMCoreQ15 & FPGA RTL."""

from __future__ import annotations

from pathlib import Path
from typing import Tuple

import numpy as np


def float_to_q15(x: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """Convert complex float [-1.0, 1.0) array to signed int16 (I, Q) Q1.15 arrays."""
    c = np.asarray(x, dtype=np.complex128)
    i16 = np.clip(np.round(np.real(c) * 32767.0), -32768, 32767).astype(np.int16)
    q16 = np.clip(np.round(np.imag(c) * 32767.0), -32768, 32767).astype(np.int16)
    return i16, q16


def q15_to_float(i16: np.ndarray, q16: np.ndarray) -> np.ndarray:
    """Convert signed int16 (I, Q) Q1.15 arrays back to complex float64."""
    return (i16.astype(np.float64) + 1j * q16.astype(np.float64)) / 32767.0


class DRFMCoreQ15Golden:
    """Bit-true Python reference model of cpp/include/aegis_rt/drfm_rt_core.hpp & fpga/rtl/drfm_core_q15.sv."""

    LUT_BITS = 10
    LUT_SIZE = 1 << LUT_BITS

    def __init__(self, max_delay_pow2: int = 65536, adc_bits: int = 8) -> None:
        self.delay_mask = max_delay_pow2 - 1
        self.mem_i = np.zeros(max_delay_pow2, dtype=np.int16)
        self.mem_q = np.zeros(max_delay_pow2, dtype=np.int16)
        self.wr_ptr = 0
        self.delay_samples = 0
        self.phase_acc = np.uint32(0)
        self.phase_inc = np.uint32(0)
        self.adc_bits = int(np.clip(adc_bits, 1, 15))

        angles = 2.0 * np.pi * np.arange(self.LUT_SIZE, dtype=np.float64) / self.LUT_SIZE
        self.cos_lut = np.round(np.cos(angles) * 32767.0).astype(np.int32)
        self.sin_lut = np.round(np.sin(angles) * 32767.0).astype(np.int32)

    def set_delay_samples(self, delay_samples: int) -> None:
        self.delay_samples = int(delay_samples) & self.delay_mask

    def set_doppler_hz(self, fd_hz: float, fs_hz: float) -> None:
        word = int(round((fd_hz / fs_hz) * 4294967296.0)) & 0xFFFFFFFF
        self.phase_inc = np.uint32(word)

    def process_block_q15(self, in_i: np.ndarray, in_q: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """Execute bit-exact Q1.15 quantization -> BRAM delay line -> 32-bit NCO mixer."""
        n = len(in_i)
        out_i = np.zeros(n, dtype=np.int16)
        out_q = np.zeros(n, dtype=np.int16)

        shift = 16 - self.adc_bits
        mask = np.int16(0) if self.adc_bits == 1 else np.uint16((~((1 << shift) - 1)) & 0xFFFF).view(np.int16)

        # Vectorized quantization
        if self.adc_bits == 1:
            qi = np.where(in_i >= 0, np.int16(23170), np.int16(-23170))
            qq = np.where(in_q >= 0, np.int16(23170), np.int16(-23170))
        else:
            qi = (in_i & mask).astype(np.int16)
            qq = (in_q & mask).astype(np.int16)

        # Circular BRAM delay line
        d_i = np.zeros(n, dtype=np.int32)
        d_q = np.zeros(n, dtype=np.int32)
        wr = self.wr_ptr
        dly = self.delay_samples
        m = self.delay_mask
        for k in range(n):
            self.mem_i[wr] = qi[k]
            self.mem_q[wr] = qq[k]
            rd = (wr - dly) & m
            d_i[k] = int(self.mem_i[rd])
            d_q[k] = int(self.mem_q[rd])
            wr = (wr + 1) & m
        self.wr_ptr = wr

        # Vectorized 32-bit phase accumulator NCO
        idx_k = np.arange(n, dtype=np.uint64)
        phases = (np.uint64(self.phase_acc) + idx_k * np.uint64(self.phase_inc)) & np.uint64(0xFFFFFFFF)
        self.phase_acc = np.uint32((np.uint64(self.phase_acc) + np.uint64(n) * np.uint64(self.phase_inc)) & np.uint64(0xFFFFFFFF))

        lut_idx = (phases >> np.uint64(32 - self.LUT_BITS)).astype(np.int64)
        c = self.cos_lut[lut_idx]
        s = self.sin_lut[lut_idx]

        oi = (d_i * c - d_q * s) >> 15
        oq = (d_i * s + d_q * c) >> 15

        out_i = np.clip(oi, -32768, 32767).astype(np.int16)
        out_q = np.clip(oq, -32768, 32767).astype(np.int16)
        return out_i, out_q


def export_verilog_hex_vectors(
    out_dir: str | Path,
    in_i: np.ndarray,
    in_q: np.ndarray,
    out_i: np.ndarray,
    out_q: np.ndarray,
) -> Tuple[Path, Path]:
    """Export 32-bit packed {Q[15:0], I[15:0]} hex files for Verilog $readmemh verification."""
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    stim_file = out_path / "stim_iq_q15.hex"
    gold_file = out_path / "golden_iq_q15.hex"

    def _pack_lines(ii: np.ndarray, qq: np.ndarray) -> str:
        lines = []
        for a, b in zip(ii, qq):
            word = ((int(b) & 0xFFFF) << 16) | (int(a) & 0xFFFF)
            lines.append(f"{word:08X}")
        return "\n".join(lines) + "\n"

    stim_file.write_text(_pack_lines(in_i, in_q), encoding="utf-8")
    gold_file.write_text(_pack_lines(out_i, out_q), encoding="utf-8")
    return stim_file, gold_file
