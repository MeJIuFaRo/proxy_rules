# proxy_rules

Правила для MikroTik: какой трафик идёт через VPN. Роутер раз в сутки скачивает
два файла и импортирует их:

| Файл | Что делает на роутере | Откуда берётся |
|---|---|---|
| `lists/vpn.rsc` | `/ip firewall address-list` `VPN` — IPv4-подсети сервисов | собирает GitHub Actions из публичных источников |
| `lists/dns.rsc` | `/ip dns static type=FWD forward-to=VPN match-subdomain=yes address-list=VPN` | собирает GitHub Actions из `dns/vpn.txt`, который правится руками |

Оба `.rsc` генерируются — не правьте их вручную.

## Требования к клиентам

DNS-правила срабатывают, только когда домен резолвит сам MikroTik: именно в этот
момент он кладёт полученный IP в address-list `VPN`. Поэтому на всех устройствах сети:

- **DNS-сервером должен быть MikroTik.** Обычно его адрес раздаёт DHCP
  (`/ip dhcp-server network ... dns-server=<IP роутера>`). Не задавайте вручную
  `1.1.1.1`, `8.8.8.8` и другие публичные DNS на компьютерах, телефонах и в Wi-Fi-настройках.
- **DoH должен быть отключён на компьютере и в браузере.** Запросы по DNS-over-HTTPS
  (DoT, «Безопасный DNS», «Private DNS») идут мимо роутера, и сайты из `dns/vpn.txt`
  откроются напрямую. Где отключить:
  - Chrome, Edge, Яндекс Браузер: Настройки → Конфиденциальность и безопасность →
    «Использовать безопасный DNS» — выключить.
  - Firefox: Настройки → Приватность и защита → «DNS через HTTPS» — «Выключено».
  - Windows 11: Параметры → Сеть и Интернет → свойства подключения →
    «Шифрование DNS» — «Не зашифровано», DNS — автоматически (DHCP).
  - Android: Настройки → Сеть → «Частный DNS» — «Отключено» или «Автоматически».
  - iOS/macOS: удалить профили DNS и не использовать приложения, подменяющие DNS.

IP-подсети из `lists/vpn.rsc` работают независимо от DNS клиента.

## Домены: `dns/vpn.txt`

Один домен на строку, поддомены включаются автоматически. Чтобы добавить домен,
допишите его в файл и закоммитьте в `main`: workflow соберёт `lists/dns.rsc`
в течение пары минут, роутер подхватит его при следующем запуске.
Строка с ошибкой останавливает сборку, прежний `dns.rsc` остаётся.

На роутере для этих доменов запросы уходят на forwarder `VPN`
(`/ip dns forwarders`), а полученные IP попадают в address-list `VPN`.
Работает только для клиентов, которые используют DNS роутера, см.
[Требования к клиентам](#требования-к-клиентам).

## IP-подсети: `lists/vpn.rsc`

| Источник | Откуда берутся адреса |
|---|---|
| Cloudflare | https://www.cloudflare.com/ips-v4 |
| Google | https://www.gstatic.com/ipranges/goog.txt |
| Meta | префиксы, анонсируемые AS32934, AS63293, AS54115 (RIPEstat) |
| ChatGPT | префиксы AS401864 (OpenAI) + текущие IP хостов ChatGPT/OpenAI |
| Claude | [документация Anthropic](https://platform.claude.com/docs/en/api/ip-addresses) (входящие и исходящие IPv4, без «Phased out») + префиксы AS399358, AS400243, AS401551 + текущие IP хостов Claude |
| Discord | блоки адресов организации Discord (`ORG-DI90-RIPE`) в базе RIPE — голосовые и видеосерверы `66.22.192.0/18` |
| Ubiquiti / UniFi | IPv4-блоки Ubiquiti Latvia (`ORG-US144-RIPE`) и Ubiquiti Sweden (`ORG-USA20-RIPE`) в базе RIPE, домены в статичном списке [vpn.txt](https://github.com/MeJIuFaRo/proxy_rules/blob/main/dns/vpn.txt) |
| Nintendo | IPv4-префиксы AS11278 Nintendo of America (RIPEstat) + диапазоны Nintendo of Europe (`ORG-NOEG1-RIPE`) и Nintendo European Research and Development (`ORG-NERA4-RIPE`) из RIPE Database |
| Telegram | IPv4-подсети из [официального списка Telegram](https://core.telegram.org/resources/cidr.txt) |
| LinkedIn | IPv4-префиксы ASN LinkedIn по данным RIPEstat. Сборка проверяет ASN [LinkedIn Corporation](https://whois.arin.net/rest/org/LINKE-1/asns), подразделений в [Сингапуре](https://rdap.apnic.net/autnum/132406) и [Китае](https://rdap.apnic.net/autnum/137709), а также [LinkedIn Austria](https://rdap.db.ripe.net/autnum/202745). |
| Signal | Анонсы [AS397755 Signal Messenger](https://rdap.arin.net/registry/autnum/397755) и запасные IPv4-адреса рабочих серверов из [Signal Android](https://github.com/signalapp/Signal-Android/blob/main/app/static-ips.properties), [Signal Desktop](https://github.com/signalapp/Signal-Desktop/blob/main/build/dns-fallback.json) и [libsignal](https://github.com/signalapp/libsignal/blob/main/rust/net/src/env.rs). |

Для Signal правило `signal.org` покрывает чат, доставку вложений и серверы
звонков, включая `turn3.voip.signal.org` и `sfu.voip.signal.org`. Для ссылок и
стикеров добавлены `signal.art`, `signal.group`, `signal.link`, `signal.me` и
`signal.tube`, для CAPTCHA — `signalcaptchas.org`.
Часть запасных IP обслуживает общая инфраструктура CDN, поэтому трафик других
сервисов на тех же адресах тоже может попасть в VPN.
[Сетевые требования Signal](https://support.signal.org/hc/en-us/articles/360007320291-Firewall-and-Internet-settings) · [Настройки Signal Desktop](https://github.com/signalapp/Signal-Desktop/blob/main/config/production.json)

Хосты, которые резолвятся в /32, перечислены в `SOURCES` в `scripts/update_ip_lists.py`.
Сеть, уже покрытая источником выше по таблице, второй раз не добавляется.
Если источник не скачался, используется его прежний `lists/<источник>.txt`.

## Как `.rsc` обновляют роутер

Оба файла трогают только свои записи — с комментарием `proxy_rules: …`:

1. все свои записи помечаются `proxy_rules: stale`;
2. каждая запись из файла добавляется, а если уже есть — с неё снимается метка;
3. оставшиеся `stale` удаляются.

Списки не пустеют во время импорта. Ручные записи не удаляются, но в `dns.rsc`
FWD-запись с тем же именем, что в `dns/vpn.txt`, переходит под управление
репозитория: ей выставляются `forward-to=VPN`, `address-list=VPN`, комментарий.
Если FWD-записей с таким именем несколько, остаётся одна, остальные удаляются:
RouterOS не допускает двух одинаковых записей.
Если удалить домен из `dns/vpn.txt`, его запись будет удалена с роутера.

Если на роутере нет forwarder'а `VPN`, `dns.rsc` создаёт его (`1.1.1.1`, `8.8.8.8`,
DoH Google и Cloudflare); существующий forwarder не меняется.

Для трёх адресов DNS-серверов `dns.rsc` задаёт поиск маршрута в таблице `VPN`.

```routeros
/routing rule add action=lookup dst-address=1.1.1.1/32 table=VPN
/routing rule add action=lookup dst-address=8.8.8.8/32 table=VPN
/routing rule add action=lookup dst-address=8.8.4.4/32 table=VPN
```

При отсутствии таблицы `VPN` скрипт создаёт её с `fib`. Каждое правило добавляется,
если для этого адреса и таблицы ещё нет записи. Если в `VPN` нет подходящего
активного маршрута, `action=lookup` допускает дальнейший поиск в `main`.

Кроме доменов, `dns.rsc` задаёт общие настройки DNS и блок-листы рекламы
(константы `DNS_SETTINGS` и `ADLISTS` в `scripts/build_dns_rsc.py`):

```routeros
/ip dns set address-list-extra-time=1d allow-remote-requests=yes cache-size=24576KiB
/ip dns adlist add url=https://raw.githubusercontent.com/StevenBlack/hosts/master/hosts ssl-verify=no
/ip dns adlist add url=https://adguardteam.github.io/HostlistsRegistry/assets/filter_1.txt ssl-verify=no
```

Adlist добавляется, только если такого URL на роутере ещё нет, и скриптом не удаляется.
`allow-remote-requests=yes` делает роутер DNS-сервером: закройте 53/udp и 53/tcp
с WAN в firewall, иначе он станет открытым резолвером.

## Установка на MikroTik

### Проверьте маршрут через VPN

**До установки откройте в WinBox раздел IP → Routes. В таблице `VPN` уже должен
быть активный IPv4-маршрут через ваш VPN-туннель.** Проверьте три поля маршрута.

| Поле в IP → Routes | Что проверить |
|---|---|
| Dst. Address | `0.0.0.0/0` для маршрута по умолчанию. Если используются более узкие маршруты, они должны покрывать нужные IP-адреса. |
| Routing Table | `VPN` |
| Gateway | Шлюз вашего VPN-туннеля или туннельный интерфейс, если он поддерживает такой способ маршрутизации. |

В терминале RouterOS проверьте таблицу и записи в ней.

```routeros
/routing table print detail where name="VPN"
/ip route print detail where routing-table=VPN
```

У таблицы должен быть включён параметр `fib`, у маршрута через туннель — флаг `A` (active).
Если маршрута нет, настройте его для своего туннеля. Установщик заполняет список
адресов `VPN`, а маршрут в `/ip route` настраивает администратор.

### Направьте трафик клиентов LAN в таблицу VPN

В **IP → Firewall → Mangle** проверьте правила `prerouting`. Если правила для трафика
из LAN к адресам из списка `VPN` ещё нет, выполните команду один раз. В примере
список интерфейсов `LAN` включает мост или VLAN, через который приходят пакеты
клиентов. Укажите имя своего списка или замените `in-interface-list=LAN` на
`in-interface=bridge-lan`, если клиенты подключены через мост с именем `bridge-lan`.

```routeros
/ip firewall mangle add chain=prerouting in-interface-list=LAN dst-address-type=!local dst-address-list=VPN action=mark-routing new-routing-mark=VPN passthrough=no comment="LAN to VPN address-list"
```

Правило помечает пакеты к адресам из списка `VPN` для поиска маршрута в таблице
`VPN`. Условие `dst-address-type=!local` исключает адреса самого роутера.
Команда добавляет правило в конец списка. В цепочке `prerouting` поместите его
после нужных исключений и перед более общими правилами, которые завершают обработку
этих пакетов. При совпадении `passthrough=no` завершает обработку в этой цепочке.

**Если включён FastTrack**, исключите из него соединения клиентов LAN к адресам из списка
`VPN` в обоих направлениях. FastTrack использует таблицу `main`, поэтому ускоренные
пакеты могут уйти через обычный шлюз в обход туннеля.

Например, в `prerouting` перед правилом `mark-routing` пометьте новые соединения из LAN
к `dst-address-list=VPN` действием `mark-connection` с `new-connection-mark=vpn_conn`
и `passthrough=yes`. В правиле `fasttrack-connection` исключите метку `vpn_conn`.
Метка соединения распространяется и на ответные пакеты.

Для проверки откройте с клиента LAN новое соединение к IPv4-адресу из списка `VPN`.
У добавленного правила должен увеличиться счётчик пакетов.

```routeros
/ip firewall mangle print stats where comment="LAN to VPN address-list"
```

### Установка скрипта

Подходит любой MikroTik на RouterOS 7 с `/ip dns forwarders`. Токен не нужен:
файлы скачиваются из публичного репозитория. Выполните в терминале роутера:

```routeros
/tool fetch url="https://raw.githubusercontent.com/MeJIuFaRo/proxy_rules/main/mikrotik/proxy-rules-update.rsc" check-certificate=yes-without-crl dst-path=proxy-rules-update.rsc; /import file-name=proxy-rules-update.rsc
```

Установщик создаст скрипт `proxy-rules-update`, ежедневное расписание на 07:00
и сразу выполнит первое обновление. Проверка:

```routeros
/log print where message~"proxy_rules"
/ip firewall address-list print count-only where list=VPN
/ip dns static print count-only where comment~"proxy_rules"
```

Если скачивание или импорт файла не удались, в логе будет
`update failed, previous rules kept`, а правила останутся прежними.

### Проверка сертификата

Скачанные `.rsc` выполняются как конфигурация роутера, поэтому `fetch` всегда
проверяет TLS-сертификат GitHub: подменённый файл не будет принят.

- RouterOS 7.21 и новее: встроенные корневые сертификаты доверены для `fetch`
  по умолчанию, ничего делать не нужно.
- RouterOS 7.19–7.20: один раз включите встроенные сертификаты:
  `/certificate settings set builtin-trust-anchors=trusted`.
- Более старые версии: импортируйте корневой сертификат, которым подписан
  `raw.githubusercontent.com`, через `/certificate import` и пометьте его доверенным.

Если сертификат не проверяется, установка остановится на первой команде
с ошибкой и роутер не изменится.

## GitHub Actions

`.github/workflows/update-ip-lists.yml` запускается каждый день в 03:17 UTC,
вручную и при пуше в `main` изменений в `dns/` или `scripts/`. Запуск помечается
неудачным, если какой-то источник или `dns/vpn.txt` не удалось обработать;
успешные части при этом всё равно коммитятся.
