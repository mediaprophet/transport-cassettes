/* Peer-to-peer V2V Convoy Mesh (2–4 players) via BroadcastChannel('spine-slice-v2v-mesh')
 * plus optional manual WebRTC DataChannel SDP copy/paste signalling (no central server needed).
 * Copyright (c) 2026 Timothy Charles Holborn | CC BY-NC-ND 4.0
 */
export class ConvoyMesh {
  constructor(onPeersChanged, onResourceOffer) {
    this.peerId = 'UNIT-' + Math.random().toString(36).slice(2, 6).toUpperCase();
    this.channel = typeof BroadcastChannel !== 'undefined' ? new BroadcastChannel('spine-slice-v2v-mesh') : null;
    this.peers = new Map();
    this.onPeersChanged = onPeersChanged || (() => {});
    this.onResourceOffer = onResourceOffer || (() => {});
    this.rtc = null;
    this.dc = null;
    this.lastBroadcast = 0;

    if (this.channel) {
      this.channel.onmessage = (ev) => this._handleMessage(ev.data);
    }
    this._pruneTimer = setInterval(() => this._prunePeers(), 4000);
  }

  _handleMessage(msg) {
    if (!msg || !msg.peerId || msg.peerId === this.peerId) return;
    if (msg.type === 'state') {
      this.peers.set(msg.peerId, { ...msg, updatedAt: Date.now() });
      this.onPeersChanged(this.getPeers());
    } else if (msg.type === 'resource_share') {
      this.onResourceOffer(msg);
    }
  }

  _prunePeers() {
    const now = Date.now();
    let changed = false;
    for (const [id, p] of this.peers.entries()) {
      if (now - p.updatedAt > 12000) {
        this.peers.delete(id);
        changed = true;
      }
    }
    if (changed) this.onPeersChanged(this.getPeers());
  }

  broadcastState(telemetry) {
    const now = Date.now();
    if (now - this.lastBroadcast < 600) return;
    this.lastBroadcast = now;
    const msg = {
      type: 'state',
      peerId: this.peerId,
      vehicleId: telemetry.vehicle_id || 'VEH-N80-4X4',
      biomeId: telemetry.biome_id || 'coastal',
      x: telemetry.x || 0,
      z: telemetry.z || 0,
      busV: telemetry.bus_voltage_v || 48,
      fuelPct: telemetry.fuel_pct || 0,
      socPct: telemetry.battery_soc_pct || 0,
      faults: telemetry.rules_fail || 0,
    };
    if (this.channel) {
      try { this.channel.postMessage(msg); } catch (_) {}
    }
    if (this.dc && this.dc.readyState === 'open') {
      try { this.dc.send(JSON.stringify(msg)); } catch (_) {}
    }
  }

  shareResource(kind, amount) {
    const msg = { type: 'resource_share', peerId: this.peerId, kind, amount, ts: Date.now() };
    if (this.channel) this.channel.postMessage(msg);
    if (this.dc && this.dc.readyState === 'open') this.dc.send(JSON.stringify(msg));
    return msg;
  }

  async createRtcOffer() {
    this.rtc = new RTCPeerConnection({ iceServers: [] });
    this.dc = this.rtc.createDataChannel('spine-slice-v2v');
    this.dc.onmessage = (ev) => {
      try { this._handleMessage(JSON.parse(ev.data)); } catch (_) {}
    };
    const offer = await this.rtc.createOffer();
    await this.rtc.setLocalDescription(offer);
    return JSON.stringify(this.rtc.localDescription);
  }

  async acceptRtcAnswer(answerJson) {
    if (!this.rtc) return false;
    await this.rtc.setRemoteDescription(JSON.parse(answerJson));
    return true;
  }

  getPeers() {
    return Array.from(this.peers.values());
  }

  destroy() {
    clearInterval(this._pruneTimer);
    if (this.channel) this.channel.close();
    if (this.rtc) this.rtc.close();
  }
}
