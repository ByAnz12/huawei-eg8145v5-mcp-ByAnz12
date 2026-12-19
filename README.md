# huawei-eg8145v5-mcp-ByAnz12

MCP read-only untuk modem Huawei EG8145V5 (GPON ONT) via web admin: status WAN, IPv6, device info.

MCP server (stdio, Python stdlib) yang membaca status modem Huawei **EG8145V5** lewat halaman web admin.
Dipakai untuk memantau modem GPON ONT dari asisten AI/MCP client, tanpa membuka browser.

> **Read-only.** Server ini hanya membaca. Tidak ada tool untuk menulis, mengubah, atau menerapkan konfigurasi (tidak ada UPnP, DMZ, port mapping, atau setting WAN/IPv6).

## Tool yang tersedia

| Tool | Isi |
|---|---|
| `modem_wan_status` | Status WAN IPv4 (PPPoE/DHCP): nama WAN, status link, IPv4, gateway, DNS. Status WAN IPv6: koneksi, alamat global, prefix delegation |
| `modem_device_info` | Tipe perangkat, serial, versi hardware/software, status registrasi ONT |
| `modem_lan_ipv4` | IP interface LAN dan konfigurasi DHCP server IPv4 |
| `modem_ipv6_lan` | Konfigurasi IPv6 LAN: prefix LAN, DHCPv6 server, ULA |
| `modem_wlan_status` | Status WLAN per radio: aktif, kanal, standar, keamanan, jumlah perangkat. Nama SSID tidak ditampilkan |
| `modem_eth_port_status` | Status port Ethernet LAN (link, kecepatan, duplex, byte dan paket) dan WAN Ethernet |
| `modem_optical_info` | Status optik ONT: tegangan, suhu, bias, daya TX dan RX (dBm) |
| `modem_dhcp_status` | Status DHCP server dan jumlah klien per antarmuka. IP klien tidak ditampilkan |
| `modem_home_network` | Ringkasan perangkat yang terhubung (total, online, per port). Nama, MAC, dan IP tidak ditampilkan |

Sumber data: /html/bbsp/common/wan_list.asp?1603 (IPv4) dan /html/bbsp/common/wanipv6state.asp (IPv6). Device info dan LAN dibaca dari halaman web admin yang sama.

## Status pengujian

- Diuji pada firmware **V5R020C10S130** dengan semua tool baca di atas, dan menghasilkan nilai nyata (uji live).
- Firmware lain belum diuji. Parser membaca objek JavaScript dari halaman admin, jadi model atau firmware berbeda bisa menghasilkan data kosong atau salah urutan kolom.

## Batasan

- Output tool berisi data live modem (IP, MAC, serial). Jangan tempel output asli ke issue atau chat publik.
- **Hanya baca.** Belum mendukung tulis. Menambah tool tulis butuh rancangan dan verifikasi terpisah.
- Belum mencakup DMZ, tabel routing, dan port mapping (hanya baca).
- Login web admin lewat script bisa ditolak modem. Kalau login gagal, server tidak mengulang, dan modem bisa mengunci sesi setelah beberapa kali gagal (cek di halaman admin modem).
- Modem hanya mengizinkan satu sesi web. Setiap pemanggilan tool login lalu logout, sehingga sesi browser admin yang sedang terbuka bisa ikut keluar.
- Kalau IPv4 WAN berada di rentang privat (misalnya 10.x atau 100.64.x.x), ISP memakai CGNAT. Port forwarding di modem tidak bisa menerima koneksi masuk dari internet.

## Persyaratan

- Python 3.10 atau lebih baru. Tanpa dependensi tambahan.
- Host yang menjalankan server bisa mengakses modem di port TCP 80.
- Akun web admin modem (biasanya akun yang disediakan ISP).

## Pemasangan

1. Clone repo ini.
2. Buat file kredensial lokal dari contoh. File ini **jangan** dimasukkan ke repo:

   ```bash
   mkdir -p ~/.config/huawei-modem-mcp
   cp secrets.example.yaml ~/.config/huawei-modem-mcp/secrets.yaml
   chmod 600 ~/.config/huawei-modem-mcp/secrets.yaml
   ```

   Isi `MODEM_USER` dan `MODEM_PASSWORD` dengan editor teks. Jangan menaruh nilainya di perintah shell, karena akan tersimpan di riwayat.

3. Server membaca file itu dan menolak jalan kalau izinnya lebih terbuka dari 600.
4. Atur alamat modem. Salin `launch.example.sh` lalu ubah `HUAWEI_MODEM_HOST` sesuai alamat modem Anda.

## Uji manual (stdio)

```bash
printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' | HUAWEI_MODEM_HOST=<ip-modem> python3 server.py
```

Untuk memanggil satu tool, kirim `tools/call` dengan `name` salah satu tool di atas. Setiap pemanggilan melakukan login satu kali.

## Mendaftarkan ke MCP client

Contoh untuk MCP client yang menjalankan server lewat perintah (`command`):

```yaml
mcp_servers:
  huawei_modem:
    command: /path/to/launch.sh
    enabled: true
```

`launch.sh` harus mengekspor `HUAWEI_MODEM_HOST` lalu menjalankan `python3 /path/to/server.py`. Setelah perubahan konfigurasi, restart gateway/client MCP agar tool muncul.

## Variabel lingkungan

| Nama | Wajib | Default | Keterangan |
|---|---|---|---|
| `HUAWEI_MODEM_HOST` | ya | (kosong) | Alamat IP web admin modem |
| `HUAWEI_MODEM_SECRETS` | tidak | `~/.config/huawei-modem-mcp/secrets.yaml` | Lokasi file kredensial |

## Lisensi

MIT. Lihat file [LICENSE](LICENSE).
