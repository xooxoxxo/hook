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
