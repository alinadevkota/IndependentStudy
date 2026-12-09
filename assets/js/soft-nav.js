/* Moving between the pages of one study swaps the page content in place instead of reloading the
   whole site: the header bar stays put, and the new page's demos, equations and index are started.
   Anything unexpected falls back to an ordinary page load. */
(function () {
  if (window.__softNav || !window.history || !window.fetch || !window.DOMParser) return;
  window.__softNav = true;
  var me = document.currentScript, base = me && me.getAttribute("data-base");
  if (!base) return;
  var cache = {}, loaded = {}, busy = 0;
  var key = function (src) { return new URL(src, location.href).pathname; };
  Array.prototype.forEach.call(document.querySelectorAll("script[src]"), function (s) { loaded[key(s.src)] = true; });

  function inScope(u) {
    return u.origin === location.origin && u.pathname.indexOf(base) === 0 && u.pathname.slice(-1) === "/";
  }
  function get(path) {
    if (!cache[path]) cache[path] = fetch(path, { credentials: "same-origin" }).then(function (r) {
      if (!r.ok) throw new Error(r.status);
      return r.text();
    }).catch(function (e) { delete cache[path]; throw e; });
    return cache[path];
  }
  function script(src) {
    return new Promise(function (ok, fail) {
      var s = document.createElement("script"); s.src = src; s.onload = ok; s.onerror = fail; document.body.appendChild(s);
    });
  }
  function show(u, push) {
    var mine = ++busy;
    document.documentElement.classList.add("is-swapping");
    return get(u.pathname).then(function (html) {
      if (mine !== busy) return;
      var doc = new DOMParser().parseFromString(html, "text/html"), next = doc.getElementById("main"), main = document.getElementById("main");
      if (!next || !main) throw new Error("no main");
      if (window.Demos) window.Demos.teardown();
      var wanted = Array.prototype.map.call(next.querySelectorAll("script[src]"), function (s) { return s.getAttribute("src"); });
      main.innerHTML = next.innerHTML;
      document.title = doc.title;
      if (push) history.pushState({ soft: true }, "", u.pathname + u.hash);
      // start what the new page needs, in order: data first, then the demos
      var chain = Promise.resolve(), hadDemos = !!window.Demos;
      wanted.forEach(function (src) {
        var k = key(src);
        if (loaded[k]) return;
        chain = chain.then(function () { loaded[k] = true; return script(src); });
      });
      return chain.then(function () {
        if (hadDemos && window.Demos) window.Demos.boot();
        if (window.IndexPane) window.IndexPane();
        if (window.MathJax && window.MathJax.typesetPromise) {
          if (window.MathJax.typesetClear) window.MathJax.typesetClear();
          window.MathJax.typesetPromise([main]).catch(function () {});
        }
        if (push) {                                        // on Back/Forward the browser restores the position itself
          var target = u.hash && document.getElementById(decodeURIComponent(u.hash.slice(1)));
          if (target) target.scrollIntoView({ behavior: "instant" }); else window.scrollTo({ top: 0, behavior: "instant" });
        }
        document.documentElement.classList.remove("is-swapping");
      });
    }).catch(function () { location.assign(u.href); });
  }
  function linkOf(e) {
    var a = e.target && e.target.closest ? e.target.closest("a[href]") : null;
    if (!a || a.target || a.hasAttribute("download")) return null;
    var u = new URL(a.href, location.href);
    return inScope(u) ? u : null;
  }
  document.addEventListener("click", function (e) {
    if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    var u = linkOf(e);
    if (!u || !inScope(new URL(location.href))) return;
    if (u.pathname === location.pathname) return;          // same page: let the browser jump to the section
    e.preventDefault();
    show(u, true);
  });
  // fetch a page as soon as the pointer reaches its link, so the swap feels instant
  document.addEventListener("pointerover", function (e) {
    var u = linkOf(e);
    if (u && u.pathname !== location.pathname) get(u.pathname).catch(function () {});
  });
  window.addEventListener("popstate", function () {
    var u = new URL(location.href);
    if (inScope(u)) show(u, false); else location.reload();
  });
})();
