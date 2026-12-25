/* The app talks to its game service through a WebSocket. The proxy in front of the bot passes none, so the same
   conversation travels as long polls here: same interface as WebSocket, as far as the app uses it. */
const wait = ms => new Promise(z => setTimeout(z, ms));
export class PollSocket {
  constructor(ticket, request, base) {
    this.readyState = 0; this.onopen = this.onmessage = this.onclose = this.onerror = null;
    this.q = []; this.busy = false; this.w = 20; this.ask = request; this.url = base + '/sock'; this.run(ticket);
  }
  async run(ticket) {
    let r = null; try { r = await this.ask(this.url, {ticket}); } catch (e) {}
    if (this.readyState === 3) { if (r && r.sid) this.ask(this.url, {sid: r.sid, close: true}).catch(() => {}); return; }
    if (!r || !r.ok) return this.end(1006);
    this.sid = r.sid; this.readyState = 1; if (this.onopen) this.onopen({}); this.flush();
    let a = 0, bad = 0;
    while (this.readyState === 1) {
      let m = null; const t = Date.now(); try { m = await this.ask(this.url + '?sid=' + this.sid + '&a=' + a + '&w=' + this.w); } catch (e) { const s = Math.floor((Date.now() - t) / 1000); if (s >= 3 && s < this.w) this.w = Math.max(3, s - 2); }      /* a proxy that cuts long answers: ask for shorter ones */
      if (this.readyState !== 1) return;
      if (!m) { if (++bad > 4) return this.end(1006); await wait(250 * bad * bad); continue; }      /* a short hole in the network loses nothing: the server keeps what was not acknowledged */
      bad = 0; if (!m.ok) return this.end(1006);
      for (const [n, data] of m.m || []) { if (n <= a) continue; a = n; if (this.onmessage) this.onmessage({data: JSON.stringify(data)}); if (this.readyState !== 1) return; }
      if (m.closed) return this.end(m.code);
    }
  }
  send(text) { if (this.readyState !== 1) return; const m = JSON.parse(text); if (m.type === 'heartbeat') return; this.q.push(m); this.flush(); }      /* the open poll is the sign of life */
  async flush() {
    if (this.busy || this.readyState !== 1 || !this.q.length) return;
    this.busy = true; const l = this.q.splice(0, 40);
    for (let i = 1; i < 4 && this.readyState === 1; i++) { try { await this.ask(this.url, {sid: this.sid, send: l}); break; } catch (e) { await wait(300 * i); } }
    this.busy = false; if (this.q.length) this.flush();
  }
  close() { if (this.readyState === 3) return; const s = this.sid; this.readyState = 3; if (s) this.ask(this.url, {sid: s, close: true}).catch(() => {}); queueMicrotask(() => { if (this.onclose) this.onclose({code: 1000}); }); }
  end(code) { if (this.readyState === 3) return; this.readyState = 3; if (this.onclose) this.onclose({code: code || 1006}); }
}
