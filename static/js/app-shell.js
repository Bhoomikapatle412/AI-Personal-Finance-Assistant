document.addEventListener("DOMContentLoaded", function () {
    const sidebar = document.getElementById("dashboardSidebar");
    const toggle = document.getElementById("sidebarToggle");
    const overlay = document.getElementById("sidebarOverlay");

    if (!sidebar || !toggle || !overlay) return;

    function closeSidebar() {
        sidebar.classList.remove("sidebar-open");
        overlay.classList.remove("overlay-visible");
        toggle.setAttribute("aria-expanded", "false");
        document.body.classList.remove("sidebar-is-open");
    }

    toggle.addEventListener("click", function () {
        const isOpen = sidebar.classList.toggle("sidebar-open");
        overlay.classList.toggle("overlay-visible", isOpen);
        toggle.setAttribute("aria-expanded", String(isOpen));
        document.body.classList.toggle("sidebar-is-open", isOpen);
    });

    overlay.addEventListener("click", closeSidebar);

    sidebar.querySelectorAll(".sidebar-link, .sidebar-logout").forEach(function (link) {
        link.addEventListener("click", closeSidebar);
    });

    document.addEventListener("keydown", function (event) {
        if (event.key === "Escape") closeSidebar();
    });
});