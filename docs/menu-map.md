# Peta menu admin EG8145V5

Dibuat dari `frame.asp` (menu asli modem) dan dibaca lewat GET saja (tanpa Apply/Save).
Kolom "Tool" berisi nama tool baca yang sudah ada untuk halaman itu. Nilai pribadi (IP, MAC, serial, SSID, akun) tidak ditulis di sini.

| Menu | Submenu | Halaman | Tool | Bisa dibaca |
|---|---|---|---|---|
| Status | WAN Information | `/html/bbsp/waninfo/waninfo.asp` | `modem_wan_status` | bisa dibaca (data) |
| Status | VoIP Information | `/html/voip/status/voipmaintain.asp` | - | kosong / tidak ada data |
| Status | WLAN Information | `/html/amp/wlaninfo/wlaninfo.asp` | `modem_wlan_status` | bisa dibaca (data) |
| Status | Home Network Information | `/html/amp/wificoverinfo/wlancoverinfo.asp` | - | bisa dibaca (data) |
| Status | Eth Port Information | `/html/amp/ethinfo/ethinfo.asp` | `modem_eth_port_status` | bisa dibaca (data) |
| Status | DHCP Information | `/html/bbsp/dhcpinfo/dhcpinfo.asp` | `modem_dhcp_status` | bisa dibaca (data) |
| Status | Optical Information | `/html/amp/opticinfo/opticinfo.asp` | `modem_optical_info` | bisa dibaca (data) |
| Status | Device Information | `/html/ssmp/deviceinfo/deviceinfo.asp` | `modem_device_info` | bisa dibaca (data) |
| Status | Remote Management | `/html/ssmp/RomteInfo/acsstatus.asp` | - | TR-069/ACS: dikecualikan |
| Status | User Device Information | `/html/bbsp/userdevinfo/userdevinfo.asp` | `modem_home_network` | bisa dibaca (data) |
| Status | Service Provisioning Status | `/html/ssmp/bss/bssinfo.asp` | - | bisa dibaca (data) |
| WAN | WAN Configuration | `/html/bbsp/wan/wan.asp` | - | WAN PPPoE/VLAN: dikecualikan |
| WAN | DHCP Client Option Configuration | `/html/bbsp/wandhcpoption/wandhcpoption.asp` | - | bisa dibaca (data) |
| WAN | DHCP Client Request Parameter | `/html/bbsp/wandhcppara/wandhcppara.asp` | - | bisa dibaca (data) |
| LAN | LAN Port Work Mode | `/html/bbsp/layer3/layer3.asp` | - | bisa dibaca (data) |
| LAN | LAN Host Configuration | `/html/bbsp/dhcp/dhcp.asp` | `modem_lan_ipv4` | bisa dibaca (data) |
| LAN | DHCP Server Configuration | `/html/bbsp/dhcpservercfg/dhcp2.asp` | - | bisa dibaca (data) |
| LAN | DHCP Server Option Configuration | `/html/bbsp/landhcpoption/landhcpoption.asp` | - | bisa dibaca (data) |
| LAN | DHCP Static IP Configuration | `/html/bbsp/dhcpstatic/dhcpstatic.asp` | `modem_dhcp_static_status` | bisa dibaca (data) |
| IPv6 | Default Route Configuration | `/html/bbsp/ipv6defaultroute/defaultroute.asp` | - | bisa dibaca (data) |
| IPv6 | Static Route Configuration | `/html/bbsp/ipv6staticroute/ipv6staticroute.asp` | - | bisa dibaca (data) |
| IPv6 | LAN Address Configuration | `/html/bbsp/lanaddress/lanaddress.asp` | `modem_ipv6_lan` | bisa dibaca (data) |
| IPv6 | DHCPv6 Static IP Configuration | `/html/bbsp/dhcpstaticaddr/dhcpstaticaddress.asp` | - | bisa dibaca (data) |
| IPv6 | DHCPv6 Information | `/html/bbsp/dhcpv6info/dhcpv6info.asp` | `modem_dhcpv6_status` | bisa dibaca (data) |
| WLAN | 2.4G Basic Network Settings | `/html/amp/wlanbasic/WlanBasic.asp?2G` | - | bisa dibaca (data) |
| WLAN | 2.4G Advanced Network Settings | `/html/amp/wlanadv/WlanAdvance.asp?2G` | - | form konfigurasi (nilai tidak tersedia sebagai status) |
| WLAN | 5G Basic Network Settings | `/html/amp/wlanbasic/WlanBasic.asp?5G` | - | bisa dibaca (data) |
| WLAN | 5G Advanced Network Settings | `/html/amp/wlanadv/WlanAdvance.asp?5G` | - | form konfigurasi (nilai tidak tersedia sebagai status) |
| WLAN | Automatic Wi-Fi Shutdown | `/html/amp/wifische/WlanSchedule.asp` | - | bisa dibaca (data) |
| WLAN | Wi-Fi Coverage Management | `/html/amp/wificovercfg/wifiCover.asp` | - | bisa dibaca (data) |
| Security | Firewall Level Configuration | `/html/bbsp/firewalllevel/firewalllevel.asp` | - | bisa dibaca (data) |
| Security | IP Filter Configuration | `/html/bbsp/ipincoming/ipincoming.asp` | - | bisa dibaca (data) |
| Security | MAC Filter Configuration | `/html/bbsp/macfilter/macfilter.asp` | - | bisa dibaca (data) |
| Security | WLAN MAC Filter Configuration | `/html/bbsp/wlanmacfilter/wlanmacfilter.asp` | - | bisa dibaca (data) |
| Security | Parental Control Configuration | `/html/bbsp/parentalctrl/parentalctrlstatus.asp` | - | kosong / tidak ada data |
| Security | DoS Configuration | `/html/bbsp/Dos/Dos.asp` | - | bisa dibaca (data) |
| Security | Device Access Control | `/html/bbsp/acl/acl.asp` | - | bisa dibaca (data) |
| Security | WAN Access Control Configuration | `/html/bbsp/wanacl/wanacl.asp` | - | bisa dibaca (data) |
| Route | Default Route Configuration | `/html/bbsp/route/route.asp` | - | bisa dibaca (data) |
| Route | Static Route Configuration | `/html/bbsp/staticroute/staticroute.asp` | `modem_static_route_status` | bisa dibaca (data) |
| Route | Dynamic Route Configuration | `/html/bbsp/dynamicroute/dynamicroute.asp` | - | bisa dibaca (data) |
| Route | Policy Route Configuration | `/html/bbsp/policyroute/policyroute.asp` | - | bisa dibaca (data) |
| Route | VLAN Binding Configuration | `/html/bbsp/vlanctc/vlanctc.asp` | - | bisa dibaca (data) |
| Route | Service Route Configuration | `/html/bbsp/serviceroute/serviceroute.asp` | - | bisa dibaca (data) |
| Route | Routing Table | `/html/bbsp/routeinfo/routeinfo.asp` | `modem_route_status` | bisa dibaca (data) |
| Forward Rules | DMZ Configuration | `/html/bbsp/dmz/dmz.asp` | - | DMZ: dikecualikan (instruksi user) |
| Forward Rules | Port Mapping Configuration | `/html/bbsp/portmapping/portmapping.asp` | - | kosong / tidak ada data |
| Forward Rules | Port Trigger Configuration | `/html/bbsp/porttrigger/porttrigger.asp` | `modem_port_trigger_status` | bisa dibaca (data) |
| Network Application | USB Application | `/html/ssmp/usbftp/usbhost.asp` | - | bisa dibaca (data) |
| Network Application | Home Sharing | `/html/ssmp/samba/samba.asp` | - | bisa dibaca (data) |
| Network Application | Media Sharing | `/html/ssmp/dlna/dlna.asp` | - | bisa dibaca (data) |
| Network Application | ALG Configuration | `/html/bbsp/alg/alg.asp` | `modem_alg_status` | bisa dibaca (data) |
| Network Application | UPnP Configuration | `/html/bbsp/upnp/upnp.asp` | - | UPnP: flag dibaca, belum jadi tool (lihat catatan) |
| Network Application | ARP Configuration | `/html/bbsp/arp/arp.asp` | - | bisa dibaca (data) |
| Network Application | Portal Configuration | `/html/bbsp/portal/portal.asp` | - | bisa dibaca (data) |
| Network Application | DDNS Configuration | `/html/bbsp/ddns/ddns.asp` | - | berisi kredensial: dilewati |
| Network Application | IGMP Configuration | `/html/bbsp/igmp/igmp.asp` | - | bisa dibaca (data) |
| Network Application | Intelligent Channel Configuration | `/html/bbsp/qossmart/qossmart.asp` | - | bisa dibaca (data) |
| Network Application | Terminal Limit Configuration | `/html/bbsp/accesslimit/accesslimit.asp` | - | bisa dibaca (data) |
| Network Application | ARP Ping | `/html/bbsp/arpping/arpping.asp` | - | aksi kirim ping: dilewati |
| Network Application | DNS Configuration | `/html/bbsp/dnsconfiguration/dnsconfigcommon.asp` | `modem_dns_status` | bisa dibaca (data) |
| Network Application | ARP Aging | `/html/bbsp/arpagetime/arpagetime.asp` | - | bisa dibaca (data) |
| Network Application | DSCP-to-Pbit Mapping | `/html/bbsp/dscptopbit/dscptopbit.asp` | - | bisa dibaca (data) |
| Voice | VoIP Basic Configuration | `/html/voip/voipinterface/voipinterface.asp` | - | berisi akun SIP: dilewati |
| Voice | VoIP Advanced Configuration | `/html/voip/voipuser/voipuser.asp` | - | berisi akun SIP: dilewati |
| Voice | SIP/H.248 Protocol Conversion | `/html/voip/changeprotocol/voipchangeprotocol.asp` | - | bisa dibaca (data) |
| System Tools | Restart | `/html/ssmp/reset/reset.asp` | - | aksi restart: dilewati |
| System Tools | Configuration File | `/html/ssmp/cfgfile/cfgfile.asp` | - | file konfigurasi: dilewati |
| System Tools | Firmware Upgrade | `/html/ssmp/fireware/firmware.asp` | - | aksi upgrade: dilewati |
| System Tools | Restore Default Configuration | `/html/ssmp/restore/restore.asp` | - | aksi restore: dilewati |
| System Tools | Upstream Port Configuration | `/html/ssmp/mainupportcfg/mainupportconfig.asp` | - | bisa dibaca (data) |
| System Tools | Maintenance | `/html/bbsp/maintenance/diagnosecommon.asp` | - | aksi diagnosa: dilewati |
| System Tools | VoIP Statistics | `/html/voip/statistic/voipstatistic.asp` | - | tidak dibuka |
| System Tools | VoIP Diagnosis | `/html/voip/diagnose/voipdiagnose.asp` | - | tidak dibuka |
| System Tools | Remote Mirror | `/html/bbsp/remotepktmirror/remotepktmirror.asp` | - | aksi mirror: dilewati |
| System Tools | User Log | `/html/ssmp/userlog/logview.asp` | - | log (berisi IP klien): dilewati |
| System Tools | Debug Log | `/html/ssmp/debuglog/debuglogview.asp` | - | log: dilewati |
| System Tools | Firewall Log | `/html/bbsp/firewalllog/firewalllogview.asp` | - | log: dilewati |
| System Tools | One-Click Diagnosis | `/html/ssmp/maintain/smartdiagnose.asp` | - | aksi diagnosa: dilewati |
| System Tools | ONT Authentication | `/html/amp/ontauth/passwordcommon.asp` | - | password ONT: dilewati |
| System Tools | Time Setting | `/html/ssmp/sntp/sntp.asp` | `modem_ntp_status` | bisa dibaca (data) |
| System Tools | TR-069 | `/html/ssmp/tr069/tr069.asp` | - | TR-069: dikecualikan (instruksi user) |
| System Tools | Advanced Power Management | `/html/ssmp/apm/apmcfg.asp` | - | bisa dibaca (data) |
| System Tools | Modify Login Password | `/html/ssmp/accoutcfg/accountadmin.asp` | - | password admin: dilewati |
| System Tools | Intelligent Channel Statistics | `/html/bbsp/qossmartstatistics/qossmartstatistics.asp` | - | bisa dibaca (data) |
| System Tools | Fault Info Collection | `/html/ssmp/collect/collectInfo.asp` | - | aksi kumpul info: dilewati |
| System Tools | Indicator Status Management | `/html/ssmp/ledcfg/ledcfg.asp` | - | bisa dibaca (data) |
| System Tools | Open Source Software Notice | `/html/ssmp/softnotice/opensfnotice.asp` | - | teks lisensi: dilewati |

## Tool baca yang ditambahkan dari menu ini

- `modem_wan_status`: Status WAN IPv4 dan IPv6, prefix delegasi
- `modem_device_info`: Tipe, versi software, status registrasi ONT
- `modem_lan_ipv4`: Interface LAN dan DHCP server IPv4
- `modem_ipv6_lan`: Prefix IPv6 LAN, DHCPv6, ULA
- `modem_wlan_status`: Status WLAN per radio (SSID tidak ditampilkan)
- `modem_eth_port_status`: Link, kecepatan, byte dan paket per port
- `modem_optical_info`: Tegangan, suhu, bias, daya TX/RX optik
- `modem_dhcp_status`: Status DHCP dan jumlah klien per interface
- `modem_home_network`: Ringkasan perangkat terhubung (nama, MAC, IP tidak ditampilkan)
- `modem_dhcpv6_status`: Jumlah lease DHCPv6 (alamat tidak ditampilkan)
- `modem_route_status`: Ringkasan tabel routing per protokol/interface
- `modem_ntp_status`: Status NTP dan zona waktu
- `modem_alg_status`: Status ALG (FTP, SIP, PPTP, dll.)
- `modem_port_trigger_status`: Jumlah port trigger dan yang aktif (nomor port tidak ditampilkan)
- `modem_dhcp_static_status`: Jumlah reservasi DHCP static dan yang aktif (IP/MAC tidak ditampilkan)
- `modem_static_route_status`: Jumlah route statis per interface (alamat tujuan tidak ditampilkan)
- `modem_dns_status`: Status konfigurasi DNS (alamat DNS tidak ditampilkan)
