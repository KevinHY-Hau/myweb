/* nav.js: puts Previous / Home / Games / Next buttons at the top of every chapter page, and a "pay" button in the footer.
   Put this file in the site root (next to index.html) and add ONE line before </body> in each chapter:
       <script src="../../nav.js"></script>      (chapters live in games/chapNN/, so two levels up)
   To change a label, icon or link, edit the three lines marked EDIT HERE; every chapter updates at once. */
(function () {
  if (window.__navDone) return; window.__navDone = true;
  // Where the site root is, worked out from where THIS file was loaded. So every link below works from any folder depth, on the web and from a local file.
  var ROOT = (document.currentScript && document.currentScript.src) ? document.currentScript.src.replace(/nav\.js([?#].*)?$/, "") : "/";
  // No accidental text selection / double-tap zoom when tapping fast on a phone (typing fields stay selectable).
  try {
    var st = document.createElement("style");
    st.textContent = "html,body{-webkit-user-select:none;user-select:none;-webkit-touch-callout:none;-webkit-tap-highlight-color:transparent;touch-action:manipulation}" +
      "input,textarea,select,[contenteditable=true],.selectable{-webkit-user-select:text;user-select:text}";
    document.head.appendChild(st);
    document.addEventListener("dblclick", function (e) {
      var t = e.target; if (t && /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName)) return;
      var sel = window.getSelection && window.getSelection(); if (sel) sel.removeAllRanges();
    });
  } catch (e) {}
  var BUTTONS = [                                              // EDIT HERE
    { text: "🏠 Home",  href: ROOT + "index.html" },
    { text: "🎮 Games", href: ROOT + "games/index.html" }
  ];
  var PAY = { text: "∫ KevHau d(coffee) = formula", href: "https://www.paypal.me/KevHauR" };   // EDIT HERE (footer button)
  function addPay() {
    var footer = document.querySelector("footer");
    if (!footer || footer.querySelector('a[href*="paypal.me/KevHauR"]')) return;
    var row = document.createElement("div");
    row.style.cssText = "display:flex;justify-content:center;margin:.8rem 0";
    var a = document.createElement("a");
    a.className = "btn primary"; a.href = PAY.href; a.textContent = PAY.text;
    a.target = "_blank"; a.rel = "noopener noreferrer";
    a.style.textDecoration = "none";
    a.addEventListener("keydown", function (e) { e.stopPropagation(); }, true);
    row.appendChild(a);
    var firstP = footer.querySelector("p");
    if (firstP && firstP.parentNode === footer) footer.insertBefore(row, firstP.nextSibling); else footer.appendChild(row);
  }
  var TOTAL = 72;                                              // EDIT HERE: how many chapters (also read from games/index.html when the page is on a web server)
  function chapterNo() { var m = location.pathname.match(/chap(?:ter)?[-_ ]?(\d+)/i); return m ? +m[1] : 0; }
  function addPrevNext(tools) {
    var n = chapterNo(); if (!n) return;
    var prev = document.createElement("a"), next = document.createElement("a");
    [prev, next].forEach(function (a) { a.className = "btn"; a.style.textDecoration = "none"; a.addEventListener("keydown", function (e) { e.stopPropagation(); }, true); });
    function set(total) {
      var p = n <= 1 ? total : n - 1, q = n >= total ? 1 : n + 1;            // wrap round: 1 goes back to the last, the last goes on to 1
      prev.href = ROOT + "games/chap" + p + "/index.html"; prev.textContent = "◀"; prev.setAttribute("aria-label", "Previous game (chapter " + p + ")"); prev.title = "Previous game (chapter " + p + ")";
      next.href = ROOT + "games/chap" + q + "/index.html"; next.textContent = "▶"; next.setAttribute("aria-label", "Next game (chapter " + q + ")"); next.title = "Next game (chapter " + q + ")";
    }
    set(Math.max(TOTAL, n));
    tools.insertBefore(prev, tools.children[1]);                              // after Home
    var anchor = tools.querySelector("#themeBtn");                           // right end: just before the theme button
    tools.insertBefore(next, anchor || null);
    if (/^https?:$/.test(location.protocol) && window.fetch) {
      fetch(ROOT + "games/index.html").then(function (r) { return r.ok ? r.text() : ""; }).then(function (t) {
        var c = (t.match(/class="card"/g) || []).length; if (c > 0) set(Math.max(c, n));
      }).catch(function () {});
    }
  }
  function add() {
    addPay();
    var header = document.querySelector("header");
    if (!header) return;
    var tools = header.querySelector(".tools");
    if (!tools) { tools = document.createElement("div"); tools.className = "tools"; header.appendChild(tools); }
    tools.style.cssText += ";display:flex;gap:.5rem;justify-content:center;flex-wrap:wrap;margin-top:.8rem";
    var first = tools.firstChild;
    BUTTONS.forEach(function (b) {
      var a = document.createElement("a");
      a.className = "btn"; a.href = b.href; a.textContent = b.text;
      a.style.textDecoration = "none";                         // style.css underlines links on hover
      a.addEventListener("keydown", function (e) { e.stopPropagation(); }, true);
      tools.insertBefore(a, first);
    });
    addPrevNext(tools);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", add); else add();
})();
