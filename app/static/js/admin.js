// Admin control pages: ask before deleting users, reports, or announcements.
(function () {
  var forms = document.querySelectorAll("form[data-admin-confirm]");
  forms.forEach(function (form) {
    form.addEventListener("submit", function (event) {
      var message = form.getAttribute("data-admin-confirm") || "Are you sure?";
      if (!window.confirm(message)) {
        event.preventDefault();
      }
    });
  });
})();
