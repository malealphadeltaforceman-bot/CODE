(function () {
  var toggle = document.querySelector("[data-nav-toggle]");
  var nav = document.querySelector("[data-nav]");
  if (toggle && nav) {
    toggle.addEventListener("click", function () {
      var open = nav.classList.toggle("is-open");
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
      toggle.textContent = open ? "Close" : "Menu";
    });
  }

  var lampButton = document.querySelector("[data-lamp-toggle]");
  var lamp = document.querySelector("[data-lamp]");
  var lampStatus = document.querySelector("[data-lamp-status]");
  if (lampButton && lamp) {
    lampButton.addEventListener("click", function () {
      var lit = lamp.classList.toggle("is-lit");
      lampButton.setAttribute("aria-pressed", lit ? "true" : "false");
      lampButton.textContent = lit ? "Open the circle" : "Close the circle";
      if (lampStatus) {
        lampStatus.textContent = lit
          ? "The circle is closed. The lamp is a sign, not a spectacle."
          : "The lamp is dark until the circle closes.";
      }
    });
  }

  function arm(selector) {
    var nodes = document.querySelectorAll(selector);
    Array.prototype.forEach.call(nodes, function (node) {
      node.addEventListener("click", function () {
        Array.prototype.forEach.call(nodes, function (other) {
          other.removeAttribute("aria-current");
        });
        node.setAttribute("aria-current", "true");
      });
    });
  }

  arm("[data-ministry]");
  arm("[data-season]");
})();
