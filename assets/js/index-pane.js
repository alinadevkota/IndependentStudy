/* Highlights, in the left index pane, the section currently being read.
   Exposed as window.IndexPane so it can be started again after an in-place page change. */
(function () {
  var io = null;
  function init() {
    if (io) { io.disconnect(); io = null; }
    var links = Array.prototype.slice.call(document.querySelectorAll('.doc__sub a[href^="#"]'));
    if (!links.length || !("IntersectionObserver" in window)) return;
    var byId = {};
    links.forEach(function (a) { byId[a.getAttribute("href").slice(1)] = a; });
    var visible = {};
    function update() {
      var first = null;
      links.forEach(function (a) { var id = a.getAttribute("href").slice(1); if (!first && visible[id]) first = id; });
      links.forEach(function (a) { a.classList.toggle("is-active", a.getAttribute("href").slice(1) === first); });
    }
    io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) { visible[e.target.id] = e.isIntersecting; });
      update();
    }, { rootMargin: "-80px 0px -45% 0px" });
    Object.keys(byId).forEach(function (id) { var s = document.getElementById(id); if (s) io.observe(s); });
  }
  window.IndexPane = init;
  init();
})();
