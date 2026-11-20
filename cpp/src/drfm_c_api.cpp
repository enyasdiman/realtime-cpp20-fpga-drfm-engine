#include <cstddef>
#include <cstdint>

#include "aegis_rt/drfm_rt_core.hpp"

#ifdef _WIN32
#define AEGIS_API __declspec(dllexport)
#else
#define AEGIS_API __attribute__((visibility("default")))
#endif

extern "C" {

AEGIS_API void* aegis_drfm_create(std::size_t max_delay_pow2, int adc_bits) {
    return new aegis::rt::DRFMCoreQ15(max_delay_pow2, adc_bits);
}

AEGIS_API void aegis_drfm_destroy(void* handle) {
    delete static_cast<aegis::rt::DRFMCoreQ15*>(handle);
}

AEGIS_API void aegis_drfm_set_delay(void* handle, std::uint32_t delay_samples) {
    if (!handle) return;
    static_cast<aegis::rt::DRFMCoreQ15*>(handle)->set_delay_samples(delay_samples);
}

AEGIS_API void aegis_drfm_set_doppler(void* handle, double fd_hz, double fs_hz) {
    if (!handle) return;
    static_cast<aegis::rt::DRFMCoreQ15*>(handle)->set_doppler_hz(fd_hz, fs_hz);
}

AEGIS_API void aegis_drfm_set_adc_bits(void* handle, int bits) {
    if (!handle) return;
    static_cast<aegis::rt::DRFMCoreQ15*>(handle)->set_adc_bits(bits);
}

AEGIS_API void aegis_drfm_process_iq16(
    void* handle,
    const int16_t* in_iq_interleaved,
    int16_t* out_iq_interleaved,
    std::size_t n_samples
) {
    if (!handle || !in_iq_interleaved || !out_iq_interleaved || n_samples == 0) return;
    auto* core = static_cast<aegis::rt::DRFMCoreQ15*>(handle);
    const auto* in_ptr = reinterpret_cast<const aegis::rt::IQ16*>(in_iq_interleaved);
    auto* out_ptr = reinterpret_cast<aegis::rt::IQ16*>(out_iq_interleaved);
    core->process_block(in_ptr, out_ptr, n_samples);
}

} // extern "C"
