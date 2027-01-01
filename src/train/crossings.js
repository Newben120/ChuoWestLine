// The level crossings of the section: when the alarm starts and how far the arms are down. Without pictures, like signals.js.
//
// As on the real line the alarm starts when a train comes within a fixed distance that leaves enough time at the highest speed; a
// slow train keeps the crossing closed longer. A train that stops at a station before the crossing starts it when it leaves.

export class Crossings {
  /** @param {Line} line @param {{timing: object, list: object[]}} data data/crossings.json */
  constructor(line, { timing, list }) {
    this.timing = timing;
    const down = line.tracks.get('down');
    this.list = list.map((c) => { const p = down.at(c.s); return { ...c, x: p.x, y: p.y, z: p.z, rings: false, since: 0, arm: 1, late: 1, from: { down: false, up: false } }; });
    this.jump = true;
  }

  /** After a jump in time the arms are at once where they belong. */
  reset() { this.jump = true; }

  /** Where the crossings lie on the way of a train. */
  #places(s) {
    return s.crossings ??= this.list.map((c) => {
      const near = s.path.nearest(c.x, c.z);
      return near.distance < 15 ? s.way.place(near.d) : null;
    });
  }

  /** @returns {number | null} metres from the place where a train starts the alarm, null = it does not close this crossing */
  #closes(s, c, u) {
    const { reach, clear } = this.timing, { train, consist, phase } = s;
    const half = c.width / 2, gap = u - half - train.u;
    if (gap > reach || train.u - consist.total > u + half + clear) return null;
    if (gap > 0) {
      if (phase === 'running') { const stop = s.next; if (stop && !stop.pass && stop.u < u - half) return null; }
      else if (phase !== 'buzzer') return null;
    }
    return reach - gap;
  }

  /** @param {Service[]} services @param {number} now @param {number} dt */
  update(services, now, dt) {
    const { wait, lower, raise, pause } = this.timing;
    for (let i = 0; i < this.list.length; i++) {
      const c = this.list[i];
      let run = null;
      c.from.down = c.from.up = false;
      for (const s of services) {
        const u = this.#places(s)[i];
        const way = u === null ? null : this.#closes(s, c, u);
        if (way === null) continue;
        c.from[s.dir > 0 ? 'down' : 'up'] = true;
        run = Math.max(run ?? 0, way / Math.max(s.train.speed / 3.6, 4));
      }
      const rings = run !== null;
      if (rings !== c.rings || this.jump) {
        c.rings = rings;
        c.since = this.jump ? now - (rings ? run : 99) : now;
      }
      const t = now - c.since, late = lower * 0.45;                       // the arms on the way out come down a little later
      const to = (from) => (rings ? (t > from ? 0 : 1) : t > pause ? 1 : 0);
      const go = (arm, goal) => (this.jump ? goal : goal < arm ? Math.max(goal, arm - dt / lower) : Math.min(goal, arm + dt / raise));
      if (rings || c.arm < 1 || c.late < 1 || this.jump) {
        c.arm = go(c.arm, to(wait));
        c.late = go(c.late, to(wait + late));
      }
    }
    this.jump = false;
  }
}
