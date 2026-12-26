// Shared client-side JavaScript for ResponZa

document.addEventListener("DOMContentLoaded", () => {
  const notificationToggle = document.getElementById("notification-toggle");
  const notificationPanel = document.getElementById("notification-panel");
  if (notificationToggle && notificationPanel) {
    const closeNotifications = () => {
      notificationPanel.hidden = true;
      notificationToggle.setAttribute("aria-expanded", "false");
    };

    notificationToggle.addEventListener("click", () => {
      const isExpanded = notificationToggle.getAttribute("aria-expanded") === "true";
      notificationToggle.setAttribute("aria-expanded", String(!isExpanded));
      notificationPanel.hidden = isExpanded;
    });

    document.addEventListener("click", (event) => {
      if (!event.target.closest(".notification-menu")) {
        closeNotifications();
      }
    });

    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && !notificationPanel.hidden) {
        closeNotifications();
        notificationToggle.focus();
      }
    });
  }

  const profileToggle = document.getElementById("profile-toggle");
  const profileDropdown = document.getElementById("profile-dropdown");
  if (profileToggle && profileDropdown) {
    const closeProfileMenu = () => {
      profileDropdown.hidden = true;
      profileToggle.setAttribute("aria-expanded", "false");
    };

    profileToggle.addEventListener("click", (event) => {
      event.stopPropagation();
      const isExpanded = profileToggle.getAttribute("aria-expanded") === "true";
      profileToggle.setAttribute("aria-expanded", String(!isExpanded));
      profileDropdown.hidden = isExpanded;
    });

    document.addEventListener("click", (event) => {
      if (!event.target.closest(".profile-menu")) {
        closeProfileMenu();
      }
    });

    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && !profileDropdown.hidden) {
        closeProfileMenu();
        profileToggle.focus();
      }
    });
  }

  const contactList = document.getElementById("trusted-contact-list");
  const contactEmpty = document.getElementById("trusted-contact-empty");
  const contactStatus = document.getElementById("trusted-contact-status");
  const contactForm = document.getElementById("trusted-contact-form");
  const contactCount = document.getElementById("trusted-contact-count");

  if (contactList && contactEmpty && contactStatus && contactForm) {
    const apiUrl = "/api/trusted-contacts";
    const csrfInput = contactForm.querySelector('input[name="csrf_token"]');
    const csrfToken = csrfInput ? csrfInput.value : "";
    const nameInput = document.getElementById("trusted-contact-name");
    const phoneInput = document.getElementById("trusted-contact-phone");
    const relationshipInput = document.getElementById("trusted-contact-relationship");
    const saveButton = document.getElementById("trusted-contact-save");
    const cancelButton = document.getElementById("trusted-contact-cancel");
    let editingId = null;
    let contacts = [];

    const setStatus = (message, isError = false) => {
      contactStatus.textContent = message;
      contactStatus.classList.toggle("is-error", isError);
    };

    const renderContacts = () => {
      contactList.replaceChildren();
      contactEmpty.hidden = contacts.length > 0;
      if (contactCount) {
        contactCount.textContent = String(contacts.length);
        contactCount.setAttribute(
          "aria-label",
          `${contacts.length} saved trusted ${contacts.length === 1 ? "contact" : "contacts"}`
        );
      }

      contacts.forEach((contact) => {
        const card = document.createElement("article");
        card.className = "trusted-contact-card";

        const details = document.createElement("div");
        details.className = "trusted-contact-card__details";

        const name = document.createElement("span");
        name.className = "trusted-contact-card__name";
        name.textContent = contact.name;

        const meta = document.createElement("span");
        meta.className = "trusted-contact-card__meta";
        meta.textContent = `${contact.relationship} · ${contact.phone}`;
        details.append(name, meta);

        const actions = document.createElement("div");
        actions.className = "trusted-contact-actions";

        const editButton = document.createElement("button");
        editButton.type = "button";
        editButton.textContent = "Edit";
        editButton.setAttribute("aria-label", `Edit ${contact.name}`);
        editButton.addEventListener("click", () => {
          nameInput.value = contact.name;
          phoneInput.value = contact.phone;
          relationshipInput.value = contact.relationship;
          editingId = contact.id;
          saveButton.textContent = "Save changes";
          cancelButton.hidden = false;
          setStatus(`Editing ${contact.name}.`);
          nameInput.focus();
        });

        const deleteButton = document.createElement("button");
        deleteButton.type = "button";
        deleteButton.className = "trusted-contact-delete";
        deleteButton.textContent = "Remove";
        deleteButton.setAttribute("aria-label", `Remove ${contact.name}`);
        deleteButton.addEventListener("click", async () => {
          if (!window.confirm(`Remove ${contact.name} from trusted contacts?`)) {
            return;
          }
          try {
            const response = await fetch(`${apiUrl}/${contact.id}`, {
              method: "DELETE",
              headers: {
                "X-CSRFToken": csrfToken,
                Accept: "application/json",
              },
              credentials: "same-origin",
            });
            if (!response.ok) {
              throw new Error("Delete failed");
            }
            contacts = contacts.filter((item) => item.id !== contact.id);
            if (editingId === contact.id) {
              resetContactForm();
            }
            renderContacts();
            setStatus("Trusted contact removed.");
          } catch (error) {
            setStatus("Could not remove contact.", true);
          }
        });

        actions.append(editButton, deleteButton);
        card.append(details, actions);
        contactList.append(card);
      });
    };

    const resetContactForm = () => {
      contactForm.reset();
      editingId = null;
      saveButton.textContent = "Add contact";
      cancelButton.hidden = true;
    };

    const loadContacts = async () => {
      try {
        const response = await fetch(apiUrl, {
          headers: { Accept: "application/json" },
          credentials: "same-origin",
        });
        if (!response.ok) {
          throw new Error("Load failed");
        }
        const data = await response.json();
        contacts = Array.isArray(data.contacts) ? data.contacts : [];
        renderContacts();
      } catch (error) {
        setStatus("Contacts could not be loaded.", true);
      }
    };

    contactForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      const name = nameInput.value.trim();
      const phone = phoneInput.value.trim();
      const relationship = relationshipInput.value.trim();

      if (!name || !phone || !relationship) {
        setStatus("Enter a name, phone number, and relationship.", true);
        return;
      }

      const isEdit = editingId !== null;
      const url = isEdit ? `${apiUrl}/${editingId}` : apiUrl;
      const method = isEdit ? "PUT" : "POST";
      try {
        const response = await fetch(url, {
          method,
          headers: {
            "Content-Type": "application/json",
            "X-CSRFToken": csrfToken,
            Accept: "application/json",
          },
          credentials: "same-origin",
          body: JSON.stringify({ name, phone, relationship }),
        });
        if (!response.ok) {
          let message = "Could not save contact.";
          try {
            const errorData = await response.json();
            if (errorData && errorData.error) {
              message = errorData.error;
            }
          } catch (e) {
            // ignore parse errors
          }
          throw new Error(message);
        }
        const data = await response.json();
        const savedContact = data.contact;
        if (isEdit) {
          contacts = contacts.map((item) =>
            item.id === editingId ? savedContact : item
          );
        } else {
          contacts = [savedContact, ...contacts];
        }
        renderContacts();
        resetContactForm();
        setStatus(
          isEdit ? "Trusted contact updated." : "Trusted contact added."
        );
      } catch (error) {
        setStatus(error.message || "Could not save contact.", true);
      }
    });

    cancelButton.addEventListener("click", () => {
      resetContactForm();
      setStatus("Contact edit cancelled.");
    });

    loadContacts();
  }

  // Immediately update "Allowed" / "Off" text when toggling consent checkboxes
  document.querySelectorAll('.checkbox-group input[type="checkbox"]').forEach((checkbox) => {
    checkbox.addEventListener("change", () => {
      const labelSpan = checkbox.closest(".checkbox-group")?.querySelector("span");
      if (labelSpan) {
        labelSpan.textContent = checkbox.checked ? "Allowed" : "Off";
      }
    });
  });

  // Live "time since report" timer on the incident detail page
  const clock = document.getElementById("clock");
  if (clock) {
    const startedAt = Date.now() - Number(clock.dataset.elapsed || 0) * 1000;
    const renderClock = () => {
      const total = Math.floor((Date.now() - startedAt) / 1000);
      clock.textContent = `${Math.floor(total / 60)}:${String(total % 60).padStart(2, "0")}`;
    };
    renderClock();
    setInterval(renderClock, 1000);
  }

  // Toast feedback for incident actions
  const toast = document.getElementById("toast");
  if (toast) {
    let toastTimer;
    document.querySelectorAll("[data-toast]").forEach((button) => {
      button.addEventListener("click", () => {
        toast.textContent = button.dataset.toast;
        toast.classList.add("show");
        clearTimeout(toastTimer);
        toastTimer = setTimeout(() => toast.classList.remove("show"), 2600);
      });
    });
  }

  // Sign-out confirmation: ask "Do you really want to sign out?" before logging out.
  const logoutModal = document.getElementById("logout-confirm");
  if (logoutModal) {
    const yesBtn = document.getElementById("logout-confirm-yes");
    const noBtn = document.getElementById("logout-confirm-no");
    let pendingForm = null;
    let pendingHref = null;

    const openLogoutModal = (form, href) => {
      pendingForm = form || null;
      pendingHref = href || null;
      logoutModal.hidden = false;
      if (noBtn) noBtn.focus();
    };

    const closeLogoutModal = () => {
      pendingForm = null;
      pendingHref = null;
      logoutModal.hidden = true;
    };

    document.querySelectorAll("form").forEach((form) => {
      const action = (form.getAttribute("action") || "").toLowerCase();
      if (!action.endsWith("/logout")) return;
      form.addEventListener("submit", (event) => {
        event.preventDefault();
        openLogoutModal(form, null);
      });
    });

    document.querySelectorAll("a[href]").forEach((link) => {
      const href = (link.getAttribute("href") || "").toLowerCase();
      if (!href.endsWith("/logout")) return;
      link.addEventListener("click", (event) => {
        event.preventDefault();
        openLogoutModal(null, link.getAttribute("href"));
      });
    });

    if (yesBtn) {
      yesBtn.addEventListener("click", () => {
        if (pendingForm) {
          pendingForm.submit();
        } else if (pendingHref) {
          window.location.assign(pendingHref);
        }
      });
    }

    if (noBtn) noBtn.addEventListener("click", closeLogoutModal);

    logoutModal.querySelectorAll("[data-logout-cancel]").forEach((el) => {
      el.addEventListener("click", closeLogoutModal);
    });

    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && !logoutModal.hidden) {
        closeLogoutModal();
      }
    });
  }
});