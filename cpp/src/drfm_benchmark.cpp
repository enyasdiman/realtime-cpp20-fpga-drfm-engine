#include <chrono>
#include <cmath>
#include <iostream>
#include <vector>

#ifdef _WIN32
#include <windows.h>
#endif

#include "aegis_rt/drfm_rt_core.hpp"
#include "aegis_rt/ring_buffer.hpp"

int main() {
    using namespace aegis::rt;

    constexpr double fs_hz = 50.0e6;
    constexpr std::size_t block_size = 4096;
    constexpr std::size_t num_blocks = 2000;

    SpscRingBuffer<IQ16> rx_ring(16384);
    DRFMCoreQ15 drfm(65536, /*adc_bits=*/8);
    drfm.set_delay_samples(250);          // 5 us = 750 m RGPO offset at 50 MSPS
    drfm.set_doppler_hz(2500.0, fs_hz);   // +2.5 kHz VGPO shift

    std::vector<IQ16> in_block(block_size);
    std::vector<IQ16> tmp_block(block_size);
    std::vector<IQ16> out_block(block_size);

    for (std::size_t i = 0; i < block_size; ++i) {
        double ph = 2.0 * 3.14159265358979323846 * 1.0e6 * (static_cast<double>(i) / fs_hz);
        in_block[i] = IQ16{
            static_cast<int16_t>(std::llround(std::cos(ph) * 28000.0)),
            static_cast<int16_t>(std::llround(std::sin(ph) * 28000.0))
        };
    }

    auto t0 = std::chrono::steady_clock::now();
    std::size_t total_samples = 0;
    for (std::size_t b = 0; b < num_blocks; ++b) {
        rx_ring.push(in_block.data(), block_size);
        std::size_t got = rx_ring.pop(tmp_block.data(), block_size);
        drfm.process_block(tmp_block.data(), out_block.data(), got);
        total_samples += got;
    }
    auto t1 = std::chrono::steady_clock::now();

    const double elapsed_s = std::chrono::duration<double>(t1 - t0).count();
    const double msps = (static_cast<double>(total_samples) / elapsed_s) / 1.0e6;
    const double ns_per_sample = (elapsed_s / static_cast<double>(total_samples)) * 1.0e9;

    std::cout << "[AEGIS-RT C++20] Processed " << total_samples << " IQ16 samples in "
              << elapsed_s * 1000.0 << " ms\n";
    std::cout << "  Throughput: " << msps << " MSPS | Per-sample latency: "
              << ns_per_sample << " ns\n";

#ifdef _WIN32
    // If double-clicked from Explorer (this process is the sole owner of its console),
    // keep the window open so the user can read the benchmark output.
    DWORD proc_list[2];
    if (GetConsoleProcessList(proc_list, 2) == 1) {
        std::cout << "\nCikmak icin Enter tusuna basin..." << std::flush;
        std::cin.get();
    }
#endif
    return 0;
}
