import json
import unittest

from scripts import update_ip_lists as updater


def android_config():
    fields = ("service", "storage", "cdn", "cdn2", "cdn3", "sfu", "content_proxy", "svr2", "cdsi")
    return "\n".join(f'{name}_ips=new String[]{{"192.0.2.1","192.0.2.2"}}' for name in fields)


def rust_config(name, address):
    return (
        f"const DOMAIN_CONFIG_{name}: DomainConfig = DomainConfig {{\n"
        f'    ip_v4: &[\n        ip_addr!(v4, "{address}"),\n    ],\n'
        '    ip_v6: &[ip_addr!(v6, "2001:db8::1")],\n'
        "};\n"
    )


def desktop_config():
    hosts = ("chat", "storage", "cdn", "cdn2", "cdn3", "sfu.voip", "updates2", "cdsi")
    return [
        {"domain": f"{host}.signal.org", "endpoints": [
            {"family": "ipv4", "address": "192.0.2.1"},
            {"family": "ipv6", "address": "2001:db8::1"},
        ]} for host in hosts
    ]


class SignalTests(unittest.TestCase):
    def test_android_includes_only_known_fields(self):
        text = android_config() + '\nstaging_ips=new String[]{"198.51.100.1"}'
        self.assertEqual(updater.signal_android_ips(text), {
            updater.Network("192.0.2.1/32"), updater.Network("192.0.2.2/32"),
        })

    def test_libsignal_includes_only_production_ipv4(self):
        prod = "".join(rust_config(s, "192.0.2.1") for s in ("CHAT", "SVR2", "CDSI", "SVRB_PROD"))
        staging = rust_config("CHAT_STAGING", "198.51.100.1")
        other = rust_config("BTS_PRODUCTION", "198.51.100.2")
        self.assertEqual(updater.signal_libsignal_ips(prod + staging + other), {updater.Network("192.0.2.1")})

    def test_incomplete_or_invalid_client_arrays_raise(self):
        android = android_config()
        rust = "".join(rust_config(s, "192.0.2.1") for s in ("CHAT", "SVR2", "CDSI", "SVRB_PROD"))
        for parser, text in (
            (updater.signal_android_ips, android.split("\n", 1)[1]),
            (updater.signal_android_ips, android.replace('"192.0.2.2"', '"999.0.2.1"')),
            (updater.signal_android_ips, android.replace('"192.0.2.2"', 'invalid_token')),
            (updater.signal_libsignal_ips, rust.replace("SVR2:", "SVR2_STAGING:")),
            (updater.signal_libsignal_ips, rust.replace('"),', '"), invalid_token,', 1)),
            (updater.signal_libsignal_ips, rust.replace("};", "", 1)),
        ):
            with self.subTest(parser=parser.__name__, text=text), self.assertRaises(ValueError):
                parser(text)

    def test_desktop_filters_by_domain_and_family(self):
        config = desktop_config()
        config.append({"domain": "chat.staging.signal.org", "endpoints": [
            {"family": "ipv4", "address": "198.51.100.1"},
        ]})
        self.assertEqual(updater.signal_desktop_ips(json.dumps(config)), {updater.Network("192.0.2.1")})

    def test_invalid_desktop_data_raises(self):
        config = desktop_config()
        for data in (
            config[1:], config + [config[0]],
            [*config[1:], {**config[0], "endpoints": [{"family": "ipv4", "address": "2001:db8::1"}]}],
            [*config[1:], {**config[0], "endpoints": [{"family": "ipv6", "address": "2001:db8::1"}]}],
        ):
            with self.subTest(data=data), self.assertRaises(ValueError):
                updater.signal_desktop_ips(json.dumps(data))


if __name__ == "__main__":
    unittest.main()
