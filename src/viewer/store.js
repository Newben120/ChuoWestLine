import sizes from 'virtual:sizes';

const PLACE = /^(sets\/.*glb|world\/cover\/|astc\/sets_)/;                 // belongs to one place on the line, needed again on the way back

/** Stands between the page and the net: counts what has arrived, and keeps the files of the places still to come. The browser holds them outside the memory of the page. */
export class Store {
  constructor(base) {
    this.base = new URL(base, location.href).href;
    this.kept = new Map();
    this.asked = this.got = 0;
    const plain = window.fetch.bind(window);
    this.plain = (what, how) => plain(what, how);
    window.fetch = (what, how) => this.#fetch(what, how);
  }

  async #fetch(what, how) {
    const url = what instanceof Request ? what.url : new URL(what, location.href).href, name = url.startsWith(this.base) ? decodeURI(url.slice(this.base.length)) : '';
    if (!sizes[name]) return this.plain(what, how);
    if (PLACE.test(name) || this.kept.has(name)) {
      const blob = await this.#keep(name);
      if (!PLACE.test(name)) this.kept.delete(name);
      if (blob) return new Response(blob);
    }
    return this.#counted(name, await this.plain(what, how));
  }

  #counted(name, answer) {
    this.asked += sizes[name];
    if (!answer.ok || !answer.body) return answer;
    const count = new TransformStream({ transform: (part, out) => { this.got += part.byteLength; out.enqueue(part); } });
    return new Response(answer.body.pipeThrough(count), { status: answer.status, headers: answer.headers });
  }

  #keep(name, how) {
    if (!this.kept.has(name)) {
      this.kept.set(name, this.plain(this.base + name, how).then((r) => (r.ok ? this.#counted(name, r).blob() : null)).catch(() => null).then((b) => {
        if (!b) this.kept.delete(name);                                      // the next time it is asked for again
        return b;
      }));
    }
    return this.kept.get(name);
  }

  /** Fetches files one after the other for later. @param {string[]} names */
  async fill(names) {
    for (const name of names) if (sizes[name]) await this.#keep(name, { priority: 'low' });
  }

  size(name) { return sizes[name] ?? 0; }

  /** Files of the page that match. */
  names(test) { return Object.keys(sizes).filter((n) => test.test(n)); }
}
