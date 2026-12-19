# huawei-eg8145v5-mcp-ByAnz12

MCP read-only untuk modem Huawei EG8145V5 (GPON ONT) via web admin: status WAN, IPv6, device info.

MCP server (stdio, Python stdlib) yang membaca status modem Huawei **EG8145V5** lewat halaman web admin.
Dipakai untuk memantau modem GPON ONT dari asisten AI/MCP client, tanpa membuka browser.

> **Read-only.** Server ini hanya membaca. Tidak ada tool untuk menulis, mengubah, atau menerapkan konfigurasi (tidak ada UPnP, DMZ, port mapping, atau setting WAN/IPv6).

## Tool yang tersedia

| Tool | Isi |
|---|---|
| `modem_wan_status` | Status WAN IPv4 dan IPv6, prefix delegasi |
| `modem_device_info` | Tipe, versi software, status registrasi ONT |
| `modem_lan_ipv4` | Interface LAN dan DHCP server IPv4 |
| `modem_ipv6_lan` | Prefix IPv6 LAN, DHCPv6, ULA |
| `modem_wlan_status` | Status WLAN per radio (SSID tidak ditampilkan) |
| `modem_eth_port_status` | Link, kecepatan, byte dan paket per port |
| `modem_optical_info` | Tegangan, suhu, bias, daya TX/RX optik |
| `modem_dhcp_status` | Status DHCP dan jumlah klien per interface |
| `modem_home_network` | Ringkasan perangkat terhubung (nama, MAC, IP tidak ditampilkan) |
| `modem_dhcpv6_status` | Jumlah lease DHCPv6 (alamat tidak ditampilkan) |
| `modem_route_status` | Ringkasan tabel routing per protokol/interface |
| `modem_ntp_status` | Status NTP dan zona waktu |
| `modem_alg_status` | Status ALG (FTP, SIP, PPTP, dll.) |
| `modem_port_trigger_status` | Jumlah port trigger dan yang aktif (nomor port tidak ditampilkan) |
| `modem_dhcp_static_status` | Jumlah reservasi DHCP static dan yang aktif (IP/MAC tidak ditampilkan) |
| `modem_static_route_status` | Jumlah route statis per interface (alamat tujuan tidak ditampilkan) |
| `modem_dns_status` | Status konfigurasi DNS (alamat DNS tidak ditampilkan) |
| `modem_upnp_plan` | **Tulis (plan):** baca nilai UPnP sekarang, tampilkan perubahan, risiko, warning, dan rollback. Tidak menulis ke modem |
| `modem_upnp_confirm1` | **Tulis (konfirmasi 1):** setuju dengan isi plan persis. Mengembalikan warning dan konfirmasi 2 |
| `modem_upnp_apply` | **Tulis (apply):** hanya jalan dengan konfirmasi 1 dan konfirmasi 2 yang cocok dengan plan terakhir. Plan sekali pakai |

Sumber data: /html/bbsp/common/wan_list.asp?1603 (IPv4) dan /html/bbsp/common/wanipv6state.asp (IPv6). Device info dan LAN dibaca dari halaman web admin yang sama.

Peta menu lengkap (halaman, tool yang sudah ada, dan status baca): [docs/menu-map.md](docs/menu-map.md).

## Tool tulis: peringatan penting

Tool tulis UPnP ada di repo ini, tapi:
- **Modem hanya mengizinkan satu sesi web.** Jangan buka halaman admin modem di browser saat apply.
- Setiap apply memerlukan **dua konfirmasi berurutan**: (1) setuju dengan isi plan, lalu (2) setuju dengan warning. Plan lama tidak bisa dipakai lagi setelah apply.
- Tool ini hanya menyentuh flag UPnP (MainUPnP dan SlvUPnP). WAN PPPoE/VLAN, IPv6 WAN, TR-069, ONT/OLT, DMZ, dan bridge mode **tidak** disentuh.
- Jika apply mengembalikan "Remote end closed connection", **jangan kirim ulang**. Cek log modem (Config-Log, `Type:Set`) dulu.
- Gunakan tool tulis hanya setelah Anda membaca plan dan menyetujuinya. Jangan menjalankan apply tanpa membaca plan.
- Rollback: buat plan baru dengan nilai lama, lalu dua konfirmasi baru.

## Status pengujian

- Diuji pada firmware **V5R020C10S130** dengan semua tool baca di atas, dan menghasilkan nilai nyata (uji live).
- Firmware lain belum diuji. Parser membaca objek JavaScript dari halaman admin, jadi model atau firmware berbeda bisa menghasilkan data kosong atau salah urutan kolom.

## Batasan
- Tool tulis baru diuji dengan dry run (plan) dan mock lokal. Apply belum diuji di modem sungguhan.

- Output tool berisi data live modem (IP, MAC, serial). Jangan tempel output asli ke issue atau chat publik.
- **Hanya baca.** Belum mendukung tulis. Menambah tool tulis butuh rancangan dan verifikasi terpisah.
- Belum ada tool untuk DMZ dan bridge mode (dikecualikan), serta akun SIP, TR-069, log, dan halaman yang memicu aksi.
- Tool baca (17) dan tool tulis UPnP (3). Tool tulis hanya UPnP; setelan lain belum ditambahkan.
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
