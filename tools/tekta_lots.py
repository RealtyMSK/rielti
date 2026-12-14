"""Свободные квартиры и офисы Текты для калькулятора на странице /tekta/.

Запуск из корня репозитория: python3 tools/tekta_lots.py
Берёт официальные XML-фиды Текты и пишет tekta/lots.json (код лота, корпус,
этаж, площадь, базовая цена и цена со скидкой на сайте). Если какой-то фид
не скачался или пустой, файл не меняется.
"""
import datetime
import json
import os
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
FEEDS = {
    'twelve': 'https://tekta.ru/xml/twelve/twelve.xml',
    'era': 'https://tekta.ru/xml/era/Era.xml',
    'ever': 'https://tekta.ru/xml/ever/ever.xml',
    'eir': 'https://tekta.ru/xml/air/AIR2.xml',
    'pyzh': 'https://tekta.ru/xml/Pyzhevsky/Pyzhevsky.xml',
}
SALE, BOOKED = {'Свободен'}, {'Устная бронь', 'Платная бронь'}
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36'


def get(url):
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=120) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            err = e
            time.sleep(3 * (i + 1))
    raise RuntimeError(f'Не удалось получить {url}: {err}')


def num(x):
    try:
        return float(str(x).replace(',', '.').replace(' ', ''))
    except (TypeError, ValueError):
        return 0.0


def main():
    msk = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=3)
    lots = []
    for p, url in FEEDS.items():
        root = ET.fromstring(get(url))
        items = []
        for o in root.iter():
            if o.find('ObjectType') is None or o.findtext('ObjectType') not in ('Квартира', 'Офис'):
                continue
            st = o.findtext('Status')
            if st not in SALE | BOOKED:
                continue
            base = round(num(o.findtext('IntCost')))
            site = round(num(o.findtext('IntDiscountedCostForSite')))
            if not site or site >= base:
                site = base
            d = dict(id=(o.findtext('ObjectIntName') or o.findtext('officeIntName') or '').strip(), p=p,
                     o=1 if o.findtext('ObjectType') == 'Офис' else 0,
                     k=(o.findtext('Korpusnumber') or o.findtext('Korpus') or '').strip(),
                     s=(o.findtext('IntSection') or '').strip(), fl=int(num(o.findtext('IntStorey'))),
                     n=(o.findtext('IntProjectNumber') or '').strip(),
                     rl=(o.findtext('Roominess') or '').strip(), a=num(o.findtext('IntProjectedArea')),
                     base=base, site=site)
            if st in BOOKED:
                d['bk'] = 1
            if d['id'] and base:
                items.append(d)
        if not items:
            print('Пустой фид', p)
            sys.exit(1)
        print(p, len(items))
        lots += items
    json.dump({'updated': msk.strftime('%d.%m.%Y %H:%M'), 'lots': lots},
              open(os.path.join(ROOT, 'tekta', 'lots.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, separators=(',', ':'))
    print('Всего', len(lots))


if __name__ == '__main__':
    main()
