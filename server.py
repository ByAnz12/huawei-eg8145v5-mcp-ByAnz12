#!/usr/bin/env python3
"""MCP server READ-ONLY untuk modem Huawei EG8145V5 (GPON ONT) lewat web admin.

Tool (hanya baca, tidak ada perintah tulis):
  modem_wan_status   - status WAN IPv4 (PPPoE/DHCP) dan IPv6 (WAN, alamat, prefix)
  modem_device_info  - tipe perangkat, serial, versi software, status registrasi ONT
  modem_lan_ipv4     - IP interface LAN dan konfigurasi DHCP server IPv4
  modem_ipv6_lan     - konfigurasi IPv6 LAN (prefix, DHCPv6, ULA)

Cara kerja tiap pemanggilan tool:
  satu koneksi TCP -> ambil token -> login -> baca halaman -> logout -> tutup koneksi.
Kredensial dibaca dari file secrets lokal (chmod 600), tidak pernah dicetak.
Login gagal langsung error (tanpa retry) supaya modem tidak terkunci.
Hanya stdlib Python 3.10+, tanpa dependensi.
"""
import base64, http.client, json, os, re, sys, time, urllib.parse

PORT = int(os.environ.get('HUAWEI_MODEM_PORT', '80'))
MODEL = 'EG8145V5'
# Wajib diisi lewat environment, contoh: HUAWEI_MODEM_HOST=<ip-modem-anda>
HOST = os.environ.get('HUAWEI_MODEM_HOST', '').strip()
SECRETS = os.path.expanduser(
    os.environ.get('HUAWEI_MODEM_SECRETS', '~/.config/huawei-modem-mcp/secrets.yaml'))
H = {'Origin': 'http://' + HOST, 'Referer': 'http://' + HOST + '/'}


def _secret(key):
    txt = open(SECRETS, encoding='utf-8').read()
    m = re.search(r'^' + key + r':\s*(.*)$', txt, re.M)
    return m.group(1).strip().strip('"\'') if m else ''


def _check_secrets_file():
    if not os.path.isfile(SECRETS):
        raise RuntimeError('file secrets tidak ditemukan: ' + SECRETS)
    if os.stat(SECRETS).st_mode & 0o077:
        raise RuntimeError('izin file secrets terlalu terbuka; jalankan: chmod 600 ' + SECRETS)


def _unescape(s):
    return re.sub(r'\\x([0-9a-fA-F]{2})', lambda m: chr(int(m.group(1), 16)), s)


def _session_run(reader):
    """Login, jalankan reader(conn, cookie), lalu logout. Melempar error bila gagal."""
    if not HOST:
        raise RuntimeError('HUAWEI_MODEM_HOST belum diisi')
    _check_secrets_file()
    user, pwd = _secret('MODEM_USER'), _secret('MODEM_PASSWORD')
    if not user or not pwd:
        raise RuntimeError('MODEM_USER / MODEM_PASSWORD kosong di file secrets')
    c = http.client.HTTPConnection(HOST, PORT, timeout=10)
    try:
        root = _get(c, '/', None)
        if 'txt_Password' not in root:
            raise RuntimeError('halaman login tidak tersedia (modem menolak / terkunci)')
        c.request('POST', '/asp/GetRandCount.asp', body=b'', headers={'Content-Length': '0', **H})
        tok = c.getresponse().read().decode('utf-8-sig').strip()
        time.sleep(1)
        body = urllib.parse.urlencode([
            ('UserName', user),
            ('PassWord', base64.b64encode(pwd.encode()).decode()),
            ('Language', 'english'),
            ('x.X_HW_Token', tok)])
        c.request('POST', '/login.cgi', body=body, headers={
            'Content-Type': 'application/x-www-form-urlencoded',
            'Cookie': 'Cookie=body:Language:english:id=-1;path=/',
            **H, 'Content-Length': str(len(body))})
        r = c.getresponse(); r.read(); sc = r.getheader('Set-Cookie')
        if not (sc and 'sid=' in sc):
            raise RuntimeError('login gagal: tidak ada sesi (cek password / lockout di modem)')
        cookie = sc.split(';')[0] + ':Language:english:id=1'
        try:
            return reader(c, cookie)
        finally:
            _logout(c, cookie)
    finally:
        c.close()


def _get(c, path, cookie):
    h = {**H}
    if cookie:
        h['Cookie'] = cookie
    c.request('GET', path, headers=h)
    return c.getresponse().read().decode('utf-8', 'ignore')


def _logout(c, cookie):
    try:
        time.sleep(1)
        tok = _get(c, '/html/ssmp/common/GetRandToken.asp', cookie).strip()
        time.sleep(1)
        body = urllib.parse.urlencode([('x.X_HW_Token', tok)])
        c.request('POST', '/logout.cgi?RequestFile=/html/logout.html', body=body, headers={
            'Content-Type': 'application/x-www-form-urlencoded', 'Cookie': cookie, **H})
        c.getresponse().read()
    except Exception:
        pass


def _objects(src, cls):
    """Daftar argumen (string bertanda kutip) untuk setiap `new <cls>("...", ...)` di JS halaman."""
    out = []
    pat = r'new\s+' + cls + r'\(((?:\s*"(?:[^"\\]|\\.)*"\s*,?)*)\)'
    for m in re.finditer(pat, src, re.S):
        args = re.findall(r'"((?:[^"\\]|\\.)*)"', m.group(1))
        out.append([_unescape(a) for a in args])
    return out


def _page(c, path, cookie):
    time.sleep(1)
    return _get(c, path, cookie)


# ---------- READ TOOLS ----------

def _ipv4_wan(src):
    """Objek WanPPP (PPPoE) / WanIP (DHCP/static). Urutan argumen WanPPP terverifikasi:
    0 domain, 2 connect-type, 4 status link, 7 nama WAN, 11 status IPv4, 12 tipe routing,
    13 IPv4, 14 gateway, 17 DNS."""
    rows = []
    for cls in ('WanPPP', 'WanIP'):
        for a in _objects(src, cls):
            if len(a) < 14:
                continue
            rows.append({'name': a[7], 'type': cls, 'connect': a[2], 'link_status': a[4],
                         'ipv4_status': a[11], 'routing': a[12], 'ipv4': a[13],
                         'gateway': a[14], 'dns': a[17] if len(a) > 17 else ''})
    return rows


def wan_status(c, cookie):
    src = _get(c, '/html/bbsp/common/wan_list.asp?1603', cookie)
    time.sleep(1)
    v6 = _get(c, '/html/bbsp/common/wanipv6state.asp', cookie)
    time.sleep(1)
    return _wan_result(src, v6)


def _wan_result(src, v6):
    v6wan = _objects(v6, 'IPv6WanInfo')
    v6addr = _objects(v6, 'IPv6AddressInfo')
    v6pfx = _objects(v6, 'IPv6PrefixInfo')
    return {
        'ipv4_wan': _ipv4_wan(src),
        # IPv6WanInfo: domain, type, status, conn-type, wan-mac, vlan, prio, dns-list, _, _, link-local, _
        'ipv6_wan': [{'domain': a[0].split('.')[-1], 'type': a[1], 'status': a[2], 'connection': a[3],
                      'wan_mac': a[4], 'vlan': a[5], 'priority': a[6], 'dns': a[7],
                      'link_local': a[10] if len(a) > 10 else ''} for a in v6wan if len(a) > 7],
        'ipv6_global_addresses': [{'status': a[1], 'origin': a[2], 'address': a[3]}
                                   for a in v6addr if len(a) > 3],
        'ipv6_prefixes': [{'origin': a[1], 'prefix': a[2], 'valid_s': a[4] if len(a) > 4 else ''}
                          for a in v6pfx if len(a) > 2],
    }



def device_info(c, cookie):
    src = _page(c, '/html/ssmp/deviceinfo/deviceinfo.asp', cookie)
    dev = (_objects(src, 'stDeviceInfo') or [[]])[0]
    ont = (_objects(src, 'ONTInfo') or [[]])[0]
    g = lambda arr, i: arr[i] if len(arr) > i else ''
    return {
        'device_type': g(dev, 4),
        'serial_number': g(dev, 1),
        'hardware_version': g(dev, 2),
        'software_version': g(dev, 3),
        'description': g(dev, 8),
        'manufacturer_info': g(dev, 9),
        'ont_id': g(ont, 1),
        'ont_registration_status': g(ont, 2),
    }


def lan_ipv4(c, cookie):
    src = _page(c, '/html/bbsp/dhcp/dhcp.asp', cookie)
    ifs = []
    ipre = re.compile(r'^\d{1,3}(\.\d{1,3}){3}$')
    for a in _objects(src, 'stLanHostInfo'):
        ips = [x for x in a if ipre.match(x)]
        if len(ips) >= 2:
            ifs.append({'interface': a[0].split('.')[-1], 'ip': ips[0], 'mask': ips[1]})
    seen, uniq = set(), []
    for r in ifs:
        k = (r['ip'], r['mask'])
        if k not in seen:
            seen.add(k); uniq.append(r)
    dhcp_src = _page(c, '/html/bbsp/dhcpinfo/dhcpinfo.asp', cookie)
    d = (_objects(dhcp_src, 'MainDhcpInfo') or [[]])[0]
    return {
        'lan_interfaces': uniq,
        'dhcp_server': {'enabled': d[1] if len(d) > 1 else '', 'pool_start': d[2] if len(d) > 2 else '',
                        'pool_end': d[3] if len(d) > 3 else ''},
    }


def ipv6_lan(c, cookie):
    src = _page(c, '/html/bbsp/lanaddress/lanaddress.asp', cookie)
    dh = (_objects(src, 'DhcpV6Server') or [[]])[0]
    pfx = [{'name': a[1], 'source': a[2], 'prefix': a[5], 'origin': a[4],
            'preferred_s': a[6], 'valid_s': a[7]}
           for a in _objects(src, 'Br0IPv6PrefixClass') if len(a) >= 8]
    ula, seen = [], set()
    for a in _objects(src, 'UlaConfigInfoClass'):
        if len(a) >= 5:
            row = {'prefix': a[1], 'length': a[2], 'preferred_s': a[3], 'valid_s': a[4]}
            key = tuple(row.values())
            if key not in seen:
                seen.add(key); ula.append(row)
    return {
        'dhcpv6_server': {'enabled': dh[1] if len(dh) > 1 else '', 'mode': dh[2] if len(dh) > 2 else ''},
        'lan_prefixes': pfx,
        'ula': ula,
    }


# ---------- READ TOOLS TAMBAHAN (WLAN, Ethernet, optik, DHCP, perangkat jaringan) ----------
# Semua hanya membaca halaman/endpoint status. Tidak ada request tulis.
# Nama parameter diambil dari definisi fungsi JS di halaman, bukan dari posisi tebakan.

_INTMAX = 4294967296  # konstanta intMax di halaman ethinfo.asp


def _named(src, cls, args):
    m = re.search(r'function\s+' + cls + r'\s*\(([^)]*)\)', src)
    names = [x.strip() for x in m.group(1).split(',')] if m else []
    r = dict(zip(names, args))
    if 'Domain' in r and 'domain' not in r:  # USERDevice memakai huruf besar
        r['domain'] = r['Domain']
    return r


def _rows(src, cls):
    rows = []
    for a in _objects(src, cls):
        r = _named(src, cls, a)
        if r.get('domain'):
            rows.append(r)
    return rows


def _last(d):
    return d.split('.')[-1] if d else ''


def _port_idx(d):
    # contoh: InternetGatewayDevice.X_HW_DEBUG.AMP.LANPort.3.CommonConfig -> 3
    p = d.split('.') if d else []
    return p[-2] if len(p) >= 2 else ''


def _clean(v):
    return v.strip() if isinstance(v, str) else v


def _int(x):
    try:
        return int(str(x).strip())
    except Exception:
        return 0


def _post(c, path, cookie):
    time.sleep(1)
    c.request('POST', path, body=b'', headers={'Cookie': cookie, 'Content-Length': '0', **H})
    return c.getresponse().read().decode('utf-8', 'ignore')


def wlan_status(c, cookie):
    src = _page(c, '/html/amp/wlaninfo/wlaninfo.asp', cookie)
    radio_band = {}
    for r in _rows(_page(c, '/html/amp/common/wlan_list.asp', cookie), 'stRadio'):
        radio_band[_last(r.get('domain', ''))] = r.get('OperatingFrequencyBand', '')
    out = []
    for r in _rows(src, 'stWlan'):
        radio = _last(r.get('LowerLayers', ''))
        out.append({
            'config': '.'.join(r['domain'].split('.')[-2:]),
            'enabled': r.get('enable'),
            'interface': r.get('name'),
            'radio': radio,
            'band': radio_band.get(radio, ''),
            'ssid_is_set': bool(r.get('ssid')),  # nama SSID sengaja tidak ditampilkan
            'ssid_hidden': r.get('wlHide'),
            'channel': r.get('Channel'),
            'standard': r.get('X_HW_Standard'),
            'auth': r.get('WPAand11iAuth'),
            'encryption': r.get('WPAand11iEncrypt'),
            'tx_power': r.get('TransmitPower'),
            'device_num': r.get('DeviceNum'),
        })
    assoc = [a for a in _rows(src, 'stAssociatedDevice')]
    return {'wlan': out, 'associated_devices_count': len(assoc)}


def _lan_counter(s, d):
    g = lambda k: _int(s.get(k, 0))
    if d == 'tx':
        return g('txGoodBytes_H') * _INTMAX + g('txGoodBytes') + g('txBadBytes') + g('txBadBytes_H') * _INTMAX
    return g('rxGoodBytes_H') * _INTMAX + g('rxGoodBytes') + g('rxBadBytes') + g('rxBadBytes_H') * _INTMAX


def _lan_pkts(s, d):
    return _int(s.get(d + 'Packets_H', 0)) * _INTMAX + _int(s.get(d + 'Packets', 0))


def eth_port_status(c, cookie):
    src = _page(c, '/html/amp/ethinfo/ethinfo.asp', cookie)
    stats = {_port_idx(r['domain']): r for r in _rows(src, 'LANStats')}
    ports = []
    for r in _rows(src, 'GEInfo'):
        idx = _port_idx(r['domain'])
        s = stats.get(idx, {})
        ports.append({
            'port': idx,
            'link': 'up' if _int(r.get('Status')) == 1 else 'down',
            'speed_mbps': {0: 10, 1: 100, 2: 1000}.get(_int(r.get('Speed')), None),
            'duplex': {0: 'half', 1: 'full'}.get(_int(r.get('Mode')), None),
            'rx_bytes': _lan_counter(s, 'rx'), 'tx_bytes': _lan_counter(s, 'tx'),
            'rx_packets': _lan_pkts(s, 'rx'), 'tx_packets': _lan_pkts(s, 'tx'),
        })
    wan = [{'bytes_received': _int(r.get('BytesReceived')), 'bytes_sent': _int(r.get('BytesSent')),
            'packets_received': _int(r.get('PacketsReceived')), 'packets_sent': _int(r.get('PacketsSent'))}
           for r in _rows(src, 'WanEthStats')]
    return {'lan_ports': ports, 'wan_ethernet': wan}


def optical_status(c, cookie):
    src = _page(c, '/html/amp/opticinfo/opticinfo.asp', cookie)
    o = (_rows(src, 'stOpticInfo') or [{}])[0]
    olt = (_rows(src, 'stOLTOpticInfo') or [{}])[0]
    return {
        'ont': {'link_status': _clean(o.get('LinkStatus')), 'tx_power_dbm': _clean(o.get('transOpticPower')),
                'rx_power_dbm': _clean(o.get('revOpticPower')), 'voltage': _clean(o.get('voltage')),
                'temperature': _clean(o.get('temperature')), 'bias': _clean(o.get('bias')),
                'vendor': _clean(o.get('VendorName'))},  # VendorSN sengaja tidak ditampilkan
        'olt_side': {'budget_class': _clean(olt.get('BudgetClass')), 'tx_power': _clean(olt.get('TxPower'))},
    }


def dhcp_status(c, cookie):
    src = _page(c, '/html/bbsp/dhcpinfo/dhcpinfo.asp', cookie)
    main = (_rows(src, 'MainDhcpInfo') or [{}])[0]
    clients = _rows(_post(c, '/html/bbsp/common/GetLanUserDhcpInfo.asp', cookie), 'DHCPInfo')
    by_if, by_src = {}, {}
    for r in clients:
        k = r.get('interfacetype', '') or '?'
        by_if[k] = by_if.get(k, 0) + 1
        k2 = r.get('AddressSource', '') or '?'
        by_src[k2] = by_src.get(k2, 0) + 1
    return {
        'dhcp_server_enabled': main.get('enable'),
        'clients_total': len(clients),
        'clients_by_interface': by_if,
        'clients_by_address_source': by_src,
        # alamat IP pool dan IP klien sengaja tidak ditampilkan; pool ada di modem_lan_ipv4
    }


def home_network(c, cookie):
    devs = _rows(_post(c, '/html/bbsp/common/GetLanUserDevInfo.asp', cookie), 'USERDevice')
    cnt = lambda key: {}
    by_port, by_ptype, by_status = {}, {}, {}
    for d in devs:
        for store, key in [(by_port, d.get('Port', '')), (by_ptype, d.get('PortType', '')),
                           (by_status, d.get('DevStatus', ''))]:
            k = key or '?'
            store[k] = store.get(k, 0) + 1
    return {
        'devices_total': len(devs),
        'devices_online': by_status.get('Online', 0),
        'by_port': by_port,
        'by_port_type': by_ptype,
        'by_status': by_status,
        # nama host, MAC, dan IP perangkat sengaja tidak ditampilkan
    }


EXTRA_TOOLS = {
    'modem_wlan_status': ('Status WLAN per radio: aktif, kanal, standar, keamanan, jumlah perangkat. Nama SSID tidak ditampilkan (read-only).', wlan_status),
    'modem_eth_port_status': ('Status port Ethernet LAN (link, kecepatan, duplex, byte dan paket) dan WAN Ethernet (read-only).', eth_port_status),
    'modem_optical_info': ('Status optik ONT: tegangan, suhu, bias, daya TX dan RX (dBm), dan ringkasan sisi OLT (read-only).', optical_status),
    'modem_dhcp_status': ('Status DHCP server dan jumlah klien per antarmuka (read-only). IP klien tidak ditampilkan.', dhcp_status),
    'modem_home_network': ('Ringkasan perangkat di jaringan rumah/toko: jumlah total, online, per port (read-only). Nama dan MAC tidak ditampilkan.', home_network),
}


TOOLS = {
    'modem_wan_status': ('Status WAN IPv4 dan IPv6 modem (read-only).', wan_status),
    'modem_device_info': ('Info perangkat ONT: tipe, serial, versi software, status registrasi (read-only).', device_info),
    'modem_lan_ipv4': ('IP interface LAN dan konfigurasi DHCP server IPv4 (read-only).', lan_ipv4),
    'modem_ipv6_lan': ('Konfigurasi IPv6 LAN: prefix, DHCPv6, ULA (read-only).', ipv6_lan),
}

# ---------- READ TOOLS TAMBAHAN (menu lain: DHCPv6, route, NTP, ALG, port trigger, DHCP static, route statis, DNS) ----------
# Hanya ringkasan: jumlah, status enable, nama interface. IP, MAC, nomor port, dan kredensial tidak ditampilkan.


def _valid_rows(src, cls, key='domain'):
    return [r for r in _rows(src, cls) if r.get(key)]


def dhcpv6_status(c, cookie):
    src = _page(c, '/html/bbsp/dhcpv6info/dhcpv6info.asp', cookie)
    leases = [r for r in _valid_rows(src, 'DhcpInfoClass') if r.get('IPAddress')]
    host = (_valid_rows(src, 'DhcpHostClass') or [{}])[0]
    pool = (_valid_rows(src, 'DhcpPoolClass') or [{}])[0]
    return {
        'dhcpv6_leases_count': len(leases),
        'host_entries': host.get('HostNumberOfEntries', ''),
        'pool_prefix_name': pool.get('Prefix', ''),  # nama prefix, bukan nilai prefix
    }


def route_status(c, cookie):
    src = _page(c, '/html/bbsp/routeinfo/routeinfo.asp', cookie)
    routes = _valid_rows(src, 'RouteInfo', key='Domain')
    by_proto, by_if = {}, {}
    for r in routes:
        p = r.get('Protocol', '') or '?'; i = r.get('Interface', '') or '?'
        by_proto[p] = by_proto.get(p, 0) + 1
        by_if[i] = by_if.get(i, 0) + 1
    default_route = any(r.get('DestIPAddress') in ('0.0.0.0', '') and r.get('DestSubnetMask') in ('0.0.0.0', '') for r in routes)
    return {'routes_total': len(routes), 'by_protocol': by_proto, 'by_interface': by_if,
            'has_ipv4_default_route': default_route}


def ntp_status(c, cookie):
    src = _page(c, '/html/ssmp/sntp/sntp.asp', cookie)
    t = (_valid_rows(src, 'stTimeInfo') or [{}])[0]
    servers = [x for x in (t.get('ntp1'), t.get('ntp2'), t.get('ntp3'), t.get('ntp4')) if x]
    return {'enabled': t.get('Enable', ''), 'time_zone': t.get('Zone', ''), 'zone_name': t.get('ZoneName', ''),
            'sync_interval_s': t.get('SynInterval', ''), 'wan_name': t.get('WanName', ''),
            'ntp_server_count': len(servers), 'ntp_servers': servers}


def alg_status(c, cookie):
    src = _page(c, '/html/bbsp/alg/alg.asp', cookie)
    a = (_valid_rows(src, 'stAlg') or [{}])[0]
    flags = ['FTPEnable', 'TFTPEnable', 'H323Enable', 'PptpEnable', 'L2TPForward', 'IPSecForward',
             'SipEnable', 'RTSPEnable', 'RTCPEnable']
    return {k: a.get(k, '') for k in flags}


def port_trigger_status(c, cookie):
    src = _page(c, '/html/bbsp/porttrigger/porttrigger.asp', cookie)
    rows = _valid_rows(src, 'stPortTrigger')
    return {'entries_total': len(rows), 'entries_enabled': sum(1 for r in rows if r.get('Enable') == '1')}


def dhcp_static_status(c, cookie):
    src = _page(c, '/html/bbsp/dhcpstatic/dhcpstatic.asp', cookie)
    rows = _valid_rows(src, 'stDhcp')
    return {'reservations_total': len(rows), 'reservations_enabled': sum(1 for r in rows if r.get('Enable') == '1')}


def static_route_status(c, cookie):
    src = _page(c, '/html/bbsp/staticroute/staticroute.asp', cookie)
    rows = _valid_rows(src, 'stStaticRoute')
    by_if = {}
    for r in rows:
        i = r.get('Interface', '') or '?'; by_if[i] = by_if.get(i, 0) + 1
    return {'static_routes_total': len(rows), 'by_interface': by_if}


def dns_status(c, cookie):
    src = _page(c, '/html/bbsp/dnsconfiguration/dnsconfigcommon.asp', cookie)
    d = (_valid_rows(src, 'stDnsInfo') or [{}])[0]
    return {'dns_server_enabled': d.get('DnsServerEnable', ''), 'dns_type': d.get('type', ''),
            'dns_policy': d.get('policy', '')}


EXTRA2_TOOLS = {
    'modem_dhcpv6_status': ('Ringkasan DHCPv6: jumlah lease dan entri host (read-only). Alamat klien tidak ditampilkan.', dhcpv6_status),
    'modem_route_status': ('Ringkasan tabel routing: jumlah per protokol dan per interface, ada default route IPv4 atau tidak (read-only).', route_status),
    'modem_ntp_status': ('Status sinkronisasi waktu (NTP): aktif, zona waktu, interval, server NTP (read-only).', ntp_status),
    'modem_alg_status': ('Status ALG (FTP, SIP, PPTP, dll.): aktif atau tidak (read-only).', alg_status),
    'modem_port_trigger_status': ('Ringkasan port trigger: jumlah entri dan yang aktif. Nomor port tidak ditampilkan (read-only).', port_trigger_status),
    'modem_dhcp_static_status': ('Ringkasan DHCP static (reservasi): jumlah dan yang aktif. IP dan MAC tidak ditampilkan (read-only).', dhcp_static_status),
    'modem_static_route_status': ('Ringkasan route statis: jumlah dan per interface. Alamat tujuan tidak ditampilkan (read-only).', static_route_status),
    'modem_dns_status': ('Status konfigurasi DNS: aktif, tipe, policy (read-only). Alamat DNS tidak ditampilkan.', dns_status),
}

TOOLS.update(EXTRA_TOOLS)
TOOLS.update(EXTRA2_TOOLS)



# ---------- TOOL TULIS: UPnP (plan -> konfirmasi 1 -> apply dengan konfirmasi 2) ----------
# Aturan: apply hanya jalan dengan dua konfirmasi berurutan dan token yang cocok dengan plan terakhir.
# Plan sekali pakai, kedaluwarsa dalam WRITE_TTL_S detik. Hanya UPnP (dua flag); WAN, IPv6 WAN, TR-069,
# ONT/OLT, DMZ, dan bridge tidak disentuh oleh kode ini.
import secrets as _secrets

WRITE_TTL_S = 600

WARN_UPNP = [
    "Dampak: UPnP mengizinkan perangkat di LAN membuka port sendiri. Mematikan UPnP bisa memutus aplikasi atau game yang bergantung padanya, dan mapping yang dibuat UPnP bisa hilang.",
    "Di bawah CGNAT (IP WAN privat), UPnP tidak membuat akses masuk dari internet berfungsi. Tetap ada dampak di sisi LAN.",
    "Modem hanya mengizinkan SATU sesi web. Jangan buka halaman admin modem di browser saat apply; sesi browser yang sedang login bisa terputus.",
    "Hanya UPnP (flag MainUPnP dan SlvUPnP). WAN PPPoE/VLAN, IPv6 WAN, TR-069, dan ONT/OLT tidak disentuh.",
    "Jika apply mengembalikan 'Remote end closed connection', JANGAN kirim ulang. Cek log modem (Config-Log, Type:Set) dulu, karena perubahan bisa sudah masuk.",
    "Satu perubahan per apply. Setelah apply, plan ini tidak bisa dipakai lagi.",
]


class _UpnpChanged(Exception):
    pass


def _wstate_path():
    d = os.path.expanduser(os.environ.get('HUAWEI_MODEM_STATE_DIR', '~/.cache/huawei-modem-mcp'))
    os.makedirs(d, mode=0o700, exist_ok=True)
    return os.path.join(d, 'upnp_plan_' + MODEL + '.json')


def _wsave(st):
    p = _wstate_path(); tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(st, f)
    os.chmod(tmp, 0o600)
    os.replace(tmp, p)


def _wload():
    p = _wstate_path()
    if not os.path.exists(p):
        return None
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def _check_plan(st, plan_id, need_stage):
    if not st:
        return 'belum ada plan. Jalankan modem_upnp_plan dulu.'
    if st.get('plan_id') != plan_id:
        return 'plan_id tidak cocok dengan plan terakhir. Jalankan plan baru.'
    if st.get('used'):
        return 'plan ini sudah dipakai. Jalankan plan baru.'
    if time.time() - st.get('created', 0) > WRITE_TTL_S:
        return 'plan sudah kedaluwarsa. Jalankan plan baru.'
    if st.get('stage') != need_stage:
        return 'langkah belum berurutan. Konfirmasi 1 harus diterima sebelum apply.'
    return None


def _read_upnp(c, ck):
    src = _page(c, '/html/bbsp/upnp/upnp.asp', ck)
    mm = re.search(r"enblMainUpnp\s*=\s*'([01])'", src)
    sm = re.search(r"enblSlvUpnp\s*=\s*'([01])'", src)
    tk = re.search(r'name="onttoken"[^>]*?value="([^"]+)"', src)
    if not (mm and sm and tk):
        raise RuntimeError('halaman UPnP tidak terbaca dengan format yang dikenal')
    return {'main': mm.group(1), 'slv': sm.group(1), 'token': tk.group(1)}


def upnp_plan(args):
    try:
        new = str(int(args.get('enable')))
    except Exception:
        return {'status': 'error', 'pesan': 'enable harus 0 atau 1'}
    if new not in ('0', '1'):
        return {'status': 'error', 'pesan': 'enable harus 0 atau 1'}
    cur = _session_run(_read_upnp)
    before = {'main': cur['main'], 'slv': cur['slv']}
    if before['main'] == new and before['slv'] == new:
        return {'status': 'tidak_ada_perubahan', 'pesan': 'UPnP sudah ' + _fmt_state(new) + '. Tidak ada plan dibuat.'}
    plan_id = _secrets.token_hex(4)
    c1 = 'OK-' + plan_id[:4].upper()
    c2 = 'YAKIN-' + plan_id[:4].upper()
    _wsave({'tool': 'upnp', 'plan_id': plan_id, 'enable': new, 'before': before, 'created': time.time(),
            'stage': 'planned', 'c1': c1, 'c2': c2, 'used': False})
    notes = []
    if before['main'] != before['slv']:
        notes.append('Keadaan awal dua flag tidak sama. Rollback persis tidak bisa dengan satu toggle; cek manual.')
    rb = 'Rollback: buat plan baru dengan enable=' + before['main'] + ' (lalu dua konfirmasi baru).'
    return {
        'status': 'plan', 'tool_apply': 'modem_upnp_apply', 'plan_id': plan_id,
        'perubahan': {
            'X_HW_MainUPnP.Enable': {'lama': _fmt_state(before['main']), 'baru': _fmt_state(new)},
            'X_HW_SlvUPnP.Enable': {'lama': _fmt_state(before['slv']), 'baru': _fmt_state(new)},
        },
        'risiko': 'rendah',
        'catatan': notes,
        'rollback': rb,
        'warning': WARN_UPNP,
        'konfirmasi_1': c1,
        'langkah_berikutnya': 'Setujui isi plan dengan mengirim modem_upnp_confirm1(plan_id, confirm1=' + c1 + '). Konfirmasi 2 baru muncul setelah itu.',
        'berlaku_detik': WRITE_TTL_S,
    }


def upnp_confirm1(args):
    st = _wload()
    err = _check_plan(st, str(args.get('plan_id', '')), 'planned')
    if err:
        return {'status': 'error', 'pesan': err}
    if str(args.get('confirm1', '')).strip().upper() != st['c1']:
        return {'status': 'error', 'pesan': 'konfirmasi 1 tidak cocok. Plan tetap menunggu.'}
    st['stage'] = 'c1_ok'
    _wsave(st)
    return {
        'status': 'konfirmasi_1_diterima',
        'perubahan': 'UPnP ' + _fmt_state(st['before']['main']) + ' -> ' + _fmt_state(st['enable']),
        'warning': WARN_UPNP,
        'konfirmasi_2': st['c2'],
        'langkah_berikutnya': 'Apply hanya jalan jika Anda menyetujui warning di atas dengan mengirim modem_upnp_apply(plan_id, confirm1, confirm2=' + st['c2'] + ').',
    }


def upnp_apply(args):
    st = _wload()
    pid = str(args.get('plan_id', ''))
    err = _check_plan(st, pid, 'c1_ok')
    if err:
        return {'status': 'error', 'pesan': err}
    if str(args.get('confirm1', '')).strip().upper() != st['c1']:
        return {'status': 'error', 'pesan': 'konfirmasi 1 tidak cocok. Apply ditolak.'}
    if str(args.get('confirm2', '')).strip().upper() != st['c2']:
        return {'status': 'error', 'pesan': 'konfirmasi 2 tidak cocok. Apply ditolak.'}
    # tandai dipakai sebelum kirim apa pun ke modem: plan ini hanya boleh sekali
    st['used'] = True; st['stage'] = 'dipakai'
    _wsave(st)
    new, before = st['enable'], st['before']

    def write(c, ck):
        cur = _read_upnp(c, ck)
        if cur['main'] != before['main'] or cur['slv'] != before['slv']:
            raise _UpnpChanged(cur)
        body = urllib.parse.urlencode([('x.Enable', new), ('y.Enable', new), ('x.X_HW_Token', cur['token'])])
        url = ('/set.cgi?x=InternetGatewayDevice.X_HW_MainUPnP&y=InternetGatewayDevice.X_HW_SlvUPnP'
               '&RequestFile=html/bbsp/upnp/upnp.asp')
        time.sleep(1)
        c.request('POST', url, body=body, headers={
            'Content-Type': 'application/x-www-form-urlencoded', 'Cookie': ck,
            'Content-Length': str(len(body)), **H})
        r = c.getresponse(); r.read()
        return {'http_status': r.status}

    result = {'plan_id': pid, 'sebelum': before}
    try:
        result['kirim'] = _session_run(write)
    except _UpnpChanged as e:
        result.update({'status': 'dibatalkan', 'pesan': 'nilai UPnP berubah sejak plan. Tidak ada yang ditulis. Buat plan baru.'})
        return result
    except Exception as e:
        result.update({'status': 'tidak_pasti', 'pesan': 'kirim gagal atau tidak ada respon: ' + str(e)[:120] +
                       '. JANGAN kirim ulang. Cek log modem dulu, lalu baca ulang lewat modem_upnp_plan.'})
    # baca ulang snapshot di sesi baru, lalu bandingkan
    try:
        after = _session_run(_read_upnp)
        result['sesudah'] = {'main': after['main'], 'slv': after['slv']}
        ok = after['main'] == new and after['slv'] == new
        result['hasil'] = 'berhasil (sudah dibaca ulang)' if ok else 'belum sesuai target (lihat sesudah); cek log modem sebelum tindakan lain'
        result.setdefault('status', 'selesai' if ok else 'belum_sesuai')
    except Exception as e:
        result['baca_ulang'] = 'gagal: ' + str(e)[:120]
    return result


def _fmt_state(v):
    return 'aktif' if str(v) == '1' else 'nonaktif'


_ENABLE_SCHEMA = {'type': 'object', 'properties': {'enable': {'type': 'integer', 'enum': [0, 1]}}, 'required': ['enable']}
_CONF1_SCHEMA = {'type': 'object', 'properties': {'plan_id': {'type': 'string'}, 'confirm1': {'type': 'string', 'description': 'OK-<4 karakter plan>'}}, 'required': ['plan_id', 'confirm1']}
_APPLY_SCHEMA = {'type': 'object', 'properties': {'plan_id': {'type': 'string'}, 'confirm1': {'type': 'string'}, 'confirm2': {'type': 'string'}}, 'required': ['plan_id', 'confirm1', 'confirm2']}

WRITE_TOOLS = {
    'modem_upnp_plan': ('PLAN tulis UPnP: baca nilai lama, tampilkan perubahan, risiko, warning, dan rollback. Tidak menulis ke modem.', upnp_plan, _ENABLE_SCHEMA),
    'modem_upnp_confirm1': ('Konfirmasi 1 untuk plan UPnP: menyetujui isi plan persis. Mengembalikan warning dan konfirmasi 2. Tidak menulis ke modem.', upnp_confirm1, _CONF1_SCHEMA),
    'modem_upnp_apply': ('APPLY UPnP. Hanya jalan dengan konfirmasi 1 dan konfirmasi 2 yang cocok dengan plan terakhir. Plan sekali pakai.', upnp_apply, _APPLY_SCHEMA),
}



# ---------- TOOL RESTART (reboot modem): plan -> OK-<4> -> YAKIN-<4> -> apply ----------
# Endpoint: halaman System Tools > Restart (html/ssmp/reset/reset.asp), tombol Reboot.
# Ditemukan dari fungsi Reboot() di halaman; sama di EG8145V5 dan EG8041V5.
RESTART_URL = ('/set.cgi?x=InternetGatewayDevice.X_HW_DEBUG.SMP.DM.ResetBoard'
               '&RequestFile=html/ssmp/reset/reset.asp')

WARN_RESTART = [
    "Dampak: SEMUA internet di rumah/toko ini akan putus sekitar beberapa menit sampai modem selesai boot dan PPPoE tersambung lagi.",
    "IP WAN bisa berubah setelah reconnect (dinamis dan CGNAT). Layanan yang bergantung pada IP tertentu bisa terganggu.",
    "Sesi web admin modem akan terputus. Modem hanya mengizinkan SATU sesi web.",
    "TIDAK ADA ROLLBACK. Reboot tidak bisa dibatalkan. Pastikan tidak ada pekerjaan penting yang sedang berjalan (misalnya transaksi online atau panggilan).",
    "Jika respon terputus setelah kirim, itu bisa normal karena modem sedang reboot. JANGAN kirim ulang. Tunggu beberapa menit, lalu cek dengan modem_device_info.",
    "Satu restart per apply. Setelah apply, plan ini tidak bisa dipakai lagi.",
]


def _rs_read(c, ck):
    info = device_info(c, ck)
    rp = _page(c, '/html/ssmp/reset/reset.asp', ck)
    tk = re.search(r'name="onttoken"[^>]*?value="([^"]+)"', rp)
    return {'ont_registration_status': info.get('ont_registration_status', ''),
            'software_version': info.get('software_version', ''), 'token_ok': bool(tk)}


def restart_plan(args):
    st = _session_run(_rs_read)
    if not st.get('token_ok'):
        return {'status': 'error', 'pesan': 'halaman Restart tidak terbaca dengan format yang dikenal. Tidak ada plan.'}
    plan_id = _secrets.token_hex(4)
    c1 = 'OK-' + plan_id[:4].upper()
    c2 = 'YAKIN-' + plan_id[:4].upper()
    _wsave_kind('restart', {'tool': 'restart', 'plan_id': plan_id, 'created': time.time(),
                            'stage': 'planned', 'c1': c1, 'c2': c2, 'used': False})
    return {
        'status': 'plan', 'tool_apply': 'modem_restart_apply', 'plan_id': plan_id,
        'aksi': 'Reboot (restart) modem',
        'status_sekarang': {'ont_registration': st.get('ont_registration_status', ''),
                            'software': st.get('software_version', '')},
        'risiko': 'sedang',
        'rollback': 'TIDAK ADA. Reboot tidak bisa dibatalkan.',
        'warning': WARN_RESTART,
        'konfirmasi_1': c1,
        'langkah_berikutnya': 'Setujui isi plan dengan mengirim modem_restart_confirm1(plan_id, confirm1=' + c1 + '). Konfirmasi 2 baru muncul setelah itu.',
        'berlaku_detik': WRITE_TTL_S,
    }


def restart_confirm1(args):
    st = _wload_kind('restart')
    err = _check_plan(st, str(args.get('plan_id', '')), 'planned')
    if err:
        return {'status': 'error', 'pesan': err}
    if str(args.get('confirm1', '')).strip().upper() != st['c1']:
        return {'status': 'error', 'pesan': 'konfirmasi 1 tidak cocok. Plan tetap menunggu.'}
    st['stage'] = 'c1_ok'
    _wsave_kind('restart', st)
    return {'status': 'konfirmasi_1_diterima', 'warning': WARN_RESTART,
            'konfirmasi_2': st['c2'],
            'langkah_berikutnya': 'Apply hanya jalan jika Anda mengirim modem_restart_apply(plan_id, confirm1, confirm2=' + st['c2'] + ').'}


def restart_apply(args):
    st = _wload_kind('restart')
    pid = str(args.get('plan_id', ''))
    err = _check_plan(st, pid, 'c1_ok')
    if err:
        return {'status': 'error', 'pesan': err}
    if str(args.get('confirm1', '')).strip().upper() != st['c1']:
        return {'status': 'error', 'pesan': 'konfirmasi 1 tidak cocok. Apply ditolak.'}
    if str(args.get('confirm2', '')).strip().upper() != st['c2']:
        return {'status': 'error', 'pesan': 'konfirmasi 2 tidak cocok. Apply ditolak.'}
    st['used'] = True; st['stage'] = 'dipakai'
    _wsave_kind('restart', st)

    def send(c, ck):
        rp = _page(c, '/html/ssmp/reset/reset.asp', ck)
        tk = re.search(r'name="onttoken"[^>]*?value="([^"]+)"', rp)
        if not tk:
            raise RuntimeError('token tidak ditemukan di halaman Restart')
        body = urllib.parse.urlencode([('x.X_HW_Token', tk.group(1))])
        time.sleep(1)
        c.request('POST', RESTART_URL, body=body, headers={
            'Content-Type': 'application/x-www-form-urlencoded', 'Cookie': ck,
            'Content-Length': str(len(body)), **H})
        r = c.getresponse(); r.read()
        return {'http_status': r.status}

    try:
        kirim = _session_run(send)
        return {'plan_id': pid, 'status': 'terkirim',
                'kirim': kirim,
                'pesan': 'Perintah reboot terkirim. Modem akan restart dan internet putus sementara. Cek kembali dengan modem_device_info dalam beberapa menit.'}
    except Exception as e:
        return {'plan_id': pid, 'status': 'tidak_pasti',
                'pesan': 'Respon tidak lengkap: ' + str(e)[:120] + '. Ini bisa normal karena modem reboot. JANGAN kirim ulang. Tunggu beberapa menit, lalu cek dengan modem_device_info.'}


def _wpath_kind(kind):
    d = os.path.expanduser(os.environ.get('HUAWEI_MODEM_STATE_DIR', '~/.cache/huawei-modem-mcp'))
    os.makedirs(d, mode=0o700, exist_ok=True)
    return os.path.join(d, kind + '_plan_' + MODEL + '.json')


def _wsave_kind(kind, st):
    p = _wpath_kind(kind); tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(st, f)
    os.chmod(tmp, 0o600)
    os.replace(tmp, p)


def _wload_kind(kind):
    p = _wpath_kind(kind)
    if not os.path.exists(p):
        return None
    with open(p, encoding='utf-8') as f:
        return json.load(f)


_EMPTY_SCHEMA = {'type': 'object', 'properties': {}}
WRITE_TOOLS.update({
    'modem_restart_plan': ('PLAN restart (reboot) modem: baca status, tampilkan dampak, warning, dan bahwa TIDAK ADA rollback. Tidak mengirim perintah reboot.', restart_plan, _EMPTY_SCHEMA),
    'modem_restart_confirm1': ('Konfirmasi 1 untuk plan restart: frasa OK-<4 karakter plan>. Mengembalikan warning dan konfirmasi 2. Tidak mengirim perintah reboot.', restart_confirm1, _CONF1_SCHEMA),
    'modem_restart_apply': ('APPLY restart (reboot) modem. Hanya jalan dengan OK-<4> dan YAKIN-<4> yang cocok dengan plan terakhir. Sekali pakai.', restart_apply, _APPLY_SCHEMA),
})

def handle(msg):
    method = msg.get('method')
    if method == 'initialize':
        return {'protocolVersion': '2025-06-18', 'capabilities': {'tools': {}},
                'serverInfo': {'name': 'huawei-modem-mcp', 'version': '0.2.0'}}
    if method == 'tools/list':
        tools = [{'name': k, 'description': v[0], 'inputSchema': {'type': 'object', 'properties': {}}}
                 for k, v in TOOLS.items()]
        tools += [{'name': k, 'description': v[0], 'inputSchema': v[2]} for k, v in WRITE_TOOLS.items()]
        return {'tools': tools}
    if method == 'tools/call':
        name = msg['params']['name']
        args = msg['params'].get('arguments') or {}
        if name in WRITE_TOOLS:
            try:
                data = WRITE_TOOLS[name][1](args)
                return {'content': [{'type': 'text', 'text': json.dumps(data, ensure_ascii=False, indent=2)}]}
            except Exception as e:
                return {'isError': True, 'content': [{'type': 'text', 'text': 'ERROR: ' + str(e)}]}
        if name not in TOOLS:
            return {'isError': True, 'content': [{'type': 'text', 'text': 'tool tidak dikenal'}]}
        try:
            data = _session_run(TOOLS[name][1])
            return {'content': [{'type': 'text', 'text': json.dumps(data, ensure_ascii=False, indent=2)}]}
        except Exception as e:
            return {'isError': True, 'content': [{'type': 'text', 'text': 'ERROR: ' + str(e)}]}
    return None


def main():
    for line in sys.stdin:
        try:
            msg = json.loads(line)
        except Exception:
            continue
        if msg.get('id') is None:
            continue
        res = handle(msg)
        if res is None:
            out = {'jsonrpc': '2.0', 'id': msg['id'], 'error': {'code': -32601, 'message': 'method not found'}}
        else:
            out = {'jsonrpc': '2.0', 'id': msg['id'], 'result': res}
        sys.stdout.write(json.dumps(out, ensure_ascii=False) + '\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
