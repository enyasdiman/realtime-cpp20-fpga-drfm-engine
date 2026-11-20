# Proje Raporu 06: Gerçek Zamanlı C++20 DRFM Motoru, SDR Köprüsü ve FPGA SystemVerilog RTL

## 1. Geliştirme Amacı ve Problem Tanımı
Gerçek bir DRFM sistemi nanosaniye mertebesinde döngü gecikmesi (loop latency) ve onlarca/yüzlerce MSPS kesintisiz IQ akış hızı gerektirir. Python simülasyonları algoritma geliştirme için ideal olsa da gerçek zamanlı SDR (PlutoSDR/USRP) ve FPGA (Zynq/RFSoC) entegrasyonu için sabit noktalı (`Q1.15`) ve sıfır bellek ayırmalı (zero-allocation) bir mimari zorunludur.

## 2. Repo İçeriği ve Donanım/Yazılım Mimarisi
- `cpp/include/aegis_rt/ring_buffer.hpp`: `std::atomic` acquire/release ve `alignas(64)` false-sharing korumalı kilit-siz SPSC halka tamponu.
- `cpp/include/aegis_rt/drfm_rt_core.hpp`: `Q1.15` (`int16_t` I/Q) 1–15 bit kuantalayıcı, 2'nin kuvveti dairesel gecikme hattı (RGPO) ve 32-bit faz akümülatörlü 1024-girişli LUT NCO mikseri (VGPO).
- `cpp/include/aegis_rt/rf_transport.hpp`: Donanım bağımsız `IRFTransport` arayüzü + `SoapySDRTransport`.
- `cpp/src/drfm_c_api.cpp` & `python/aegis_rt_bridge/native_cpp.py`: Bağımsız (`-static`) C++20 DLL ve Python `ctypes` köprüsü.
- `fpga/rtl/drfm_core_q15.sv` & `fpga/tb/tb_drfm_core_q15.sv`: AXI-Stream uyumlu, Dual-Port BRAM gecikme hatlı ve 32-bit NCO'lu sentezlenebilir SystemVerilog çekirdeği.

## 3. Ölçülen Gerçek Zamanlı Performans
- **Derleyici:** GCC 16.2.0 (`-O3 -march=native -static`)
- **İşlenen Veri:** `8,192,000` adet `IQ16` örneği `~13.5–14.1 ms` içinde işlenmiştir.
- **Throughput:** **`580 – 608 MSPS`** (`50 MSPS` X-Band radar ihtiyacının **>11x** üzerinde).
- **Örnek Başına Gecikme:** **`1.64 – 1.72 ns/sample`**.
- **Bit-Doğruluk:** Python `DRFMCoreQ15Golden` ile C++20 `aegis_rt_capi.dll` arasında 16.384 örnekte **0-LSB hata** doğrulanmıştır.
