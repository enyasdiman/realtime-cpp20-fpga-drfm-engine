"""Standalone Verification Suite: Q1.15 Golden Model, Verilog Hex Export & C++20 DLL Parity."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "python"))
sys.path.insert(0, str(REPO_ROOT / "src"))

from aegis_core import generate_lfm_chirp, matched_filter
from aegis_drfm import measure_sqnr_sfdr
from aegis_rt_bridge import (
    DRFMCoreQ15Golden,
    DRFMCoreQ15Native,
    export_verilog_hex_vectors,
    float_to_q15,
    q15_to_float,
)


class TestRealTimeCpp20AndFPGA(unittest.TestCase):
    def test_q15_delay_line_and_nco_doppler(self) -> None:
        fs = 50e6
        n = 4096
        chirp = 0.9 * generate_lfm_chirp(fs, 4e-6, 10e6)
        padded = np.zeros(1024, dtype=np.complex128)
        padded[: len(chirp)] = chirp
        ii, qq = float_to_q15(padded)

        core = DRFMCoreQ15Golden(max_delay_pow2=4096, adc_bits=12)
        core.set_delay_samples(120)
        core.set_doppler_hz(0.0, fs)
        oi, oq = core.process_block_q15(ii, qq)
        pk_idx = int(np.argmax(np.abs(matched_filter(q15_to_float(oi, oq), chirp))))
        self.assertEqual(pk_idx, 120)

        dc_i, dc_q = float_to_q15(np.full(n, 0.95 + 0j))
        core_nco = DRFMCoreQ15Golden(max_delay_pow2=4096, adc_bits=12)
        core_nco.set_doppler_hz(1.25e6, fs)
        ni, nq = core_nco.process_block_q15(dc_i, dc_q)
        y_nco = q15_to_float(ni, nq)
        ideal = 0.95 * np.exp(1j * 2.0 * np.pi * 1.25e6 * (np.arange(n) / fs))
        self.assertGreater(measure_sqnr_sfdr(ideal, y_nco)["sfdr_dbc"], 48.0)

    def test_cpp20_dll_bit_exact_parity(self) -> None:
        dll = REPO_ROOT / "build-rt" / "aegis_rt_capi.dll"
        if not dll.exists():
            self.skipTest("Build C++20 DLL with scripts/setup_cpp_hil.ps1 first.")

        fs = 50e6
        n = 8192
        sig = 0.85 * np.exp(1j * 2.0 * np.pi * 1.37e6 * (np.arange(n) / fs))
        in_i, in_q = float_to_q15(sig)

        py_c = DRFMCoreQ15Golden(4096, adc_bits=8)
        py_c.set_delay_samples(137)
        py_c.set_doppler_hz(3250.0, fs)

        cpp_c = DRFMCoreQ15Native(4096, adc_bits=8, dll_path=dll)
        cpp_c.set_delay_samples(137)
        cpp_c.set_doppler_hz(3250.0, fs)

        py_i, py_q = py_c.process_block_q15(in_i, in_q)
        cpp_i, cpp_q = cpp_c.process_block_q15(in_i, in_q)
        cpp_c.close()

        self.assertTrue(np.array_equal(py_i, cpp_i))
        self.assertTrue(np.array_equal(py_q, cpp_q))

    def test_verilog_hex_vectors(self) -> None:
        ii, qq = float_to_q15(0.9 * generate_lfm_chirp(50e6, 2e-6, 10e6))
        core = DRFMCoreQ15Golden(1024, adc_bits=8)
        core.set_delay_samples(16)
        core.set_doppler_hz(500e3, 50e6)
        oi, oq = core.process_block_q15(ii, qq)
        stim, gold = export_verilog_hex_vectors(REPO_ROOT / "fpga" / "vectors", ii, qq, oi, oq)
        self.assertTrue(stim.exists() and gold.exists())


if __name__ == "__main__":
    unittest.main()
