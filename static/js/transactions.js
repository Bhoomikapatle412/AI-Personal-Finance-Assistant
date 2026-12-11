document.addEventListener("DOMContentLoaded", function () {
    const sidebar = document.getElementById("dashboardSidebar");
    const toggle = document.getElementById("sidebarToggle");
    const overlay = document.getElementById("sidebarOverlay");

    function closeSidebar() {
        if (!sidebar || !toggle || !overlay) return;
        sidebar.classList.remove("sidebar-open");
        overlay.classList.remove("overlay-visible");
        toggle.setAttribute("aria-expanded", "false");
        document.body.classList.remove("sidebar-is-open");
    }

    if (sidebar && toggle && overlay) {
        toggle.addEventListener("click", function () {
            const isOpen = sidebar.classList.toggle("sidebar-open");
            overlay.classList.toggle("overlay-visible", isOpen);
            toggle.setAttribute("aria-expanded", String(isOpen));
            document.body.classList.toggle("sidebar-is-open", isOpen);
        });
        overlay.addEventListener("click", closeSidebar);
        sidebar.querySelectorAll(".sidebar-link").forEach(function (link) {
            link.addEventListener("click", closeSidebar);
        });
        document.addEventListener("keydown", function (event) {
            if (event.key === "Escape") closeSidebar();
        });
    }

    const dateLabel = document.getElementById("transactionDateLabel");
    if (dateLabel) {
        dateLabel.textContent = new Intl.DateTimeFormat("en-IN", {
            day: "numeric", month: "short", year: "numeric"
        }).format(new Date());
    }

    // Accessible, in-app delete confirmation. The transaction itself is still deleted
    // only by the existing authenticated POST endpoint.
    const dialog = document.getElementById("deleteTransactionDialog");
    const deleteForm = document.getElementById("confirmDeleteForm");
    const cancelDelete = document.getElementById("cancelDelete");
    if (dialog && deleteForm) {
        document.querySelectorAll("[data-delete-url]").forEach(function (button) {
            button.addEventListener("click", function () {
                deleteForm.action = button.getAttribute("data-delete-url");
                if (typeof dialog.showModal === "function") {
                    dialog.showModal();
                } else {
                    const confirmed = window.confirm("Delete this transaction? This action cannot be undone.");
                    if (confirmed) deleteForm.submit();
                }
            });
        });
        if (cancelDelete) cancelDelete.addEventListener("click", function () {
            dialog.close();
        });
        dialog.addEventListener("click", function (event) {
            if (event.target === dialog) dialog.close();
        });
    }

    // Example prompts help users start an AI entry without changing the submitted format.
    const aiInput = document.getElementById("transaction_text");
    if (aiInput) {
        document.querySelectorAll("[data-ai-prompt]").forEach(function (button) {
            button.addEventListener("click", function () {
                aiInput.value = button.getAttribute("data-ai-prompt") || "";
                aiInput.focus();
            });
        });
    }

    // If a local date is preferred, populate a blank date field without overriding edits.
    const dateInput = document.querySelector("[data-default-today]");
    if (dateInput && !dateInput.value) {
        const now = new Date();
        const localDate = new Date(now.getTime() - now.getTimezoneOffset() * 60000)
            .toISOString().slice(0, 10);
        dateInput.value = localDate;
    }
});

    // Capitalize transaction description word initials on submit.
    // The Flask routes repeat this normalization before saving.
    function capitalizeTransactionWords(value) {
        let formatted = String(value || "").replace(
            /(^|[\\s([{–—-])([a-z])/g,
            function (_match, separator, letter) {
                return separator + letter.toUpperCase();
            }
        );

        return formatted.replace(
            /\\b(upi|atm|neft|imps|rtgs|emi|pos|sbi|hdfc|icici)\\b/gi,
            function (acronym) {
                return acronym.toUpperCase();
            }
        );
    }

    document.querySelectorAll("form").forEach(function (form) {
        form.addEventListener("submit", function () {
            form.querySelectorAll("[data-capitalize-words]").forEach(function (field) {
                field.value = capitalizeTransactionWords(field.value);
            });
        });
    });


    // Capitalize transaction description word initials on submit.
    // The Flask routes repeat this normalization before saving.
    function capitalizeTransactionWords(value) {
        let formatted = String(value || "").replace(
            /(^|[ ])([a-z])/g,
            function (_match, separator, letter) {
                return separator + letter.toUpperCase();
            }
        );

        return formatted.replace(
            /(?<![a-z])(upi|atm|neft|imps|rtgs|emi|pos|sbi|hdfc|icici)(?![a-z])/gi,
            function (acronym) {
                return acronym.toUpperCase();
            }
        );
    }

    document.querySelectorAll("form").forEach(function (form) {
        form.addEventListener("submit", function () {
            form.querySelectorAll("[data-capitalize-words]").forEach(function (field) {
                field.value = capitalizeTransactionWords(field.value);
            });
        });
    });
