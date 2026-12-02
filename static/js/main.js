
document.addEventListener("DOMContentLoaded", () => {
    const passwordToggles = document.querySelectorAll(
        "[data-password-toggle]"
    );

    passwordToggles.forEach((toggle) => {
        toggle.addEventListener("click", () => {
            const inputId = toggle.dataset.passwordToggle;
            const passwordInput = document.getElementById(inputId);

            if (!passwordInput) {
                return;
            }

            const isPassword = passwordInput.type === "password";

            passwordInput.type = isPassword ? "text" : "password";

            toggle.setAttribute("aria-pressed", String(isPassword));

            toggle.setAttribute(
                "aria-label",
                isPassword ? "Hide password" : "Show password"
            );

            toggle.textContent = isPassword ? "Hide" : "Show";
        });
    });
});
