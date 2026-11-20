"""Native C++20 DRFMCoreQ15 Python Bridge via ctypes (zero-copy IQ16 interleaved buffer)."""

from __future__ import annotations

import ctypes
from pathlib import Path
from typing import Optional, Tuple

import numpy as np


def _find_default_dll() -> Path:
    repo_root = Path(__file__).resolve().parents[2]
    candidates = [
        repo_root / "build-rt" / "aegis_rt_capi.dll",
        repo_root / "build-rt" / "Release" / "aegis_rt_capi.dll",
        repo_root / "build-rt" / "libaegis_rt_capi.so",
    ]
    for p in candidates:
        if p.exists():
            return p
    raise FileNotFoundError(
        "Compiled aegis_rt_capi shared library not found. Run scripts/setup_cpp_hil.ps1 first."
    )


class DRFMCoreQ15Native:
    """High-speed C++20 DRFMCoreQ15 engine invoked directly from Python via ctypes."""

    def __init__(
        self,
        max_delay_pow2: int = 65536,
        adc_bits: int = 8,
        dll_path: Optional[str | Path] = None,
    ) -> None:
        lib_path = Path(dll_path) if dll_path is not None else _find_default_dll()
        self._lib = ctypes.CDLL(str(lib_path))

        self._lib.aegis_drfm_create.argtypes = [ctypes.c_size_t, ctypes.c_int]
        self._lib.aegis_drfm_create.restype = ctypes.c_void_p

        self._lib.aegis_drfm_destroy.argtypes = [ctypes.c_void_p]
        self._lib.aegis_drfm_destroy.restype = None

        self._lib.aegis_drfm_set_delay.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
        self._lib.aegis_drfm_set_delay.restype = None

        self._lib.aegis_drfm_set_doppler.argtypes = [ctypes.c_void_p, ctypes.c_double, ctypes.c_double]
        self._lib.aegis_drfm_set_doppler.restype = None

        self._lib.aegis_drfm_set_adc_bits.argtypes = [ctypes.c_void_p, ctypes.c_int]
        self._lib.aegis_drfm_set_adc_bits.restype = None

        self._lib.aegis_drfm_process_iq16.argtypes = [
            ctypes.c_void_p,
            ctypes.POINTER(ctypes.c_int16),
            ctypes.POINTER(ctypes.c_int16),
            ctypes.c_size_t,
        ]
        self._lib.aegis_drfm_process_iq16.restype = None

        self._handle = self._lib.aegis_drfm_create(int(max_delay_pow2), int(adc_bits))
        if not self._handle:
            raise RuntimeError("Failed to allocate native C++20 DRFMCoreQ15 instance.")

    def set_delay_samples(self, delay_samples: int) -> None:
        self._lib.aegis_drfm_set_delay(self._handle, int(delay_samples))

    def set_doppler_hz(self, fd_hz: float, fs_hz: float) -> None:
        self._lib.aegis_drfm_set_doppler(self._handle, float(fd_hz), float(fs_hz))

    def set_adc_bits(self, bits: int) -> None:
        self._lib.aegis_drfm_set_adc_bits(self._handle, int(bits))

    def process_block_q15(self, in_i: np.ndarray, in_q: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """Process Q1.15 (I, Q) int16 arrays in C++20 and return bit-exact (out_i, out_q)."""
        n = len(in_i)
        inter_in = np.empty(2 * n, dtype=np.int16)
        inter_in[0::2] = in_i
        inter_in[1::2] = in_q
        inter_out = np.empty(2 * n, dtype=np.int16)

        self._lib.aegis_drfm_process_iq16(
            self._handle,
            inter_in.ctypes.data_as(ctypes.POINTER(ctypes.c_int16)),
            inter_out.ctypes.data_as(ctypes.POINTER(ctypes.c_int16)),
            n,
        )
        return inter_out[0::2].copy(), inter_out[1::2].copy()

    def close(self) -> None:
        if getattr(self, "_handle", None):
            self._lib.aegis_drfm_destroy(self._handle)
            self._handle = None

    def __del__(self) -> None:
        self.close()
