// The Copy buttons, hidden in the page because they only work from here. Without clipboard access
// the text is selected, ready to copy by hand.
document.querySelectorAll("[data-copy]").forEach(function (button) {
  button.hidden = false;
  button.addEventListener("click", function () {
    var source = document.getElementById(button.dataset.copy);
    function select() {
      getSelection().selectAllChildren(source);
      button.textContent = "Selected";
    }
    if (navigator.clipboard) {
      navigator.clipboard.writeText(source.textContent).then(function () { button.textContent = "Copied"; }, select);
    } else {
      select();
    }
    setTimeout(function () { button.textContent = "Copy"; }, 1600);
  });
});

// The switch for the fish: without them the lake on this page keeps still, too. The choice stays for the visit.
(function (button) {
  var root = document.documentElement;
  function show() {
    var off = root.dataset.fish === "off";
    button.setAttribute("aria-checked", String(!off));
    document.querySelectorAll("[data-plain]").forEach(function (image) {        // the app's own look with the catches hidden
      image.dataset.fish = image.dataset.fish || image.getAttribute("src");
      image.src = off ? "img/app/" + image.dataset.plain + ".webp" : image.dataset.fish;
    });
  }
  button.hidden = false;
  show();
  button.addEventListener("click", function () {
    if (root.dataset.fish === "off") { delete root.dataset.fish; } else { root.dataset.fish = "off"; }
    try { sessionStorage.setItem("hook-fish", root.dataset.fish || "on"); } catch (e) {}
    show();
    dispatchEvent(new Event("hook-fish"));
  });
})(document.getElementById("fish"));
