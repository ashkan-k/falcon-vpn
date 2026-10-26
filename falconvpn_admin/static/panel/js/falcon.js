/* Falcon Admin — micro interactions */
(function () {
  function animateCount(el) {
    var target = parseInt(el.getAttribute("data-count") || "0", 10);
    if (isNaN(target)) return;
    var duration = 700;
    var start = null;

    function step(ts) {
      if (!start) start = ts;
      var p = Math.min((ts - start) / duration, 1);
      var eased = 1 - Math.pow(1 - p, 3);
      el.textContent = Math.round(target * eased).toLocaleString("en-US");
      if (p < 1) requestAnimationFrame(step);
    }

    requestAnimationFrame(step);
  }

  function init() {
    document.querySelectorAll("[data-count]").forEach(animateCount);

    // Soft reveal for cards if IntersectionObserver exists
    if ("IntersectionObserver" in window) {
      var io = new IntersectionObserver(
        function (entries) {
          entries.forEach(function (entry) {
            if (entry.isIntersecting) {
              entry.target.classList.add("is-visible");
              io.unobserve(entry.target);
            }
          });
        },
        { threshold: 0.12 }
      );
      document.querySelectorAll(".fx-stat, .fx-action, .fx-sheet").forEach(function (el) {
        io.observe(el);
      });
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
