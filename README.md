# 06 — Real-Time C++20 DRFM Engine (~590 MSPS), SoapySDR & SystemVerilog FPGA RTL

**Lock-Free SPSC Ring Buffer, Bit-Exact Q1.15 C++20 Core (`1.70 ns/sample`), Python Native DLL Bridge, SoapySDR Transport & Synthesizable AXI-Stream FPGA Core**

Bu proje, Python/MATLAB üzerinde doğrulanan DRFM algoritmasını gerçek zamanlı donanım sınırına taşır:
- **C++20 Lock-Free Streaming:** Cache-line hizalı (`alignas(64)`) SPSC halka tamponu + sıfır bellek ayırmalı `Q1.15` DRFM çekirdeği (**580–608 MSPS**, **1.64–1.72 ns/sample**).
- **Python Native Köprüsü (`aegis_rt_capi.dll`):** Python'dan `ctypes` ile doğrudan C++20 motorunu çağırır ve altın modelle **0-LSB bit-birebir** eşleşir.
- **SDR & FPGA Hazırlığı:** `IRFTransport` / `SoapySDRTransport` (PlutoSDR, BladeRF, USRP) ve Zynq/RFSoC uyumlu sentezlenebilir **SystemVerilog** AXI-Stream RTL (`drfm_core_q15.sv`) + testbench + `$readmemh` hex test vektörleri.

## Görsel Çıktı
![C++20 Real-Time Throughput & Fixed-Point Purity](assets/rt_cpp20_benchmark.png)

## Hızlı Başlangıç
```powershell
# C++20 Benchmark & DLL Derleme (Windows):
powershell -ExecutionPolicy Bypass -File .\scripts\setup_cpp_hil.ps1

# Python <-> C++20 Bit-Exact & Verilog Vektör Testleri:
python -m unittest discover -s tests -v
```

## Detaylı Mühendislik Raporu
Donanım mimarisi, bellek hizalama, sabit noktalı Q1.15 tasarımı ve FPGA sentez notları için bkz: [docs/PROJECT_REPORT.md](docs/PROJECT_REPORT.md).

---

## Yasal ve Akademik Kullanım Beyanı (Academic & Regulatory Disclaimer)

Bu yazılım ve donanım tanımlama modelleri **yalnızca akademik araştırma, sinyal işleme algoritmalarının matematiksel doğrulaması ve kapalı devre laboratuvar (kablolu/zayıflatıcılı) testleri** amacıyla geliştirilmiştir. Açık radyo frekans (RF) spektrumunda yetkisiz yayın, karıştırma (jamming) veya aldatma yapılması ulusal ve uluslararası spektrum düzenlemelerine (BTK / 5809 sayılı Elektronik Haberleşme Kanunu, FCC, ETSI) aykırıdır; tüm yasal sorumluluk kullanıcıya aittir.

## Lisans

Bu proje [MIT Lisansı](LICENSE) altında lisanslanmıştır (`Copyright (c) 2026 Eda Nur Yasdıman`).
