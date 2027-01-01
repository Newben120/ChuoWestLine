const KEY = 'chuo-west-line', FRESH = 180000, EVERY = 1500;             // milliseconds

const read = () => { try { return JSON.parse(sessionStorage.getItem(KEY)); } catch { return null; } };
const write = (v) => { try { sessionStorage.setItem(KEY, JSON.stringify(v)); } catch { /* a page without storage starts from the beginning */ } };

/** Remembers for this tab where the visitor stands, so that a page that had to be loaded again goes on from there. */
export class Memo {
  constructor(app) {
    this.app = app;
    this.start = this.last = performance.now();
    const old = read();
    const fresh = old && Date.now() - old.at < FRESH;
    this.again = fresh ? (old.again ?? 0) + 1 : 0;
    this.found = fresh && this.again <= 3 ? old : null;
    this.broken = Boolean(fresh && !old.left);                                       // the page before did not end by itself: it was too much for the machine
    addEventListener('pagehide', () => this.#leave(true));
    addEventListener('pageshow', () => this.#leave(false));
    document.addEventListener('visibilitychange', () => this.#leave(document.hidden));
  }

  #leave(left) {
    const old = read();
    if (old) write({ ...old, left });
  }

  update() {
    const t = performance.now();
    if (t - this.last < EVERY) return;
    this.last = t;
    const { walker, rider, service, cameras, fleet, day } = this.app;
    if (t - this.start > 60000) this.again = 0;                                      // it has run well for a while
    write({ at: Date.now(), left: document.hidden, again: this.again, now: fleet.now, day, station: walker.place.station, platform: walker.place.p.id, s: walker.s, f: walker.f, yaw: walker.look.yaw, pitch: walker.look.pitch,
      ride: cameras.id === 'window' && rider.car ? { no: service.run.no, car: service.consist.cars.indexOf(rider.car), ...rider.at, yaw: rider.look.yaw, pitch: rider.look.pitch, seat: rider.space().seats.indexOf(rider.seat) } : null });
  }
}
