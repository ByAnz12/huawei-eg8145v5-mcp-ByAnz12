# huawei-eg8145v5-mcp-ByAnz12

MCP server untuk modem Huawei **EG8145V5** (GPON ONT, Biznet) lewat web admin. Dipakai untuk membaca status modem dari asisten AI atau MCP client, tanpa membuka browser.

![Foto produk Huawei EG8145V5](docs/images/product-eg8145v5-1.jpg)

![Foto produk Huawei EG8145V5 (2)](docs/images/product-eg8145v5-2.jpg)
![Foto produk Huawei EG8145V5 (3)](docs/images/product-eg8145v5-3.jpg)
![Foto produk Huawei EG8145V5 (4)](docs/images/product-eg8145v5-4.jpg)

*Foto produk EG8145V5 diambil dari halaman produk resmi Huawei Enterprise (e.huawei.com). Hanya untuk referensi, bukan milik repo ini.*

## Deskripsi modem

Huawei EG8145V5 adalah GPON ONT (EchoLife) dengan 4 port LAN, dua radio Wi-Fi, dan web admin untuk status WAN, IPv6, WLAN, DHCP, dan optik. Firmware yang diuji: `V5R020C10S130`.

## Tool baca (read-only)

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

Peta menu lengkap (halaman, tool, dan status baca): [docs/menu-map.md](docs/menu-map.md).

## Tool tulis: UPnP

Ada tiga tool untuk mengubah UPnP (dua flag: `X_HW_MainUPnP` dan `X_HW_SlvUPnP`):

| Tool | Fungsi |
|---|---|
| `modem_upnp_plan` | Baca nilai sekarang, tampilkan perubahan, risiko, warning, dan rollback. **Tidak menulis.** |
| `modem_upnp_confirm1` | Konfirmasi 1: frasa `OK-<4 karakter plan>` (contoh `OK-8410`). Mengembalikan warning dan konfirmasi 2. **Tidak menulis.** |
| `modem_upnp_apply` | Apply: butuh `confirm1` dan `confirm2` (frasa `YAKIN-<4 karakter plan>`) yang cocok dengan plan terakhir. |

Aturan tool tulis:
- Tidak ada perubahan tanpa **plan** lebih dulu.
- Apply butuh **dua konfirmasi berurutan**. Konfirmasi 2 hanya muncul setelah konfirmasi 1 diterima.
- Plan **sekali pakai** dan kedaluwarsa dalam 10 menit.
- Setiap plan menampilkan **warning**. Baca dulu sebelum mengonfirmasi.
- Setelah apply, server membaca ulang nilai modem dan membandingkannya dengan target.
- Hanya satu perubahan per apply. WAN PPPoE/VLAN, IPv6 WAN, TR-069, ONT/OLT, DMZ, dan bridge mode tidak disentuh.

## Tool tulis: restart (reboot) modem

| Tool | Fungsi |
|---|---|
| `modem_restart_plan` | Baca status ONT sekarang, tampilkan dampak, warning, dan bahwa **tidak ada rollback**. **Tidak mengirim reboot.** |
| `modem_restart_confirm1` | Konfirmasi 1: frasa `OK-<4 karakter plan>`. Mengembalikan warning dan konfirmasi 2. **Tidak mengirim reboot.** |
| `modem_restart_apply` | Apply: butuh `confirm1` dan `confirm2` (frasa `YAKIN-<4 karakter plan>`). Mengirim perintah reboot. |

Restart memutus internet seluruh rumah atau toko selama beberapa menit dan memutus sesi web admin. Tidak bisa dibatalkan. Setelah apply, respon yang terputus bisa normal, jadi jangan kirim ulang. Tunggu beberapa menit, lalu cek dengan `modem_device_info`.

## Kebutuhan secrets

Kredensial web admin tidak disimpan di kode. Server membacanya dari file lokal:

- Lokasi default: `~/.config/huawei-modem-mcp/secrets.yaml` (bisa diganti lewat `HUAWEI_MODEM_SECRETS`).
- Isi: `MODEM_USER` dan `MODEM_PASSWORD`. Contoh ada di `secrets.example.yaml`.
- Izin file harus `600`. Server menolak jalan kalau izinnya lebih longgar.
- Jangan commit file hasil salinan. `.gitignore` sudah mengabaikannya.

Variabel lain:

| Nama | Wajib | Default | Keterangan |
|---|---|---|---|
| `HUAWEI_MODEM_HOST` | ya | (kosong) | Alamat IP web admin modem |
| `HUAWEI_MODEM_SECRETS` | tidak | `~/.config/huawei-modem-mcp/secrets.yaml` | Lokasi file kredensial |
| `HUAWEI_MODEM_PORT` | tidak | `80` | Port web admin |
| `HUAWEI_MODEM_STATE_DIR` | tidak | `~/.cache/huawei-modem-mcp` | Tempat menyimpan plan tulis (izin 600) |

## Batasan dan peringatan

- Modem hanya mengizinkan **satu sesi web**. Setiap pemanggilan tool login lalu logout, sehingga sesi browser admin yang sedang terbuka bisa ikut keluar. Jangan buka admin modem di browser saat apply.
- Login lewat script bisa ditolak modem. Kalau login gagal, server tidak mengulang, karena modem mengunci sesi setelah beberapa kali gagal.
- Jika IPv4 WAN berada di rentang privat (misalnya 10.x atau 100.64.x.x), ISP memakai CGNAT. Port forwarding di modem tidak bisa menerima koneksi masuk dari internet.
- Output tool berisi data live modem (IP, MAC, serial). Jangan tempel output asli ke issue atau chat publik.
- Jika apply mengembalikan "Remote end closed connection", jangan kirim ulang. Cek log modem (Config-Log, `Type:Set`) dulu.
- Gunakan tool tulis hanya setelah membaca plan dan menyetujuinya.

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

3. Atur alamat modem. Salin `launch.example.sh`, lalu ubah `HUAWEI_MODEM_HOST` sesuai alamat modem Anda.

## Uji manual (stdio)

```bash
printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' | HUAWEI_MODEM_HOST=<ip-modem> python3 server.py
```

Untuk memanggil satu tool, kirim `tools/call` dengan `name` salah satu tool. Setiap pemanggilan melakukan login satu kali.

## Mendaftarkan ke MCP client

```yaml
mcp_servers:
  huawei_modem:
    command: /path/to/launch.sh
    enabled: true
```

`launch.sh` harus mengekspor `HUAWEI_MODEM_HOST` lalu menjalankan `python3 /path/to/server.py`. Setelah perubahan konfigurasi, restart gateway atau client MCP agar tool muncul.

## Status pengujian

- Diuji live pada firmware `V5R020C10S130`: semua tool baca menghasilkan nilai nyata.
- Tool tulis UPnP diuji lewat plan dan mock lokal. Apply pernah dijalankan sekali pada modem toko dengan dua konfirmasi dan dibaca ulang.
- Firmware lain belum diuji. Parser membaca objek JavaScript dari halaman admin, jadi model atau firmware berbeda bisa menghasilkan data kosong atau salah urutan kolom.

## Lisensi

MIT. Lihat file [LICENSE](LICENSE).
