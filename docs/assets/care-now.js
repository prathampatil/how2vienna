// How2Vienna — "Open now near you" for the health page.
// Uses the current time in Vienna and, if the reader allows it, their location
// (computed in the browser only; nothing is sent anywhere).
(function () {
  var box = document.getElementById("care-now");
  if (!box) return;

  // Emergency departments are 24/7. EVA = first-care unit, hours as last published
  // (winter 2025/26); [weekday open, close, weekend open, close], null = no EVA listed.
  // Coordinates are approximate (main entrance area) and used only to sort by distance.
  var CLINICS = [
    { n: "Universitätsklinikum AKH Wien", a: "Währinger Gürtel 18–20, 1090", t: "+431404000", lat: 48.2200, lon: 16.3475, eva: [8, 22, 8, 22], kids: true },
    { n: "Klinik Donaustadt", a: "Langobardenstraße 122, 1220", t: "+431288020", lat: 48.2192, lon: 16.4642, eva: [9, 22, 9, 22], kids: true },
    { n: "Klinik Favoriten", a: "Kundratstraße 3, 1100", t: "+431601910", lat: 48.1750, lon: 16.3489, eva: [8, 20, 9, 20], kids: true },
    { n: "Klinik Floridsdorf", a: "Brünner Straße 68, 1210", t: "+431277000", lat: 48.2768, lon: 16.3990, eva: [8, 22, 8, 22], kids: false },
    { n: "Klinik Hietzing", a: "Wolkersbergenstraße 1, 1130", t: "+431801100", lat: 48.1679, lon: 16.2774, eva: null, kids: false },
    { n: "Klinik Landstraße", a: "Juchgasse 25, 1030", t: "+431711650", lat: 48.1961, lon: 16.3903, eva: [10, 22, 9, 20], kids: false },
    { n: "Klinik Ottakring", a: "Montleartstraße 37, 1160", t: "+431491500", lat: 48.2108, lon: 16.3068, eva: [13, 22, 11, 22], kids: true }
  ];

  // ---- time in Vienna
  function viennaNow() {
    var parts = new Intl.DateTimeFormat("en-GB", {
      timeZone: "Europe/Vienna", year: "numeric", month: "2-digit", day: "2-digit",
      hour: "2-digit", minute: "2-digit", weekday: "short", hourCycle: "h23"
    }).formatToParts(new Date());
    var o = {};
    parts.forEach(function (p) { o[p.type] = p.value; });
    var days = { Mon: 1, Tue: 2, Wed: 3, Thu: 4, Fri: 5, Sat: 6, Sun: 0 };
    return { y: +o.year, m: +o.month, d: +o.day, h: +o.hour, min: +o.minute, wd: days[o.weekday],
             label: o.weekday + " " + o.hour + ":" + o.minute };
  }

  // ---- Austrian public holidays
  function easter(y) {
    var a = y % 19, b = Math.floor(y / 100), c = y % 100, d = Math.floor(b / 4), e = b % 4,
        f = Math.floor((b + 8) / 25), g = Math.floor((b - f + 1) / 3), h = (19 * a + b - d - g + 15) % 30,
        i = Math.floor(c / 4), k = c % 4, l = (32 + 2 * e + 2 * i - h - k) % 7,
        m = Math.floor((a + 11 * h + 22 * l) / 451), mo = Math.floor((h + l - 7 * m + 114) / 31),
        da = ((h + l - 7 * m + 114) % 31) + 1;
    return Date.UTC(y, mo - 1, da);
  }
  function isHoliday(t) {
    var key = t.m + "-" + t.d;
    var fixed = ["1-1", "1-6", "5-1", "8-15", "10-26", "11-1", "12-8", "12-25", "12-26"];
    if (fixed.indexOf(key) >= 0) return true;
    var day = 86400000, e = easter(t.y), today = Date.UTC(t.y, t.m - 1, t.d);
    return [1, 39, 50, 60].some(function (off) { return today === e + off * day; });
  }

  function evaOpen(c, t, holiday) {
    if (!c.eva) return null;
    var weekend = t.wd === 0 || t.wd === 6 || holiday;
    var from = weekend ? c.eva[2] : c.eva[0], to = weekend ? c.eva[3] : c.eva[1];
    return t.h >= from && t.h < to;
  }

  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function pill(on, yes, no) { return '<span class="pill ' + (on ? "on" : "off") + '">' + (on ? yes : no) + "</span>"; }

  function statusHtml() {
    var t = viennaNow(), hol = isHoliday(t);
    var weekend = t.wd === 0 || t.wd === 6;
    var night = t.h >= 19 || t.h < 7;
    var onCall = hol || weekend || night || (t.wd === 5 && t.h >= 19) || (t.wd === 1 && t.h < 7);
    var surcharge = t.h >= 20 || t.h < 8 || ((t.wd === 0 || hol) && t.h >= 8 && t.h < 20);
    var practicesLikely = !weekend && !hol && t.h >= 8 && t.h < 18;
    var rows = [
      ["🚑", "Emergency departments (Notaufnahme)", pill(true, "Open 24 h", ""), "All city hospitals. Life-threatening: call <a href=\"tel:144\">144</a>."],
      ["☎️", "Health hotline 1450", pill(true, "Open 24 h", ""), "Nurses tell you where to go. <a href=\"tel:1450\">Call 1450</a>"],
      ["🩺", "Doctor on call 141", pill(onCall, "Available now", "Starts 19:00"), "Weekdays 19:00–7:00, Fri 19:00 to Mon 7:00, holidays all day. <a href=\"tel:141\">Call 141</a>"],
      ["🏥", "GP and specialist practices", pill(practicesLikely, "Many open now", "Most closed now"),
        practicesLikely ? "Check who is open on <a href=\"https://www.praxisplan.at/\" target=\"_blank\" rel=\"noopener\">Praxisplan</a> with the “open now” filter."
                        : "Try a first-care unit (EVA) below, or call 141 / 1450. <a href=\"https://www.praxisplan.at/\" target=\"_blank\" rel=\"noopener\">Praxisplan</a> shows any practice open now."],
      ["💊", "Pharmacies", pill(true, "Duty pharmacy open", ""),
        "Find the nearest open one in the <a href=\"https://www.apothekerkammer.at/apothekensuche\" target=\"_blank\" rel=\"noopener\">Apothekensuche</a> (tick “Nur geöffnete Apotheken”) or call <a href=\"tel:1455\">1455</a>." +
        (surcharge ? " A small night/holiday surcharge may apply now." : "")]
    ];
    var html = '<div class="cn-head"><strong>Right now in Vienna:</strong> ' + esc(t.label) + (hol ? " · public holiday" : "") + "</div>";
    html += '<ul class="cn-list">' + rows.map(function (r) {
      return '<li><span class="cn-i" aria-hidden="true">' + r[0] + '</span><span class="cn-b"><span class="cn-t">' + r[1] + " " + r[2] + '</span><span class="cn-s">' + r[3] + "</span></span></li>";
    }).join("") + "</ul>";
    return { html: html, t: t, hol: hol };
  }

  function dist(a, b, c, d) {
    var R = 6371, toR = Math.PI / 180, dLat = (c - a) * toR, dLon = (d - b) * toR;
    var x = Math.sin(dLat / 2) * Math.sin(dLat / 2) + Math.cos(a * toR) * Math.cos(c * toR) * Math.sin(dLon / 2) * Math.sin(dLon / 2);
    return 2 * R * Math.asin(Math.sqrt(x));
  }

  function clinicList(pos, t, hol, kidsOnly) {
    var list = CLINICS.filter(function (c) { return !kidsOnly || c.kids; }).map(function (c) {
      return { c: c, km: pos ? dist(pos.lat, pos.lon, c.lat, c.lon) : null };
    });
    if (pos) list.sort(function (a, b) { return a.km - b.km; });
    return '<ol class="cn-clinics">' + list.map(function (x) {
      var c = x.c, eva = evaOpen(c, t, hol);
      var dest = encodeURIComponent(c.n + ", " + c.a + " Wien");
      return '<li><div class="cn-ct"><strong>' + esc(c.n) + "</strong>" + (x.km != null ? ' <span class="cn-km">≈ ' + x.km.toFixed(1) + " km</span>" : "") + "</div>" +
        '<div class="cn-cs">' + esc(c.a) + "</div>" +
        '<div class="cn-tags">' + pill(true, "Emergency 24 h", "") +
        (eva === null ? "" : pill(eva, "EVA open (last published hours)", "EVA closed now")) +
        (c.kids ? '<span class="pill kid">Children’s emergency</span>' : "") + "</div>" +
        '<div class="cn-act"><a href="https://www.google.com/maps/dir/?api=1&amp;destination=' + dest + '" target="_blank" rel="noopener">Directions</a> · <a href="tel:' + c.t + '">Call</a></div></li>';
    }).join("") + "</ol>";
  }

  var pos = null, kidsOnly = false, msg = "";
  function render() {
    var s = statusHtml();
    box.innerHTML = s.html +
      '<div class="cn-near"><h3>Nearest emergency departments</h3>' +
      '<div class="cn-controls"><button type="button" class="cn-btn" id="cn-locate">' + (pos ? "Update my location" : "Sort by distance from me") + "</button>" +
      '<label class="cn-kids"><input type="checkbox" id="cn-kids"' + (kidsOnly ? " checked" : "") + "> Children only</label></div>" +
      (msg ? '<p class="cn-msg">' + esc(msg) + "</p>" : "") +
      clinicList(pos, s.t, s.hol, kidsOnly) +
      '<p class="cn-note">Distances are straight-line and approximate. EVA hours change — call 1450 or check the clinic’s website before you go. St. Anna Kinderspital (Kinderspitalgasse 6, 1090) is another option for children.</p></div>';
    document.getElementById("cn-locate").addEventListener("click", locate);
    document.getElementById("cn-kids").addEventListener("change", function (e) { kidsOnly = e.target.checked; render(); });
  }
  function locate() {
    if (!navigator.geolocation) { msg = "Your browser can’t share a location. The list is in alphabetical order."; render(); return; }
    msg = "Finding your location…"; render();
    navigator.geolocation.getCurrentPosition(function (p) {
      pos = { lat: p.coords.latitude, lon: p.coords.longitude };
      msg = dist(pos.lat, pos.lon, 48.2082, 16.3738) > 40 ? "You seem to be outside Vienna — distances may not be useful." : "";
      render();
    }, function () { msg = "Location not available. The list is in alphabetical order."; render(); },
    { enableHighAccuracy: false, timeout: 10000, maximumAge: 300000 });
  }
  render();
  setInterval(function () { if (!document.hidden) render(); }, 60000);
})();
