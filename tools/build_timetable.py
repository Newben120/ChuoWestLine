"""data/timetable.json from the trains read from the diagram of 2020-03-14 (research/timetable_full.json, not in the repository: source U2).

Adds what the simulation needs: the way through the stations, and which train a set goes on as after it has turned.
Then run node tools/pace.mjs, which finds the speeds that keep the times."""
import json, os

ROOT = os.path.join(os.path.dirname(__file__), '..')
src = json.load(open(os.path.join(ROOT, 'research/timetable_full.json')))
HALL = '高蔵寺'


def sec(t):
    p = [int(v) for v in t.split(':')]
    h = p[0] + 24 if p[0] < 3 else p[0]
    return h * 3600 + p[1] * 60 + (p[2] if len(p) > 2 else 0)


def text(s):
    s = int(round(s))
    return f'{s // 3600}:{s // 60 % 60:02d}:{s % 60:02d}'


def convert(day):
    runs = []
    for t in src[day]:
        if not t.get('estimated'):
            continue                                        # extra trains without a time here
        down = t['direction'] == '下り'
        at = []
        for name, arr, dep, kind in t['estimated']:
            if kind == '通過':
                at.append([name, '=' + text(sec(dep or arr))])
            else:
                at.append([name, text(sec(arr)) if arr else None] + ([text(sec(dep))] if dep else []))
        via = []
        for o in t.get('overtakenBy') or []:
            if o['station'] == '新守山':
                via.append('新守山1' if down else '新守山3')
            elif o['station'] == '神領' and down:
                via.append('神領3')
            elif o['station'] == HALL:
                via.append('高蔵寺5' if down else '高蔵寺3')
        run = {'no': t['no'], 'type': t['type'], 'dir': 'down' if down else 'up', 'from': t['from'], 'to': t['to'], 'dep': t['dep'], 'arr': t['arr'],
               'cars': t['cars'], 'stock': 'a4' if t['units'][0]['series'].startswith('383') else 'k20',
               'sets': [f"{u['series'][:3]}{(u['group'] or '').replace('編成', '')}/{u['cars']}" for u in sorted(t['units'], key=lambda u: int(u['position'].split('-')[0]) if (u.get('position') or '')[:1].isdigit() else 0)], 'at': at, 'via': via}
        if t.get('name'):
            run['name'] = t['name']
        if t.get('carsAfterJinryo'):
            run['after神領'] = t['carsAfterJinryo']
        run['_units'] = {u['duty'] for u in t['units']}
        runs.append(run)
    for r in runs:
        if r['at'][-1][0] == r['to'] and r['to'] in (HALL, '神領'):
            r['ends'] = True
        if r['at'][0][0] == r['from'] and r['from'] in (HALL, '神領'):
            r['starts'] = True
    taken = {}                                              # platform -> [(from, to, train)]
    def busy(track, a, b, me):
        return [q for q in taken.get(track, []) if q[0] < b + 60 and q[1] > a - 60 and q[2] != me]
    for r in runs:                                          # who stands where because of an overtaking or on the main track
        for name, *tm in r['at']:
            if name != HALL or r.get('ends') or r.get('starts'):
                continue
            a = sec(tm[0].strip('=')) if tm[0] else sec(tm[-1])
            b = sec(tm[-1].strip('='))
            track = next((v[3] for v in r['via'] if v.startswith(HALL)), '6' if r['dir'] == 'down' else '2')
            taken.setdefault(track, []).append((a, b, r['no']))
    for e in sorted((r for r in runs if r.get('ends')), key=lambda r: sec(r['at'][-1][1])):
        station = e['to']
        a = sec(e['at'][-1][1])
        e['at'][-1] = e['at'][-1][:2]
        follow = sorted((r for r in runs if r.get('starts') and r['from'] == station and 'after' not in r and r['_units'] & e['_units'] and sec(r['at'][0][-1]) > a), key=lambda r: sec(r['at'][0][-1]))
        n = follow[0] if follow and sec(follow[0]['at'][0][-1]) - a < 35 * 60 and follow[0]['cars'] == e['cars'] else None
        b = sec(n['at'][0][-1]) if n else a + 180
        if n:
            e['next'], n['after'] = n['no'], e['no']
        e['until'] = text(min(a + 90, b - 60) if n else b)
        if station == HALL:
            track = '5' if not busy('5', a, b, e['no']) else '3'
            if busy(track, a, b, e['no']):
                print(day, 'no free platform', e['no'], e['at'][-1], busy(track, a, b, e['no']))
            taken.setdefault(track, []).append((a, b, e['no']))
            e['via'].append('高蔵寺5' if track == '5' else '高蔵寺3下り')
            if n:
                n['via'].append('高蔵寺5上り' if track == '5' else '高蔵寺3')
        else:
            e['via'].append('神領3')
    for r in sorted((r for r in runs if r.get('starts')), key=lambda r: sec(r['at'][0][-1])):
        b = sec(r['at'][0][-1])
        r['at'][0] = [r['at'][0][0], None, r['at'][0][-1]]
        if 'after' in r:
            r['since'] = text(b - 60)
            continue
        a = b - (300 if r['from'] == HALL else 70)             # at Jinryo they come out of the depot just before
        r['since'] = text(a)
        if r['from'] == HALL and r['dir'] == 'up':
            track = '5' if not busy('5', a, b, r['no']) else '3'
            if busy(track, a, b, r['no']):
                a = b - 100
                r['since'] = text(a)
            if busy(track, a, b, r['no']):
                print(day, 'no free platform', r['no'], r['at'][0], busy(track, a, b, r['no']))
            taken.setdefault(track, []).append((a, b, r['no']))
            r['via'].append('高蔵寺5上り' if track == '5' else '高蔵寺3')
    for r in runs:
        del r['_units']
        r['via'] = list(dict.fromkeys(r['via']))
        if not r['via']:
            del r['via']
    return runs


out = {
    'timetable': '2020-03-14改正', 'source': 'U2 (始発・終着の時刻、両数、編成)',
    'note': '名古屋、高蔵寺などの始発・終着の時刻と両数は運用表のまま。途中駅の時刻 (at) は所要時間からの推定 (research のノート)。at は [駅, 着, 発]、=が付くものは通過。via は通る待避線と番線 (推定)。sets は実際の編成 (系列とグループ/両数、長野方から)、stock は代わりに走らせる車両。caps は時刻に合わせるための速度の上限 (tools/pace.mjs)。',
    'runs': {day: convert(day) for day in ('weekday', 'holiday')},
}
path = os.path.join(ROOT, 'data/timetable.json')
with open(path, 'w') as f:
    head = json.dumps({k: v for k, v in out.items() if k != 'runs'}, ensure_ascii=False)[:-1]
    f.write(head + ',\n"runs":{')
    f.write(',\n'.join(f'"{day}":[\n' + ',\n'.join(json.dumps(r, ensure_ascii=False, separators=(',', ':')) for r in runs) + '\n]' for day, runs in out['runs'].items()))
    f.write('}}\n')
print({d: len(r) for d, r in out['runs'].items()}, os.path.getsize(path))
