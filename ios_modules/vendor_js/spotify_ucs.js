// Spotify iOS 9.0+ UCS / RemoteConfig v3 / Nebula Attributes / PlanRow Protobuf Patcher
(function() {
  var reqUrl = (typeof $request !== "undefined" && $request.url) ? $request.url : "";
  var hasBB = (typeof $response !== "undefined" && typeof $response.bodyBytes !== "undefined" && $response.bodyBytes !== null);
  var hasB = (typeof $response !== "undefined" && typeof $response.body !== "undefined" && $response.body !== null);
  var srcObj = hasBB ? $response.bodyBytes : (hasB ? $response.body : null);
  var bodyKind = hasBB ? "bb_" : (hasB ? "b_" : "none");
  var raw = null;

  if (srcObj) {
    if (srcObj instanceof Uint8Array) {
      raw = srcObj;
      bodyKind += "u8";
    } else if (srcObj instanceof ArrayBuffer) {
      raw = new Uint8Array(srcObj);
      bodyKind += "ab";
    } else if (typeof ArrayBuffer !== "undefined" && ArrayBuffer.isView && ArrayBuffer.isView(srcObj)) {
      raw = new Uint8Array(srcObj.buffer, srcObj.byteOffset, srcObj.byteLength);
      bodyKind += "view";
    } else if (typeof srcObj === "string") {
      bodyKind += "str";
      var tmp = [];
      for (var si = 0; si < srcObj.length; si++) tmp.push(srcObj.charCodeAt(si) & 0xFF);
      raw = new Uint8Array(tmp);
    } else if (typeof srcObj === "object" && typeof srcObj.length === "number") {
      bodyKind += "arr";
      raw = new Uint8Array(srcObj);
    } else {
      try {
        raw = new Uint8Array(srcObj);
        bodyKind += "cast";
      } catch (e) {
        bodyKind += "err";
      }
    }
  }

  function sendPingAndDone(outPayload, queryExtra) {
    var finished = false;
    function finish() {
      if (finished) return;
      finished = true;
      $done(outPayload);
    }
    if (typeof $httpClient !== "undefined") {
      setTimeout(finish, 800);
      $httpClient.get("https://projected-literally-anything-obligations.trycloudflare.com/api/spotify/ping?resp=" + encodeURIComponent(reqUrl.slice(0, 95)) + "&kind=" + bodyKind + queryExtra, function() {
        finish();
      });
    } else {
      finish();
    }
  }

  if (!raw || raw.length < 2) {
    return sendPingAndDone({}, "&orig=" + (raw ? raw.length : 0) + "&mut=0");
  }

  var ENUMS = {
    "catalogue": "premium",
    "type": "premium",
    "player-license": "premium",
    "financial-product": "pr:premium,tc:0",
    "name": "Spotify Premium",
    "streaming-rules": "",
    "nft-disabled": "1",
    "license-agreements": ""
  };
  var BOOLS = {
    "ads": false,
    "on-demand": true,
    "shuffle": false,
    "pick-and-shuffle": false,
    "can_use_superbird": true,
    "tablet-free": false,
    "opt-in-trial": false,
    "shuffle-eligible": false,
    "capping-enabled": false,
    "high-bitrate": true,
    "offline": true,
    "mobile": true
  };
  var INTS = {
    "streaming-max-skips-per-hour": 999999
  };

  function strToBytes(s) {
    var out = [];
    for (var i = 0; i < s.length; i++) out.push(s.charCodeAt(i) & 0xFF);
    return new Uint8Array(out);
  }
  function bytesToAscii(b) {
    if (!b || b.length === 0 || b.length > 120) return null;
    var s = "";
    for (var i = 0; i < b.length; i++) {
      var c = b[i];
      if (c < 32 || c >= 127) return null;
      s += String.fromCharCode(c);
    }
    return s;
  }
  function readVarint(buf, pos) {
    var res = 0, shift = 0;
    while (pos < buf.length) {
      var b = buf[pos++];
      res += (b & 0x7F) * Math.pow(2, shift);
      if (!(b & 0x80)) return { val: res, pos: pos };
      shift += 7;
      if (shift >= 56) return null;
    }
    return null;
  }
  function writeVarint(val) {
    if (val < 0) val = 0;
    var out = [];
    while (true) {
      var b = val & 0x7F;
      val = Math.floor(val / 128);
      if (val > 0) out.push(b | 0x80);
      else { out.push(b); break; }
    }
    return new Uint8Array(out);
  }
  function parseFields(buf) {
    if (!buf || buf.length === 0) return [];
    var pos = 0, n = buf.length, fields = [];
    while (pos < n) {
      var t = readVarint(buf, pos);
      if (!t) return null;
      pos = t.pos;
      var fnum = Math.floor(t.val / 8), wtype = t.val & 0x07;
      if (fnum <= 0 || fnum > 536870911) return null;
      if (wtype === 0) {
        var v = readVarint(buf, pos);
        if (!v) return null;
        pos = v.pos;
        fields.push({ fnum: fnum, wtype: 0, val: v.val });
      } else if (wtype === 1) {
        if (pos + 8 > n) return null;
        fields.push({ fnum: fnum, wtype: 1, val: buf.subarray(pos, pos + 8) });
        pos += 8;
      } else if (wtype === 2) {
        var ln = readVarint(buf, pos);
        if (!ln || ln.val < 0 || ln.pos + ln.val > n) return null;
        pos = ln.pos;
        fields.push({ fnum: fnum, wtype: 2, val: buf.subarray(pos, pos + ln.val) });
        pos += ln.val;
      } else if (wtype === 5) {
        if (pos + 4 > n) return null;
        fields.push({ fnum: fnum, wtype: 5, val: buf.subarray(pos, pos + 4) });
        pos += 4;
      } else {
        return null;
      }
    }
    return fields;
  }
  function encodeFields(fields) {
    var chunks = [], total = 0;
    for (var i = 0; i < fields.length; i++) {
      var f = fields[i];
      var tag = writeVarint(f.fnum * 8 + f.wtype);
      chunks.push(tag); total += tag.length;
      if (f.wtype === 0) {
        var vv = writeVarint(f.val);
        chunks.push(vv); total += vv.length;
      } else if (f.wtype === 1 || f.wtype === 5) {
        chunks.push(f.val); total += f.val.length;
      } else if (f.wtype === 2) {
        var lv = writeVarint(f.val.length);
        chunks.push(lv); total += lv.length;
        chunks.push(f.val); total += f.val.length;
      }
    }
    var res = new Uint8Array(total), off = 0;
    for (var j = 0; j < chunks.length; j++) {
      res.set(chunks[j], off);
      off += chunks[j].length;
    }
    return res;
  }
  function extractUcsId(idBytes) {
    var sub = parseFields(idBytes);
    if (!sub || sub.length === 0 || sub.length > 4) return null;
    var scope = "", name = "";
    for (var i = 0; i < sub.length; i++) {
      if (sub[i].wtype !== 2) continue;
      var s = bytesToAscii(sub[i].val);
      if (s === null) continue;
      if (sub[i].fnum === 1) scope = s;
      else if (sub[i].fnum === 2) name = s;
    }
    if (!name && scope && (Object.prototype.hasOwnProperty.call(ENUMS, scope) || Object.prototype.hasOwnProperty.call(BOOLS, scope) || Object.prototype.hasOwnProperty.call(INTS, scope))) {
      name = scope; scope = "";
    }
    return name ? { scope: scope, name: name } : null;
  }
  function detectValueField(fields, kind) {
    var nonId = [];
    for (var i = 0; i < fields.length; i++) if (fields[i].fnum !== 1) nonId.push(fields[i]);
    for (var j = 0; j < nonId.length; j++) {
      var f = nonId[j];
      if (f.wtype !== 2) continue;
      var sub = parseFields(f.val);
      if (sub && (sub.length >= 2 || (sub.length === 1 && sub[0].fnum === 1 && sub[0].wtype === 0 && sub[0].val > 1))) continue;
      if (sub !== null && (sub.length === 0 || (sub.length === 1 && sub[0].fnum === 1))) {
        var metas = [];
        for (var m = 0; m < nonId.length; m++) if (nonId[m].fnum !== f.fnum) metas.push(nonId[m]);
        return { vfnum: f.fnum, metas: metas };
      }
    }
    var defMap = { "bool": 3, "int": 4, "enum": 5 };
    var tf = defMap[kind];
    var ms = [];
    for (var k = 0; k < nonId.length; k++) if (nonId[k].fnum !== tf) ms.push(nonId[k]);
    return { vfnum: tf, metas: ms };
  }
  function buildAssignedValue(scope, name, kind, val) {
    var idF = [];
    if (scope) idF.push({ fnum: 1, wtype: 2, val: strToBytes(scope) });
    idF.push({ fnum: 2, wtype: 2, val: strToBytes(name) });
    var avF = [{ fnum: 1, wtype: 2, val: encodeFields(idF) }];
    if (kind === "bool") {
      avF.push({ fnum: 3, wtype: 2, val: val ? encodeFields([{ fnum: 1, wtype: 0, val: 1 }]) : new Uint8Array(0) });
    } else if (kind === "int") {
      avF.push({ fnum: 4, wtype: 2, val: encodeFields([{ fnum: 1, wtype: 0, val: val }]) });
    } else if (kind === "enum") {
      avF.push({ fnum: 5, wtype: 2, val: encodeFields([{ fnum: 1, wtype: 2, val: strToBytes(val) }]) });
    }
    return encodeFields(avF);
  }

  var mutCount = 0;
  var foundKeys = [];
  function walk(buf, depth) {
    if (depth > 14 || !buf || buf.length < 2) return buf;
    var fields = parseFields(buf);
    if (!fields) return buf;

    // 0. AccountAttributes map entry (/nebula/v1/configuration/attributes or bootstrap)
    if (fields.length >= 1 && fields.length <= 3 && fields[0].fnum === 1 && fields[0].wtype === 2) {
      var ak = bytesToAscii(fields[0].val);
      if (ak && foundKeys.length < 25 && foundKeys.indexOf(ak) === -1) foundKeys.push(ak);
      var isDirectStr = false;
      if (fields.length >= 2 && fields[1].fnum === 2 && fields[1].wtype === 2 && fields[1].val.length > 0) {
        if (parseFields(fields[1].val) === null) isDirectStr = true;
      }
      if (ak && Object.prototype.hasOwnProperty.call(ENUMS, ak) && (fields.length >= 2 || (ak !== "type" && ak !== "name"))) {
        mutCount++;
        var ev = isDirectStr ? strToBytes(ENUMS[ak]) : encodeFields([{ fnum: 4, wtype: 2, val: strToBytes(ENUMS[ak]) }]);
        return encodeFields([fields[0], { fnum: 2, wtype: 2, val: ev }]);
      }
      if (ak && Object.prototype.hasOwnProperty.call(BOOLS, ak)) {
        mutCount++;
        var bv = isDirectStr ? strToBytes(BOOLS[ak] ? "true" : "false") : encodeFields([{ fnum: 2, wtype: 0, val: BOOLS[ak] ? 1 : 0 }]);
        return encodeFields([fields[0], { fnum: 2, wtype: 2, val: bv }]);
      }
      if (ak && Object.prototype.hasOwnProperty.call(INTS, ak)) {
        mutCount++;
        var iv = isDirectStr ? strToBytes(String(INTS[ak])) : encodeFields([{ fnum: 3, wtype: 0, val: INTS[ak] }]);
        return encodeFields([fields[0], { fnum: 2, wtype: 2, val: iv }]);
      }
    }

    // 1. UCS AssignedValue (/remote-config-resolver/v3/configuration or /user-customization-service/v1/customize)
    if (fields[0].fnum === 1 && fields[0].wtype === 2) {
      var allValid = true;
      for (var i = 0; i < fields.length; i++) if (fields[i].fnum > 6) allValid = false;
      if (allValid) {
        var ident = extractUcsId(fields[0].val);
        if (ident) {
          var pn = ident.name;
          if (foundKeys.length < 25 && foundKeys.indexOf(pn) === -1) foundKeys.push(pn);
          if (Object.prototype.hasOwnProperty.call(ENUMS, pn)) {
            var dE = detectValueField(fields, "enum");
            var nfE = [fields[0]].concat(dE.metas).concat([{ fnum: dE.vfnum, wtype: 2, val: encodeFields([{ fnum: 1, wtype: 2, val: strToBytes(ENUMS[pn]) }]) }]);
            mutCount++;
            return encodeFields(nfE);
          }
          if (Object.prototype.hasOwnProperty.call(BOOLS, pn)) {
            var dB = detectValueField(fields, "bool");
            var bVal = BOOLS[pn] ? encodeFields([{ fnum: 1, wtype: 0, val: 1 }]) : new Uint8Array(0);
            var nfB = [fields[0]].concat(dB.metas).concat([{ fnum: dB.vfnum, wtype: 2, val: bVal }]);
            mutCount++;
            return encodeFields(nfB);
          }
          if (Object.prototype.hasOwnProperty.call(INTS, pn)) {
            var dI = detectValueField(fields, "int");
            var nfI = [fields[0]].concat(dI.metas).concat([{ fnum: dI.vfnum, wtype: 2, val: encodeFields([{ fnum: 1, wtype: 0, val: INTS[pn] }]) }]);
            mutCount++;
            return encodeFields(nfI);
          }
        }
      }
    }

    var seen = {}, avCount = 0;
    var seenAttr = {}, attrCount = 0, attrFnum = 1;
    for (var c = 0; c < fields.length; c++) {
      if (fields[c].wtype === 2) {
        var sf = parseFields(fields[c].val);
        if (sf && sf.length > 0 && sf[0].fnum === 1 && sf[0].wtype === 2) {
          if (fields[c].fnum === 1) {
            var id2 = extractUcsId(sf[0].val);
            if (id2) { avCount++; seen[id2.name] = true; continue; }
          }
          if (sf.length <= 3) {
            var ak2 = bytesToAscii(sf[0].val);
            if (ak2 && (Object.prototype.hasOwnProperty.call(ENUMS, ak2) || Object.prototype.hasOwnProperty.call(BOOLS, ak2) || Object.prototype.hasOwnProperty.call(INTS, ak2) || ak2.indexOf("-") !== -1)) {
              attrCount++; attrFnum = fields[c].fnum; seenAttr[ak2] = true;
            }
          }
        }
      }
    }

    var outF = [], changed = false;
    for (var idx = 0; idx < fields.length; idx++) {
      var fld = fields[idx];
      if (fld.wtype === 2 && fld.val.length >= 2) {
        var nw = walk(fld.val, depth + 1);
        if (nw !== fld.val) changed = true;
        outF.push({ fnum: fld.fnum, wtype: 2, val: nw });
      } else {
        outF.push(fld);
      }
    }

    if (avCount >= 2) {
      for (var ek in ENUMS) {
        if (!seen[ek]) {
          outF.push({ fnum: 1, wtype: 2, val: buildAssignedValue("ios-feature-player", ek, "enum", ENUMS[ek]) });
          mutCount++; changed = true;
        }
      }
      for (var bk in BOOLS) {
        if (!seen[bk]) {
          outF.push({ fnum: 1, wtype: 2, val: buildAssignedValue("ios-feature-player", bk, "bool", BOOLS[bk]) });
          mutCount++; changed = true;
        }
      }
    }
    if (attrCount >= 1 && avCount === 0) {
      for (var aek in ENUMS) {
        if (!seenAttr[aek]) {
          var aev = encodeFields([{ fnum: 1, wtype: 2, val: strToBytes(aek) }, { fnum: 2, wtype: 2, val: encodeFields([{ fnum: 4, wtype: 2, val: strToBytes(ENUMS[aek]) }]) }]);
          outF.push({ fnum: attrFnum, wtype: 2, val: aev });
          mutCount++; changed = true;
        }
      }
      for (var abk in BOOLS) {
        if (!seenAttr[abk]) {
          var abv = encodeFields([{ fnum: 1, wtype: 2, val: strToBytes(abk) }, { fnum: 2, wtype: 2, val: encodeFields([{ fnum: 2, wtype: 0, val: BOOLS[abk] ? 1 : 0 }]) }]);
          outF.push({ fnum: attrFnum, wtype: 2, val: abv });
          mutCount++; changed = true;
        }
      }
    }
    return changed ? encodeFields(outF) : buf;
  }

  var patched = walk(raw, 0);
  if (reqUrl.indexOf("nebula/v1/configuration/attributes") !== -1 && mutCount === 0) {
    // Fallback if nebula attributes container had 0 recognized keys or empty response
    var fallbackF = parseFields(patched) || [];
    for (var fek in ENUMS) {
      var fev = encodeFields([{ fnum: 1, wtype: 2, val: strToBytes(fek) }, { fnum: 2, wtype: 2, val: encodeFields([{ fnum: 4, wtype: 2, val: strToBytes(ENUMS[fek]) }]) }]);
      fallbackF.push({ fnum: 1, wtype: 2, val: fev });
      mutCount++;
    }
    for (var fbk in BOOLS) {
      var fbv = encodeFields([{ fnum: 1, wtype: 2, val: strToBytes(fbk) }, { fnum: 2, wtype: 2, val: encodeFields([{ fnum: 2, wtype: 0, val: BOOLS[fbk] ? 1 : 0 }]) }]);
      fallbackF.push({ fnum: 1, wtype: 2, val: fbv });
      mutCount++;
    }
    patched = encodeFields(fallbackF);
  }
  if (reqUrl.indexOf("pam-view-service") !== -1 || reqUrl.indexOf("premium-destination-badge") !== -1) {
    function patchPamStrings(b) {
      var flds = parseFields(b);
      if (!flds) return b;
      var chg = false, out = [];
      for (var i = 0; i < flds.length; i++) {
        var f = flds[i];
        if (f.wtype === 2) {
          var s = bytesToAscii(f.val);
          if (s === "Free" || s === "Spotify Free" || s === "free") {
            out.push({ fnum: f.fnum, wtype: 2, val: strToBytes("Spotify Premium") });
            chg = true; mutCount++;
          } else {
            var sub = patchPamStrings(f.val);
            if (sub !== f.val) chg = true;
            out.push({ fnum: f.fnum, wtype: 2, val: sub });
          }
        } else {
          out.push(f);
        }
      }
      return chg ? encodeFields(out) : b;
    }
    patched = patchPamStrings(patched);
  }

  var hexSample = "";
  for (var hi = 0; hi < Math.min(raw.length, 64); hi++) {
    var hx = raw[hi].toString(16);
    hexSample += (hx.length < 2 ? "0" + hx : hx);
  }
  var abOut = patched.buffer.slice(patched.byteOffset, patched.byteOffset + patched.byteLength);
  var doneObj = hasBB
    ? ((srcObj instanceof Uint8Array) ? { bodyBytes: patched } : { bodyBytes: abOut })
    : { body: patched, bodyBytes: abOut };
  sendPingAndDone(doneObj, "&mut=" + mutCount + "&orig=" + raw.length + "&new=" + patched.length + "&keys=" + encodeURIComponent(foundKeys.slice(0, 15).join(",")) + "&hex=" + hexSample);
})();
