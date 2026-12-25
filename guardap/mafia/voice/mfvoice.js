/*
 * mfvoice.js - voice for the 16-seat turn based Mafia table (SPEC.md sections 5 and 7).
 * Plain ES module, no libraries. Runs in Telegram's in-app browser (WKWebView / Android WebView).
 *
 *   const v = createVoice({me, send, ice, onLevel, onState, log});
 *   v.plan({talk, next, all, room})   on every change of the game state
 *   v.onSignal({from, type, data})    for every signal from the server
 *   v.unlock()                        call synchronously from EVERY real tap (cheap, safe to repeat)
 *   v.mic(on)                         call from a tap the first time (it opens the microphone)
 *   v.mute(uid, on)  v.suspend()  v.resume()  v.close()
 *
 * Why playback goes through <audio> elements and not WebAudio (iOS):
 *  - an <audio playsinline> fed with the remote MediaStream is WebKit's native WebRTC path;
 *    a WebAudio path additionally depends on the AudioContext staying 'running' (iOS interrupts
 *    it on calls / app switches) and WebKit has had bugs with remote streams in WebAudio.
 *  - gating uses element.muted, because element.volume is read-only on iOS.
 *  - iOS only lets an element play with sound if it was started inside a tap, so a pool of
 *    elements is created up front and started by unlock(); later only srcObject is swapped.
 *  - levels of other people come from WebRTC statistics, so WebAudio is used only for my own
 *    microphone (an AnalyserNode that is not connected to the speakers).
 */

const GRACE_MS = 12000;     // keep a connection that is no longer planned
const RETRY_MS = 3000;      // first healing timeout; grows by 1 s per try
const MAX_TRIES = 5;
const DISC_MS = 4000;       // 'disconnected' this long counts as failed
const TICK_MS = 500;
const LEVEL_MS = 66;        // about 15 per second
const BITRATE = 32000;
const POOL = 16;
const LATER_MS = 800;       // links nobody is talking over yet are built after the turn change has settled

export function createVoice({ me, send, ice = [], onLevel = () => {}, onState = () => {}, log = () => {} }) {
  const myKey = String(me);
  const sid = Math.random().toString(36).slice(2, 10) + Date.now().toString(36);
  const peers = new Map();               // key -> peer
  const ids = new Map([[myKey, me]]);    // key -> uid exactly as the page gave it
  const muted = new Set();
  let talk = new Set(), next = new Set(), all = new Set(), room = 'none';
  let cidSeq = 0, closed = false, suspended = false, blocked = false;

  let ctx = null, micStream = null, micTrack = null, micSource = null, analyser = null, samples = null;
  let micWanted = false, micKeep = false, micAsking = false, micDenied = false, micLost = false;

  const key = (u) => { const k = String(u); if (!ids.has(k)) ids.set(k, u); return k; };
  // exactly one side starts a connection: the smaller uid
  const iStart = (k) => {
    const a = Number(myKey), b = Number(k);
    return Number.isFinite(a) && Number.isFinite(b) ? a < b : myKey < k;
  };

  /* ---------- who do I need ---------- */

  function wanted() {
    const s = new Set([...talk, ...next]);
    if (talk.has(myKey) || next.has(myKey)) for (const k of all) s.add(k);
    s.delete(myKey);
    return s;
  }

  // who may receive my microphone. At night / among allies never anybody outside talk+next.
  function audience() {
    const s = new Set([...talk, ...next]);
    if (room !== 'mafia' && room !== 'ocean') for (const k of all) s.add(k);
    return s;
  }

  /* ---------- state report ---------- */

  let lastState = '', stateQueued = false;
  function micState() {
    if (closed) return 'off';
    if (micAsking) return 'asking';
    if (micDenied) return 'denied';
    if (micLost) return 'lost';
    return micWanted && micTrack ? 'on' : 'off';
  }
  function report() {
    if (stateQueued) return;
    stateQueued = true;
    queueMicrotask(() => {
      stateQueued = false;
      const p = {};
      for (const [k, peer] of peers) p[k] = peer.state;
      const st = { mic: micState(), blocked, peers: p };
      const j = JSON.stringify(st);
      if (j !== lastState) { lastState = j; safe(() => onState(st)); }
    });
  }
  function safe(fn) { try { fn(); } catch (e) { log('callback error', e); } }

  /* ---------- audio elements ---------- */

  const box = document.createElement('div');
  box.setAttribute('aria-hidden', 'true');
  box.style.cssText = 'position:fixed;width:0;height:0;overflow:hidden';
  (document.body || document.documentElement).appendChild(box);
  const free = [], elements = [];

  function newElement() {
    const el = document.createElement('audio');
    el.autoplay = true;
    el.setAttribute('playsinline', '');
    box.appendChild(el);
    elements.push(el);
    return el;
  }
  for (let i = 0; i < POOL; i++) free.push(newElement());

  function silentWav() {
    const n = 800, b = new Uint8Array(44 + n), d = new DataView(b.buffer);
    const str = (o, s) => [...s].forEach((c, i) => { b[o + i] = c.charCodeAt(0); });
    str(0, 'RIFF'); d.setUint32(4, 36 + n, true); str(8, 'WAVE'); str(12, 'fmt ');
    d.setUint32(16, 16, true); d.setUint16(20, 1, true); d.setUint16(22, 1, true);
    d.setUint32(24, 8000, true); d.setUint32(28, 8000, true); d.setUint16(32, 1, true); d.setUint16(34, 8, true);
    str(36, 'data'); d.setUint32(40, n, true); b.fill(128, 44);
    return 'data:audio/wav;base64,' + btoa(String.fromCharCode(...b));
  }
  const SILENCE = silentWav();

  function play(el) {
    const r = el.play();
    if (r && r.catch) r.catch((e) => {
      if (e && e.name === 'NotAllowedError' && !closed) { blocked = true; armTap(); report(); }
    });
  }

  function gate(p) {
    if (!p.el) return;
    const hear = talk.has(p.key) && !muted.has(p.key);
    p.el.muted = !hear;
    if (hear && p.el.paused && p.el.srcObject) play(p.el);
  }

  function attach(p, track) {
    if (!p.el) p.el = free.pop() || newElement();
    p.el.dataset.uid = p.key;
    p.el.removeAttribute('src');
    p.el.muted = true;
    p.el.srcObject = new MediaStream([track]);
    gate(p);
    play(p.el);
  }

  function release(p) {
    const el = p.el;
    if (!el) return;
    p.el = null;
    el.pause();
    el.srcObject = null;
    delete el.dataset.uid;
    el.muted = false;
    free.push(el);
  }

  /* ---------- microphone ---------- */

  function ensureCtx() {
    if (closed) return;
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!ctx && AC) ctx = new AC();
    if (ctx && ctx.state !== 'running') ctx.resume().catch(() => {});
  }

  function wireAnalyser() {
    if (!ctx || !micStream) return;
    if (micSource) micSource.disconnect();
    micSource = ctx.createMediaStreamSource(micStream);
    analyser = ctx.createAnalyser();
    analyser.fftSize = 1024;
    samples = new Float32Array(analyser.fftSize);
    micSource.connect(analyser);   // deliberately not connected to the speakers
  }

  function dropMic() {
    if (micSource) micSource.disconnect();
    if (micTrack) { micTrack.onended = null; micTrack.stop(); }
    if (micStream) micStream.getTracks().forEach((t) => t.stop());
    micSource = analyser = micTrack = micStream = null;
  }

  function lost(why) {
    log('microphone lost:', why);
    micLost = true;
    dropMic();
    applyMic();
    armTap();
    report();
  }

  function openMic() {
    if (closed || micAsking || micTrack) return;
    micAsking = true; micDenied = false;
    report();
    let req;
    try {
      req = navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true }, video: false,
      });
    } catch (e) { req = Promise.reject(e); }
    req.then((stream) => {
      micAsking = false;
      if (closed || !micWanted && !micKeep) { stream.getTracks().forEach((t) => t.stop()); report(); return; }
      micStream = stream;
      micTrack = stream.getAudioTracks()[0];
      micTrack.enabled = false;
      micTrack.onended = () => lost('track ended');
      micLost = false;
      wireAnalyser();
      applyMic();
      for (const p of peers.values()) if (p.el) play(p.el);   // capturing: iOS now allows playback
      report();
    }, (e) => {
      micAsking = false;
      if (closed) return;
      if (e && (e.name === 'NotAllowedError' || e.name === 'SecurityError')) micDenied = true;
      else { micLost = true; armTap(); }
      log('getUserMedia failed', e && e.name);
      report();
    });
  }

  const live = () => !closed && !suspended && micWanted && !!micTrack && talk.has(myKey);

  function applyMic() {
    const on = live();
    if (micTrack) micTrack.enabled = on;
    const aud = audience();
    for (const p of peers.values()) {
      if (!p.tx) continue;
      const t = on && aud.has(p.key) ? micTrack : null;
      // compare with what was last asked for: sender.track lags behind a replaceTrack() still in progress
      if (p.sending !== t) {
        p.sending = t;
        p.tx.sender.replaceTrack(t).catch((e) => { p.sending = undefined; log('replaceTrack', e); });
      }
    }
  }

  /* ---------- recovering on the next tap ---------- */

  let armed = false;
  const TAPS = ['pointerup', 'touchend', 'click'];
  function onTap() { api.unlock(); }
  function armTap() {
    if (armed || closed) return;
    armed = true;
    TAPS.forEach((t) => document.addEventListener(t, onTap, true));
  }
  function disarmTap() {
    armed = false;
    TAPS.forEach((t) => document.removeEventListener(t, onTap, true));
  }

  /* ---------- signalling and peers ---------- */

  function sig(k, type, data) {
    try {
      const r = send(ids.get(k), type, data);
      if (r && r.catch) r.catch((e) => log('send failed', type, e));
    } catch (e) { log('send failed', type, e); }
  }

  function getPeer(k) {
    let p = peers.get(k);
    if (p) return p;
    p = {
      key: k, pc: null, tx: null, el: null, cid: null, rev: 0, rsid: null, state: 'new',
      tries: 0, deadline: 0, failedAt: 0, discAt: 0, dropAt: 0, sentAt: 0, level: null,
      ice: [], chain: Promise.resolve(),
    };
    peers.set(k, p);
    report();
    return p;
  }

  // all operations on one connection run one after another
  function queue(p, fn) {
    p.chain = p.chain.then(() => (closed || peers.get(p.key) !== p ? null : fn())).catch((e) => log('peer', p.key, e));
  }

  function setState(p, s) { if (p.state !== s) { p.state = s; report(); } }

  function arm(p) { p.deadline = performance.now() + RETRY_MS + p.tries * 1000; }

  function closePc(p) {
    const pc = p.pc;
    p.pc = null; p.tx = null; p.sending = null; p.cands = false; p.level = null; p.discAt = 0;
    release(p);
    if (pc) {
      pc.onicecandidate = pc.ontrack = pc.onconnectionstatechange = null;
      pc.close();
    }
  }

  function makePc(p, cid) {
    closePc(p);
    p.cid = cid; p.rev = 0;
    const pc = new RTCPeerConnection({ iceServers: ice, bundlePolicy: 'max-bundle' });
    p.pc = pc;
    pc.onicecandidate = (e) => {
      if (p.pc === pc && e.candidate) sig(p.key, 'ice', { sid, cid: p.cid, c: e.candidate.toJSON() });
    };
    pc.ontrack = (e) => { if (p.pc === pc && e.track.kind === 'audio') attach(p, e.track); };
    pc.onconnectionstatechange = () => {
      if (p.pc !== pc) return;
      const s = pc.connectionState;
      if (s === 'connected') { p.tries = 0; p.discAt = 0; setState(p, 'on'); tune(p); }
      else if (s === 'disconnected') { p.discAt = performance.now(); setState(p, 'connecting'); }
      else if (s === 'failed') { setState(p, 'connecting'); iceFailed(p); }
    };
    setState(p, 'connecting');
    return pc;
  }

  // Opus: DTX has no sender parameter, so it is asked for in the SDP we receive (it steers our encoder)
  function opusSdp(sdp) {
    const m = /a=rtpmap:(\d+) opus\/48000/i.exec(sdp);
    if (!m) return sdp;
    return sdp.replace(new RegExp('a=fmtp:' + m[1] + ' ([^\\r\\n]*)'), (line, params) => {
      let s = params;
      if (!/usedtx=/.test(s)) s += ';usedtx=1';
      if (!/maxaveragebitrate=/.test(s)) s += ';maxaveragebitrate=' + BITRATE;
      return 'a=fmtp:' + m[1] + ' ' + s;
    });
  }

  async function setRemote(pc, type, sdp) {
    try { await pc.setRemoteDescription({ type, sdp: opusSdp(sdp) }); }
    catch (e) { log('edited SDP refused, using the original', e); await pc.setRemoteDescription({ type, sdp }); }
  }

  function tune(p) {
    const sender = p.tx && p.tx.sender;
    if (!sender) return;
    try {
      const prm = sender.getParameters();
      if (!prm.encodings || !prm.encodings.length) return;
      if (prm.encodings[0].maxBitrate === BITRATE) return;
      prm.encodings[0].maxBitrate = BITRATE;
      sender.setParameters(prm).catch((e) => log('setParameters', e));
    } catch (e) { log('setParameters', e); }
  }

  async function flushIce(p) {
    const pc = p.pc;
    if (!pc || !pc.remoteDescription) return;
    const mine = p.ice.filter((x) => x.sid === p.rsid && x.cid === p.cid);
    p.ice = p.ice.filter((x) => !mine.includes(x));
    for (const x of mine) {
      try { await pc.addIceCandidate(x.c); p.cands = true; } catch (e) { log('ice', e); }
    }
  }

  function sendDesc(p) {
    const d = p.pc && p.pc.localDescription;
    if (!d) return;
    const data = { sid, cid: p.cid, rev: p.rev, sdp: d.sdp };
    if (d.type === 'answer') data.to = p.rsid;
    p.sentAt = performance.now();
    sig(p.key, d.type, data);
  }

  // initiator: a brand new connection
  function offerNew(p) {
    arm(p);   // now, so that a plan() arriving before the queued work does not offer twice
    queue(p, async () => {
      const pc = makePc(p, ++cidSeq);
      arm(p);
      p.tx = pc.addTransceiver('audio', { direction: 'sendrecv' });
      applyMic();
      const offer = await pc.createOffer();
      if (p.pc !== pc) return;
      await pc.setLocalDescription(offer);
      if (p.pc === pc) sendDesc(p);
    });
  }

  function restartIce(p) {
    queue(p, async () => {
      const pc = p.pc;
      if (!pc) return;
      if (pc.signalingState !== 'stable') { offerNew(p); return; }
      p.rev++;
      arm(p);
      const offer = await pc.createOffer({ iceRestart: true });
      if (p.pc !== pc) return;
      await pc.setLocalDescription(offer);
      if (p.pc === pc) sendDesc(p);
    });
  }

  function giveUp(p) {
    log('giving up until the next plan:', p.key);
    sig(p.key, 'bye', { sid, cid: p.cid, want: false });   // so the other side does not sit on a dead 'on' link
    closePc(p);
    p.failedAt = performance.now();
    setState(p, 'failed');
  }

  function iceFailed(p) {
    p.discAt = 0;
    if (++p.tries > MAX_TRIES) return giveUp(p);
    if (iStart(p.key)) restartIce(p);
    else { arm(p); sig(p.key, 'bye', { sid, cid: p.cid, want: 'restart' }); }
  }

  function start(p) {
    p.tries = 0; p.failedAt = 0;
    setState(p, 'new');
    if (iStart(p.key)) offerNew(p);
    else { arm(p); sig(p.key, 'bye', { sid, cid: null, want: 'hello' }); }   // "I have nothing, please offer"
  }

  function retry(p) {
    if (++p.tries > MAX_TRIES) return giveUp(p);
    arm(p);
    // answered, has addresses, still connecting (slow phone or network): one more round before tearing it down
    const d = p.pc && p.pc.signalingState === 'stable' && p.pc.remoteDescription;
    if (p.tries === 1 && d && (p.cands || /a=candidate:/.test(d.sdp))) return;
    if (iStart(p.key)) {
      // first repeat the same offer (the offer or the answer got lost), then start over
      if (p.pc && p.pc.signalingState === 'have-local-offer' && p.tries === 1) sendDesc(p);
      else offerNew(p);
    } else {
      sig(p.key, 'bye', { sid, cid: p.pc ? p.cid : null, want: 'hello' });
    }
  }

  function drop(p, tell) {
    if (tell) sig(p.key, 'bye', { sid, cid: p.cid, want: false });
    closePc(p);
    peers.delete(p.key);
    report();
  }

  function tick() {
    if (closed) return;
    const now = performance.now(), want = wanted();
    for (const p of [...peers.values()]) {
      if (p.dropAt) {
        if (now >= p.dropAt) drop(p, true);
        continue;
      }
      if (!want.has(p.key) || p.state === 'failed') continue;
      if (p.discAt && now - p.discAt > DISC_MS) { iceFailed(p); continue; }
      if (p.state !== 'on' && p.deadline && now > p.deadline) retry(p);
    }
  }

  async function onOffer(p, d) {
    if (p.rsid === d.sid && p.cid !== null) {
      if (d.cid < p.cid) return;                                  // old message
      if (d.cid === p.cid && p.pc) {
        if (d.rev < p.rev) return;
        if (d.rev === p.rev) { if (p.pc.signalingState === 'stable') sendDesc(p); return; }   // answer got lost
      }
    }
    let pc = p.pc;
    if (!pc || p.rsid !== d.sid || p.cid !== d.cid) {
      // a restart offer for a connection I do not have (I reloaded): ask for a fresh one
      if (d.rev > 0) { sig(p.key, 'bye', { sid, cid: null, want: 'hello' }); return; }
      pc = makePc(p, d.cid);
      arm(p);
    }
    p.rsid = d.sid; p.rev = d.rev;
    await setRemote(pc, 'offer', d.sdp);
    if (p.pc !== pc) return;
    p.tx = pc.getTransceivers()[0];
    p.tx.direction = 'sendrecv';
    applyMic();
    const answer = await pc.createAnswer();
    if (p.pc !== pc) return;
    await pc.setLocalDescription(answer);
    if (p.pc !== pc) return;
    sendDesc(p);
    tune(p);
    await flushIce(p);
  }

  async function onAnswer(p, d) {
    const pc = p.pc;
    if (!pc || d.to !== sid || d.cid !== p.cid) return;
    // a different instance answers my current offer: they reloaded and got the old offer again
    if (p.rsid !== null && p.rsid !== d.sid) { p.rsid = null; p.tries = 0; offerNew(p); return; }
    if (d.rev !== p.rev || pc.signalingState !== 'have-local-offer') return;
    p.rsid = d.sid;
    await setRemote(pc, 'answer', d.sdp);
    if (p.pc !== pc) return;
    tune(p);
    await flushIce(p);
  }

  function onBye(p, d) {
    if (!d.want) {   // the other side closed; if I still need it the next tick asks again
      if (p.pc && d.cid === p.cid && d.sid === p.rsid) {
        closePc(p); setState(p, 'new');
        p.deadline = performance.now() + 1000;
        if (p.dropAt) drop(p, false);
      }
      return;
    }
    if (!iStart(p.key)) return;
    if (p.state === 'failed') { if (p.rsid !== d.sid) { p.tries = 0; p.rsid = null; offerNew(p); } return; }
    if (p.rsid !== null && p.rsid !== d.sid) { p.rsid = null; p.tries = 0; offerNew(p); return; }   // reloaded
    if (!p.pc) { offerNew(p); return; }
    if (d.want === 'restart') { if (d.cid === p.cid) iceFailed(p); return; }
    if (performance.now() - p.sentAt < 1000) return;                              // offer still on its way
    if (p.pc.signalingState === 'have-local-offer' && p.rev === 0) sendDesc(p);
    else if (d.cid !== p.cid) offerNew(p);                                        // they do not have my connection
  }

  /* ---------- plan ---------- */

  function sync() {
    const now = performance.now(), want = wanted();
    let n = 0;
    for (const k of want) {
      const p = peers.get(k);
      if (!p) {
        if (talk.has(k) || talk.has(myKey)) start(getPeer(k));
        // spread out: up to 14 new connections at once would stall a phone just as somebody starts to speak
        else setTimeout(() => { if (!closed && !peers.has(k) && wanted().has(k)) start(getPeer(k)); }, LATER_MS + 60 * n++);
        continue;
      }
      p.dropAt = 0;
      if (p.state === 'failed' && now - p.failedAt > RETRY_MS) start(p);
      else if (p.state !== 'failed' && !p.deadline) start(p);
    }
    for (const p of peers.values()) {
      if (!want.has(p.key) && !p.dropAt) p.dropAt = now + GRACE_MS;
      gate(p);
    }
    applyMic();
    report();
  }

  /* ---------- levels ---------- */

  const scale = (rms) => Math.max(0, Math.min(1, Math.sqrt(rms) * 1.5 - 0.05));
  let heard = new Set(), levelBusy = false;

  async function peerLevel(p) {
    const rx = p.tx && p.tx.receiver;
    if (!rx) return 0;
    let raw = 0;
    const stats = await rx.getStats();
    stats.forEach((s) => {
      if (s.type !== 'inbound-rtp' || (s.kind || s.mediaType) !== 'audio') return;
      if (s.totalAudioEnergy !== undefined && s.totalSamplesDuration !== undefined) {
        const prev = p.level;
        p.level = [s.totalAudioEnergy, s.totalSamplesDuration];
        if (prev && s.totalSamplesDuration > prev[1]) {
          raw = Math.sqrt(Math.max(0, s.totalAudioEnergy - prev[0]) / (s.totalSamplesDuration - prev[1]));
        } else raw = s.audioLevel || 0;
      } else raw = s.audioLevel || 0;
    });
    return raw;
  }

  async function levels() {
    if (closed || suspended || levelBusy) return;
    levelBusy = true;
    try {
      const out = new Map();
      if (live() && analyser) {
        analyser.getFloatTimeDomainData(samples);
        let sum = 0;
        for (const x of samples) sum += x * x;
        out.set(myKey, scale(Math.sqrt(sum / samples.length)));
      }
      await Promise.all([...peers.values()]
        .filter((p) => p.state === 'on' && p.el && !p.el.muted && !p.el.paused)
        .map(async (p) => { const v = scale(await peerLevel(p).catch(() => 0)); out.set(p.key, v); }));
      if (closed) return;
      for (const k of heard) if (!out.has(k)) safe(() => onLevel(ids.get(k), 0));   // close the lips
      for (const [k, v] of out) safe(() => onLevel(ids.get(k), v));
      heard = new Set(out.keys());
    } finally { levelBusy = false; }
  }

  const tickTimer = setInterval(tick, TICK_MS);
  let levelTimer = setInterval(levels, LEVEL_MS);

  /* ---------- interface ---------- */

  const api = {
    plan(links = {}) {
      if (closed) return;
      const set = (a) => new Set((a || []).map(key));
      talk = set(links.talk); next = set(links.next); all = set(links.all);
      room = links.room || 'none';
      sync();
    },

    onSignal({ from, type, data } = {}) {
      if (closed || !data || !data.sid) return;
      const k = key(from);
      if (k === myKey) return;
      if (type === 'ice') {
        const p = peers.get(k) || (iStart(k) ? null : getPeer(k));
        if (!p) return;
        p.ice.push({ sid: data.sid, cid: data.cid, c: data.c });
        if (p.ice.length > 100) p.ice.shift();
        if (!p.pc && !wanted().has(k) && !p.dropAt) p.dropAt = performance.now() + GRACE_MS;
        queue(p, () => flushIce(p));
        return;
      }
      if (type === 'bye' && !data.want && !peers.has(k)) return;
      if (type === 'answer' && !peers.has(k)) return;
      if (type === 'bye' && !iStart(k) && data.want) return;
      const p = getPeer(k);
      // somebody needs me although my plan does not say so (yet): accept, but only for the grace time
      if (!wanted().has(k) && !p.dropAt) p.dropAt = performance.now() + GRACE_MS;
      if (type === 'offer' && !iStart(k)) queue(p, () => onOffer(p, data));
      else if (type === 'answer' && iStart(k)) queue(p, () => onAnswer(p, data));
      else if (type === 'bye') queue(p, () => onBye(p, data));
    },

    // synchronous on purpose: everything here needs the tap that is being handled
    unlock() {
      if (closed) return;
      disarmTap();
      blocked = false;
      ensureCtx();
      const inUse = new Set([...peers.values()].map((p) => p.el).filter(Boolean));
      for (const el of elements) {
        if (inUse.has(el)) { play(el); continue; }
        if (el.dataset.primed) continue;
        el.src = SILENCE;
        const r = el.play();
        if (r) r.then(() => { el.dataset.primed = '1'; }, (e) => {
          if (e && e.name === 'NotAllowedError' && !closed) { blocked = true; armTap(); report(); }
        });
      }
      if (micLost && micWanted) openMic();
      report();
    },

    // keep: off, but needed again soon (a turn to come): the phone need not be asked again. Otherwise the microphone is given back
    mic(on, keep = false) {
      if (closed) return;
      micWanted = !!on; micKeep = !!keep;
      if (micWanted) { ensureCtx(); if (!micTrack) openMic(); }
      else { micDenied = false; micLost = false; }
      applyMic();
      if (!micWanted && !micKeep && micTrack) dropMic();
      report();
    },

    mute(uid, on = true) {
      if (closed) return;
      const k = key(uid);
      if (on) muted.add(k); else muted.delete(k);
      const p = peers.get(k);
      if (p) gate(p);
    },

    suspend() {
      if (closed || suspended) return;
      suspended = true;
      applyMic();   // nothing leaves a hidden page
      clearInterval(levelTimer);
      for (const k of heard) safe(() => onLevel(ids.get(k), 0));
      heard = new Set();
    },

    resume() {
      if (closed || !suspended) return;
      suspended = false;
      levelTimer = setInterval(levels, LEVEL_MS);
      if (ctx && ctx.state !== 'running') { ctx.resume().catch(() => {}); armTap(); }
      if (micTrack) {
        const t = micTrack;
        if (t.readyState === 'ended') lost('ended while hidden');
        // iOS may leave the track 'muted' for good after a call
        else if (t.muted) setTimeout(() => { if (!closed && micTrack === t && t.muted) lost('stayed muted'); }, 1500);
      }
      for (const p of peers.values()) { if (p.el) play(p.el); p.tries = 0; }
      sync();
    },

    close() {
      if (closed) return;
      for (const p of [...peers.values()]) drop(p, true);
      closed = true;
      clearInterval(tickTimer);
      clearInterval(levelTimer);
      disarmTap();
      dropMic();
      for (const el of elements) { el.pause(); el.srcObject = null; el.removeAttribute('src'); }
      box.remove();
      elements.length = free.length = 0;
      if (ctx) ctx.close().catch(() => {});
      ctx = null;
      for (const k of heard) safe(() => onLevel(ids.get(k), 0));
      heard = new Set();
      safe(() => onState({ mic: 'off', blocked: false, peers: {} }));
    },
  };
  return api;
}
