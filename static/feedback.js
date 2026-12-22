// How2Vienna — feedback forms and "Was this page helpful?" buttons.
// Answers are sent to a Google Apps Script web app that adds a row to a Google Sheet.
(function () {
  var opened = Date.now();

  function page() { return location.pathname.split("/").pop() || "index.html"; }

  function send(endpoint, data) {
    data.page = page();
    data.page_title = document.title;
    data.language = (navigator.language || "").slice(0, 20);
    data.elapsed = String(Date.now() - opened);
    // Apps Script doesn't send CORS headers, so the response can't be read ("no-cors").
    // A network failure still rejects, which is what we report to the reader.
    return fetch(endpoint, { method: "POST", mode: "no-cors", body: new URLSearchParams(data) });
  }

  function remember(key) { try { sessionStorage.setItem(key, "1"); } catch (e) {} }
  function seen(key) { try { return sessionStorage.getItem(key) === "1"; } catch (e) { return false; } }

  // ---- page ratings
  document.querySelectorAll(".fb-rate").forEach(function (box) {
    var endpoint = box.getAttribute("data-endpoint");
    var status = box.querySelector(".fb-rate-status");
    var key = "h2v-rated-" + page();
    var buttons = box.querySelectorAll("button[data-rating]");
    if (!endpoint) return;
    if (seen(key)) { buttons.forEach(function (b) { b.disabled = true; }); status.textContent = "Thanks, you rated this page."; }
    buttons.forEach(function (b) {
      b.addEventListener("click", function () {
        var rating = b.getAttribute("data-rating");
        buttons.forEach(function (x) { x.disabled = true; x.classList.toggle("chosen", x === b); });
        status.textContent = "Sending…";
        send(endpoint, { kind: "rating", rating: rating, context: box.getAttribute("data-context") })
          .then(function () {
            remember(key);
            status.textContent = rating === "yes" ? "Thanks! Anything we could still add?" : "Thanks. What was missing or confusing?";
            var more = box.parentNode.querySelector("details.fb-more");
            if (more && rating !== "yes") {
              more.open = true;
              var sel = more.querySelector("select[name=topic]");
              if (sel) sel.value = "missing";
              var ta = more.querySelector("textarea[name=message]");
              if (ta) ta.focus();
            }
          })
          .catch(function () {
            buttons.forEach(function (x) { x.disabled = false; x.classList.remove("chosen"); });
            status.textContent = "Couldn't send. Check your connection and try again.";
          });
      });
    });
  });

  // ---- feedback forms
  document.querySelectorAll("form.fb-form").forEach(function (form) {
    var endpoint = form.getAttribute("data-endpoint");
    var status = form.querySelector(".fb-status");
    var btn = form.querySelector(".fb-send");
    if (!endpoint) return;
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var msg = form.elements.message.value.trim();
      var email = form.elements.email.value.trim();
      if (!msg) { status.textContent = "Please write a few words first."; form.elements.message.focus(); return; }
      if (email && !form.elements.email.checkValidity()) { status.textContent = "That email address doesn't look right."; form.elements.email.focus(); return; }
      var data = {
        kind: "feedback",
        context: form.getAttribute("data-context"),
        topic: form.elements.topic.value,
        message: msg,
        hardest: form.elements.hardest ? form.elements.hardest.value.trim() : "",
        time_in_vienna: form.elements.time_in_vienna.value,
        email: email,
        contact_ok: form.elements.contact_ok.checked ? "yes" : "no",
        website: form.elements.website.value
      };
      btn.disabled = true;
      status.textContent = "Sending…";
      send(endpoint, data).then(function () {
        form.innerHTML = '<p class="fb-done"><strong>Thank you!</strong> Your feedback reached us. ' +
          (data.contact_ok === "yes" && email ? "We'll reply if we have questions." : "We read every message.") + "</p>";
      }).catch(function () {
        btn.disabled = false;
        status.textContent = "Couldn't send. Check your connection and try again. Your text is still here.";
      });
    });
  });
})();
