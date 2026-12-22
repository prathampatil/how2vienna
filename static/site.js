// How2Vienna — menu drawer and search
(function () {
  // Mobile guide drawer. On the home page there is no drawer, so the button jumps to the guides.
  var btn = document.querySelector(".menu-btn");
  var drawer = document.getElementById("drawer");
  if (btn) {
    btn.addEventListener("click", function () {
      if (!drawer) { location.href = "index.html#residence-paperwork"; return; }
      var open = drawer.classList.toggle("open");
      btn.setAttribute("aria-expanded", open ? "true" : "false");
      btn.textContent = open ? "Close" : "Guides";
    });
  }

  // Search (home page).
  var input = document.getElementById("q");
  var box = document.getElementById("results");
  var data = window.H2V_INDEX || [];
  if (!input || !box) return;

  function esc(s) {
    return s.replace(/[&<>"]/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c];
    });
  }
  function norm(s) {
    return s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
  }
  data.forEach(function (d) { d._t = norm(d.t); d._s = norm(d.s); d._x = norm(d.x); });

  function snippet(d, terms) {
    var i = d._x.indexOf(terms[0]);
    if (i < 0) return esc(d.s);
    var start = Math.max(0, i - 50);
    var text = (start ? "…" : "") + d.x.slice(start, i + 110) + "…";
    var out = esc(text);
    terms.forEach(function (t) {
      if (t.length < 2) return;
      out = out.replace(new RegExp("(" + t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + ")", "ig"), "<mark>$1</mark>");
    });
    return out;
  }

  var active = -1;
  function run() {
    var q = norm(input.value.trim());
    active = -1;
    if (q.length < 2) { box.hidden = true; return; }
    var terms = q.split(/\s+/).filter(Boolean);
    var hits = [];
    data.forEach(function (d) {
      var score = 0, ok = true;
      terms.forEach(function (t) {
        var s = 0;
        if (d._t.indexOf(t) >= 0) s += 10;
        if (d._s.indexOf(t) >= 0) s += 4;
        var n = d._x.split(t).length - 1;
        s += Math.min(n, 8);
        if (!s) ok = false;
        score += s;
      });
      if (ok) hits.push({ d: d, score: score });
    });
    hits.sort(function (a, b) { return b.score - a.score; });
    if (!hits.length) {
      box.innerHTML = '<div class="empty">Nothing found yet — tell us what you were looking for below.</div>';
    } else {
      box.innerHTML = hits.slice(0, 8).map(function (h) {
        return '<a href="' + h.d.u + '"><span class="r-i">' + h.d.i + '</span><span><span class="r-t">' +
          esc(h.d.t) + '</span><span class="r-s">' + snippet(h.d, terms) + "</span></span></a>";
      }).join("");
    }
    box.hidden = false;
  }
  input.addEventListener("input", run);
  input.addEventListener("keydown", function (e) {
    var links = box.querySelectorAll("a");
    if (!links.length) return;
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      active = (active + (e.key === "ArrowDown" ? 1 : -1) + links.length) % links.length;
      links.forEach(function (l, i) { l.classList.toggle("on", i === active); });
    } else if (e.key === "Enter") {
      location.href = links[Math.max(active, 0)].getAttribute("href");
    } else if (e.key === "Escape") {
      box.hidden = true;
    }
  });
  document.addEventListener("click", function (e) {
    if (!e.target.closest(".search")) box.hidden = true;
  });
})();

// "Did you know?" on the home page: one random fact at a time.
(function () {
  var facts = window.H2V_FACTS || [];
  var box = document.getElementById("dyk-fact");
  var btn = document.getElementById("dyk-next");
  if (!box || !btn || facts.length < 2) return;
  var last = -1;
  function esc(s) { return s.replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function show() {
    var i;
    do { i = Math.floor(Math.random() * facts.length); } while (i === last);
    last = i;
    var f = facts[i];
    box.innerHTML = '<p class="dyk-title"><span aria-hidden="true">' + f.i + "</span> " + esc(f.t) + "</p>" +
      '<div class="dyk-text">' + f.h + '</div><a class="dyk-more" href="' + f.u + '">Read more</a>';
  }
  btn.hidden = false;
  btn.addEventListener("click", show);
  show();
})();
