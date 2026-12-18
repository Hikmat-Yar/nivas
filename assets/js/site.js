/* NIVAS Lab — renders papers, metrics, awards, news and collaborators from assets/data/*.js */
(function () {
  "use strict";
  var D = window.NIVAS || {};
  var ME = ["hikmat yar", "h yar"];
  var LAB = ["muhammad haris yazdani", "mh yazdani", "muhammad sohail", "m sohail", "rana talal ahmad khan",
             "rta khan", "haroon umer abdullah", "hu abdullah", "yu bin cheon", "yb cheon"];
  var MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
    return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function norm(t) { return String(t || "").toLowerCase().replace(/[^a-z0-9]/g, ""); }
  function $(sel) { return document.querySelector(sel); }
  function $all(sel) { return Array.prototype.slice.call(document.querySelectorAll(sel)); }
  function fmtDate(d) {
    var m = /^(\d{4})(?:-(\d{1,2}))?/.exec(d || "");
    if (!m) return esc(d || "");
    return (m[2] ? MON[parseInt(m[2], 10) - 1] + " " : "") + m[1];
  }
  function abbrev(name) {
    var p = String(name).trim().split(/\s+/);
    if (p.length < 2) return name.toLowerCase();
    var last = p.pop();
    return (p.map(function (x) { return x[0]; }).join("") + " " + last).toLowerCase();
  }

  /* ---------------------------------------------------------------- papers */
  var CONF = ["conference", "proceedings", "symposium", "workshop", "congress", "phm korea",
              "next generation computing", "icngc", "smarttech", "dese", "etme"];
  var BOOK = ["book", "chapter", "crc press", "korean society of next generation computing"];
  function classify(v) {
    v = String(v || "").toLowerCase();
    if (BOOK.some(function (w) { return v.indexOf(w) > -1; })) return "book";
    if (CONF.some(function (w) { return v.indexOf(w) > -1; })) return "conference";
    return "journal";
  }

  function allPapers() {
    var hidden = ((D.settings || {}).hidden_titles || []).map(norm);
    var sch = (D.scholar || {}).articles || [];
    var byTitle = {};
    sch.forEach(function (a) { byTitle[norm(a.title)] = a; });
    var used = {};
    var list = (D.papers || []).map(function (p) {
      var q = Object.assign({}, p), s = byTitle[norm(p.title)];
      if (s) {
        used[norm(p.title)] = 1;
        q.cited_by = s.cited_by || 0;
        if (q.status === "Under review" && s.venue) { q.status = "Published"; q.venue = q.venue || s.venue; q.year = q.year || s.year; }
        if (!q.link) q.link = s.link;
      }
      return q;
    });
    sch.forEach(function (a) {
      if (used[norm(a.title)]) return;
      list.push({ kind: classify(a.venue), status: "Published", year: String(a.year || ""), authors: a.authors,
        title: a.title, venue: a.venue, details: "", location: "", link: a.link, impact_factor: "", quartile: "",
        indexing: "", award: "", cited_by: a.cited_by || 0, source: "scholar" });
    });
    return list.filter(function (p) { return hidden.indexOf(norm(p.title)) < 0; });
  }

  function fmtAuthors(a) {
    return String(a || "").split(",").map(function (n) {
      n = n.trim(); var l = n.toLowerCase();
      if (ME.indexOf(l) > -1) return '<span class="me">' + esc(n) + "</span>";
      if (LAB.indexOf(l) > -1) return '<span class="lab">' + esc(n) + "</span>";
      return esc(n);
    }).filter(Boolean).join(", ");
  }

  function paperLi(p) {
    var title = p.link ? '<a class="title" href="' + esc(p.link) + '" target="_blank" rel="noopener">' + esc(p.title) + "</a>"
                       : '<span class="title">' + esc(p.title) + "</span>";
    var bits = [];
    if (p.venue) bits.push((p.status === "Under review" ? "submitted to " : "") + '<span class="venue">' + esc(p.venue) + "</span>");
    if (p.details) bits.push(esc(p.details));
    if (p.location) bits.push(esc(p.location));
    if (p.year) bits.push(esc(p.year));
    var b = "";
    if (p.status === "Accepted") b += '<span class="badge first">Accepted</span>';
    if (p.impact_factor) b += '<span class="badge">IF ' + esc(p.impact_factor) + "</span>";
    if (p.quartile) b += '<span class="badge' + (p.quartile === "Q1" ? " q1" : "") + '">' + esc(p.quartile) + "</span>";
    if (p.indexing) b += '<span class="badge">' + esc(p.indexing) + "</span>";
    var first = String(p.authors || "").split(",")[0].trim().toLowerCase();
    if (ME.indexOf(first) > -1) b += '<span class="badge first">First author</span>';
    if (p.award) b += '<span class="badge first">' + esc(p.award) + "</span>";
    if (p.cited_by) b += '<span class="badge">Cited by ' + p.cited_by + "</span>";
    var s = [p.authors, p.title, p.venue, p.year, p.location].join(" ").toLowerCase();
    var kind = p.status === "Under review" ? "review" : p.kind;
    return '<li data-kind="' + kind + '" data-s="' + esc(s) + '">' + fmtAuthors(p.authors) + ", “" + title + ",” " +
      bits.join(", ") + "." + (b ? '<div class="badges">' + b + "</div>" : "") + "</li>";
  }

  function byYearDesc(a, b) { return (parseInt(b.year, 10) || 0) - (parseInt(a.year, 10) || 0); }

  function renderPublications(papers) {
    var box = $("#pub-list"); if (!box) return;
    var groups = [["journal", "Journal Articles"], ["conference", "Conference Papers"],
                  ["book", "Book Chapters &amp; Local Journals"], ["review", "Under Review"]];
    var html = "";
    groups.forEach(function (g) {
      var items = papers.filter(function (p) {
        return g[0] === "review" ? p.status === "Under review" : p.status !== "Under review" && p.kind === g[0];
      });
      if (!items.length) return;
      items = items.slice().sort(byYearDesc);
      html += '<div class="kind" data-kind="' + g[0] + '"><h2 class="block">' + g[1] + "</h2>";
      if (g[0] === "review") {
        html += '<ol class="pubs">' + items.map(paperLi).join("") + "</ol>";
      } else {
        var years = [];
        items.forEach(function (p) { if (years.indexOf(p.year) < 0) years.push(p.year); });
        years.forEach(function (y) {
          html += '<div class="year-block"><h3 class="pub-year">' + esc(y || "Undated") + '</h3><ol class="pubs">' +
            items.filter(function (p) { return p.year === y; }).map(paperLi).join("") + "</ol></div>";
        });
      }
      html += "</div>";
    });
    box.innerHTML = html;

    var q = $("#q"), f = "all";
    function run() {
      var s = (q.value || "").trim().toLowerCase(), any = false;
      $all("#pub-list .kind").forEach(function (k) {
        var show = f === "all" || f === k.dataset.kind, cnt = 0;
        k.querySelectorAll("li").forEach(function (li) {
          var ok = show && (!s || li.dataset.s.indexOf(s) > -1);
          li.style.display = ok ? "" : "none"; if (ok) cnt++;
        });
        k.querySelectorAll(".year-block").forEach(function (b) {
          b.style.display = [].some.call(b.querySelectorAll("li"), function (li) { return li.style.display !== "none"; }) ? "" : "none";
        });
        k.style.display = cnt ? "" : "none"; if (cnt) any = true;
      });
      $("#empty").style.display = any ? "none" : "block";
    }
    q.addEventListener("input", run);
    $all(".filter[data-f]").forEach(function (b) {
      b.addEventListener("click", function () {
        $all(".filter[data-f]").forEach(function (x) { x.classList.remove("on"); });
        b.classList.add("on"); f = b.dataset.f; run();
      });
    });
  }

  function renderRecent(papers) {
    var ol = $("#recent-pubs"); if (!ol) return;
    var pub = papers.filter(function (p) { return p.status !== "Under review"; }).sort(byYearDesc);
    ol.innerHTML = pub.slice(0, 5).map(paperLi).join("");
  }

  /* ---------------------------------------------------------------- metrics */
  function renderMetrics(papers) {
    var s = D.scholar || {}, pub = papers.filter(function (p) { return p.status !== "Under review"; });
    var m = {
      citations: s.citations != null ? Number(s.citations).toLocaleString("en-US") + (s.updated ? "" : "+") : null,
      h_index: s.h_index, i10_index: s.i10_index,
      n_journal: pub.filter(function (p) { return p.kind === "journal"; }).length,
      n_conference: pub.filter(function (p) { return p.kind === "conference"; }).length,
      n_book: pub.filter(function (p) { return p.kind === "book"; }).length,
      updated: s.updated || "", updated_label: s.updated ? " (updated " + s.updated + ")" : ""
    };
    $all("[data-scholar]").forEach(function (el) {
      var v = m[el.getAttribute("data-scholar")];
      if (v !== null && v !== undefined && v !== "") el.textContent = v;
      else if (el.getAttribute("data-scholar") === "i10_index") el.textContent = "—";
    });
  }

  /* ---------------------------------------------------------------- news */
  var TAG = { award: "Award", member: "Member", paper: "Publication", news: "News", talk: "Talk", project: "Project" };
  function newsLi(n) {
    var body = n.html != null ? n.html : esc(n.text);
    if (n.link) body += ' <a href="' + esc(n.link) + '" target="_blank" rel="noopener">More →</a>';
    var t = TAG[n.type] ? n.type : "news";
    return '<li><span class="news-date">' + esc(String(n.date || "").replace("-", ".")) + '</span><span><span class="tag ' + t + '">' +
      TAG[t] + "</span>" + body + "</span></li>";
  }
  function renderNews() {
    var items = (D.news || []).slice().sort(function (a, b) { return String(b.date).localeCompare(String(a.date)); });
    var all = $("#news-all"); if (all) all.innerHTML = items.map(newsLi).join("");
    var home = $("#news-home"); if (home) home.innerHTML = items.slice(0, 6).map(newsLi).join("");
  }

  /* ---------------------------------------------------------------- awards */
  function awardItem(a) {
    var title = a.link ? '<a href="' + esc(a.link) + '" target="_blank" rel="noopener">' + esc(a.title) + "</a>" : esc(a.title);
    var rec = a.recipient && a.recipient !== "Prof. Hikmat Yar" && a.recipient !== "Participant" ? " · " + esc(a.recipient) : "";
    return '<li><div class="when">' + fmtDate(a.date) + '</div><div class="what"><span class="tag ' +
      (a.category === "Award" ? "award" : "") + '">' + esc(a.category) + "</span><b>" + title + "</b>" +
      (a.org ? ", " + esc(a.org) : "") + rec + (a.description ? "<small>" + esc(a.description) + "</small>" : "") + "</div></li>";
  }
  function renderAwards() {
    var all = (D.awards || []).slice().sort(function (a, b) { return String(b.date).localeCompare(String(a.date)); });
    var prof = $("#awards-timeline");
    if (prof) {
      var main = all.filter(function (a) { return ["Award", "Honor", "Scholarship", "Invited talk"].indexOf(a.category) > -1; });
      prof.innerHTML = '<ul class="timeline">' + main.map(awardItem).join("") + "</ul>";
    }
    var box = $("#awards-list"); if (!box) return;
    var cats = [];
    all.forEach(function (a) { if (cats.indexOf(a.category) < 0) cats.push(a.category); });
    var fb = $("#award-filters");
    fb.innerHTML = '<button class="filter on" data-c="all">All</button>' +
      cats.map(function (c) { return '<button class="filter" data-c="' + esc(c) + '">' + esc(c) + "</button>"; }).join("");
    function draw(c) {
      var items = all.filter(function (a) { return c === "all" || a.category === c; });
      var years = [];
      items.forEach(function (a) { var y = String(a.date).slice(0, 4); if (years.indexOf(y) < 0) years.push(y); });
      box.innerHTML = years.map(function (y) {
        return '<h3 class="pub-year">' + esc(y) + '</h3><ul class="timeline">' +
          items.filter(function (a) { return String(a.date).slice(0, 4) === y; }).map(awardItem).join("") + "</ul>";
      }).join("") || '<p class="empty" style="display:block">Nothing here yet.</p>';
    }
    fb.querySelectorAll("button").forEach(function (b) {
      b.addEventListener("click", function () {
        fb.querySelectorAll("button").forEach(function (x) { x.classList.remove("on"); });
        b.classList.add("on"); draw(b.dataset.c);
      });
    });
    draw("all");
  }

  /* ---------------------------------------------------------------- collaborators */
  var CENTROID = { "south korea": [36.5, 127.9], korea: [36.5, 127.9], pakistan: [30.4, 69.3], "saudi arabia": [23.9, 45.1],
    "united kingdom": [54.0, -2.5], uk: [54.0, -2.5], france: [46.6, 2.4], norway: [61.0, 9.0], sweden: [62.0, 15.0],
    china: [35.9, 104.2], india: [22.0, 79.0], japan: [36.2, 138.3], "united states": [39.8, -98.6], usa: [39.8, -98.6],
    germany: [51.2, 10.4], italy: [42.8, 12.6], spain: [40.4, -3.7], canada: [56.1, -106.3], australia: [-25.3, 133.8],
    "united arab emirates": [24.0, 54.0], uae: [24.0, 54.0], qatar: [25.3, 51.2], egypt: [26.8, 30.8], turkey: [39.0, 35.2],
    malaysia: [4.2, 102.0], vietnam: [14.1, 108.3], "viet nam": [14.1, 108.3], netherlands: [52.1, 5.3], finland: [61.9, 25.7],
    denmark: [56.3, 9.5], switzerland: [46.8, 8.2], austria: [47.5, 14.6], belgium: [50.5, 4.5], portugal: [39.4, -8.2],
    brazil: [-14.2, -51.9], singapore: [1.35, 103.8], "hong kong": [22.3, 114.2], taiwan: [23.7, 121.0], indonesia: [-0.8, 113.9],
    iran: [32.4, 53.7], iraq: [33.2, 43.7], jordan: [30.6, 36.2], oman: [21.5, 55.9], kuwait: [29.3, 47.5], bahrain: [26.0, 50.6],
    tunisia: [33.9, 9.5], morocco: [31.8, -7.1], algeria: [28.0, 1.7], nigeria: [9.1, 8.7], "south africa": [-30.6, 22.9],
    bangladesh: [23.7, 90.4], "sri lanka": [7.9, 80.8], nepal: [28.4, 84.1], afghanistan: [33.9, 67.7], kazakhstan: [48.0, 66.9],
    russia: [61.5, 105.3], poland: [51.9, 19.1], ireland: [53.4, -8.2], greece: [39.1, 21.8], "new zealand": [-40.9, 174.9],
    mexico: [23.6, -102.6], "czech republic": [49.8, 15.5], hungary: [47.2, 19.5], romania: [45.9, 24.97], kosovo: [42.6, 20.9] };

  function jointPapers(c, papers) {
    var full = c.name.toLowerCase(), ab = abbrev(c.name);
    return papers.filter(function (p) {
      return String(p.authors || "").split(",").some(function (n) {
        n = n.trim().toLowerCase(); return n === full || n === ab;
      });
    });
  }

  function renderCollaborators(papers) {
    var list = $("#collab-list"); if (!list) return;
    var cs = (D.collaborators || []).map(function (c) {
      var j = jointPapers(c, papers);
      var yrs = j.map(function (p) { return parseInt(p.year, 10); }).filter(Boolean);
      return Object.assign({}, c, { joint: j, since: c.since || (yrs.length ? Math.min.apply(null, yrs) : "") });
    });
    var insts = {}, countries = {};
    cs.forEach(function (c) { insts[c.institution] = 1; countries[c.country] = 1; });
    var totalJoint = {};
    cs.forEach(function (c) { c.joint.forEach(function (p) { totalJoint[norm(p.title)] = 1; }); });
    $("#collab-stats").innerHTML =
      '<div class="stat"><b>' + cs.length + "</b><span>Collaborators</span></div>" +
      '<div class="stat"><b>' + Object.keys(insts).length + "</b><span>Institutes</span></div>" +
      '<div class="stat"><b>' + Object.keys(countries).length + "</b><span>Countries</span></div>" +
      '<div class="stat"><b>' + Object.keys(totalJoint).length + "</b><span>Joint publications</span></div>";

    // map
    if (window.L && $("#collab-map")) {
      var map = L.map("collab-map", { scrollWheelZoom: false, worldCopyJump: true }).setView([30, 60], 2);
      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 12, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors' }).addTo(map);
      var groups = {};
      cs.forEach(function (c) {
        var ll = (c.lat && c.lng) ? [Number(c.lat), Number(c.lng)] : CENTROID[String(c.country).toLowerCase()];
        if (!ll) return;
        var k = c.institution + "|" + ll.join(",");
        (groups[k] = groups[k] || { ll: ll, inst: c.institution, city: c.city, country: c.country, people: [] }).people.push(c);
      });
      var home = L.circleMarker([37.5582, 127.0002], { radius: 9, color: "#e0701f", fillColor: "#e0701f", fillOpacity: 0.9 })
        .addTo(map).bindPopup("<b>NIVAS Lab</b><br>Dongguk University, Seoul");
      var bounds = [home.getLatLng()];
      Object.keys(groups).forEach(function (k) {
        var g = groups[k];
        L.polyline([[37.5582, 127.0002], g.ll], { color: "#14213d", weight: 1, opacity: 0.25 }).addTo(map);
        L.circleMarker(g.ll, { radius: 5 + Math.min(g.people.length, 6), color: "#14213d", fillColor: "#1f3160", fillOpacity: 0.8 })
          .addTo(map).bindPopup("<b>" + esc(g.inst) + "</b><br>" + esc([g.city, g.country].filter(Boolean).join(", ")) + "<br>" +
            g.people.map(function (p) { return esc(p.name); }).join("<br>"));
        bounds.push(g.ll);
      });
      if (bounds.length > 1) map.fitBounds(bounds, { padding: [30, 30] });
      home.bringToFront();
    }

    // filters + cards
    var fbox = $("#collab-filters"), active = "all";
    var cl = Object.keys(countries).sort(function (a, b) { return /korea/i.test(a) ? -1 : /korea/i.test(b) ? 1 : a.localeCompare(b); });
    fbox.insertAdjacentHTML("beforeend", '<button class="filter on" data-c="all">All countries</button>' +
      cl.map(function (c) { return '<button class="filter" data-c="' + esc(c) + '">' + esc(c) + "</button>"; }).join(""));

    function card(c) {
      var meta = [c.position, c.department].filter(Boolean).map(esc).join(" · ");
      var where = [c.city, c.country].filter(Boolean).map(esc).join(", ");
      var name = c.link ? '<a href="' + esc(c.link) + '" target="_blank" rel="noopener">' + esc(c.name) + "</a>" : esc(c.name);
      var jp = c.joint.length ? "<details><summary>" + c.joint.length + " joint publication" + (c.joint.length > 1 ? "s" : "") +
        (c.since ? " · since " + c.since : "") + '</summary><ol class="pubs small">' +
        c.joint.slice().sort(byYearDesc).map(paperLi).join("") + "</ol></details>" : "";
      return '<div class="collab-card"><h3>' + name + "</h3>" + (meta ? '<div class="cmeta">' + meta + "</div>" : "") +
        (where ? '<div class="cwhere">' + where + "</div>" : "") +
        (c.area ? '<div class="carea">' + esc(c.area) + "</div>" : "") + jp + "</div>";
    }
    function draw() {
      var s = ($("#cq").value || "").trim().toLowerCase();
      var items = cs.filter(function (c) {
        return (active === "all" || c.country === active) &&
          (!s || [c.name, c.institution, c.country, c.city, c.area, c.department].join(" ").toLowerCase().indexOf(s) > -1);
      });
      var byInst = {};
      items.forEach(function (c) { (byInst[c.institution] = byInst[c.institution] || []).push(c); });
      var keys = Object.keys(byInst).sort(function (a, b) {
        var ca = byInst[a][0].country, cb = byInst[b][0].country, ka = /korea/i.test(ca), kb = /korea/i.test(cb);
        if (ka !== kb) return ka ? -1 : 1;
        return ca === cb ? byInst[b].length - byInst[a].length : ca.localeCompare(cb);
      });
      list.innerHTML = keys.map(function (k) {
        var c0 = byInst[k][0];
        return '<div class="inst-group"><h2 class="block">' + esc(k) + ' <small class="inst-country">' +
          esc([c0.city, c0.country].filter(Boolean).join(", ")) + '</small></h2><div class="grid grid-3">' +
          byInst[k].sort(function (a, b) { return b.joint.length - a.joint.length; }).map(card).join("") + "</div></div>";
      }).join("") || '<p class="empty" style="display:block">No collaborators match your search.</p>';
    }
    $("#cq").addEventListener("input", draw);
    fbox.querySelectorAll("button").forEach(function (b) {
      b.addEventListener("click", function () {
        fbox.querySelectorAll("button").forEach(function (x) { x.classList.remove("on"); });
        b.classList.add("on"); active = b.dataset.c; draw();
      });
    });
    draw();
  }


  /* ---------------------------------------------------------------- gallery */
  function renderGallery() {
    var box = $("#gallery-list"); if (!box) return;
    var albums = (D.gallery || []).slice().sort(function (a, b) { return String(b.date).localeCompare(String(a.date)); });
    if (!albums.length) return;
    var cats = [];
    albums.forEach(function (a) { if (cats.indexOf(a.category) < 0) cats.push(a.category); });
    var fb = $("#gallery-filters");
    fb.innerHTML = '<button class="filter on" data-c="all">All</button>' +
      cats.map(function (c) { return '<button class="filter" data-c="' + esc(c) + '">' + esc(c) + "</button>"; }).join("");
    var flat = [];
    function draw(c) {
      flat = [];
      box.innerHTML = albums.filter(function (a) { return c === "all" || a.category === c; }).map(function (a) {
        var meta = [fmtDate(a.date), esc(a.location || "")].filter(Boolean).join(" · ");
        return '<div class="album"><div class="album-head"><span class="tag">' + esc(a.category) + "</span><h3>" + esc(a.title) +
          '</h3><div class="album-meta">' + meta + "</div>" + (a.description ? "<p>" + esc(a.description) + "</p>" : "") +
          '</div><div class="photo-grid">' + (a.photos || []).map(function (ph) {
            var i = flat.push({ src: ph.src, cap: a.title + (a.location ? " — " + a.location : "") + ", " + fmtDate(a.date) }) - 1;
            return '<button class="photo" data-i="' + i + '"><img src="' + esc(ph.thumb || ph.src) + '" alt="' + esc(a.title) + '" loading="lazy"></button>';
          }).join("") + "</div></div>";
      }).join("");
      box.querySelectorAll(".photo").forEach(function (b) { b.addEventListener("click", function () { open(+b.dataset.i); }); });
    }
    var lb = $("#lightbox"), img = lb.querySelector("img"), cap = lb.querySelector("figcaption"), cur = 0;
    function open(i) { cur = (i + flat.length) % flat.length; img.src = flat[cur].src; cap.textContent = flat[cur].cap; lb.hidden = false; }
    lb.querySelector(".lb-close").onclick = function () { lb.hidden = true; };
    lb.querySelector(".lb-prev").onclick = function () { open(cur - 1); };
    lb.querySelector(".lb-next").onclick = function () { open(cur + 1); };
    lb.addEventListener("click", function (e) { if (e.target === lb) lb.hidden = true; });
    document.addEventListener("keydown", function (e) {
      if (lb.hidden) return;
      if (e.key === "Escape") lb.hidden = true; else if (e.key === "ArrowLeft") open(cur - 1); else if (e.key === "ArrowRight") open(cur + 1);
    });
    fb.querySelectorAll("button").forEach(function (b) {
      b.addEventListener("click", function () {
        fb.querySelectorAll("button").forEach(function (x) { x.classList.remove("on"); });
        b.classList.add("on"); draw(b.dataset.c);
      });
    });
    draw("all");
  }

  function init() {
    var papers = allPapers();
    renderMetrics(papers);
    renderPublications(papers);
    renderRecent(papers);
    renderNews();
    renderAwards();
    renderCollaborators(papers);
    renderGallery();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
