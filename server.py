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
    c = http.client.HTTPConnection(HOST, 80, timeout=10)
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
TOOLS.update(EXTRA_TOOLS)


def handle(msg):
    method = msg.get('method')
    if method == 'initialize':
        return {'protocolVersion': '2025-06-18', 'capabilities': {'tools': {}},
                'serverInfo': {'name': 'huawei-modem-mcp', 'version': '0.1.0'}}
    if method == 'tools/list':
        return {'tools': [{'name': k, 'description': v[0],
                           'inputSchema': {'type': 'object', 'properties': {}}} for k, v in TOOLS.items()]}
    if method == 'tools/call':
        name = msg['params']['name']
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
