
document.addEventListener("DOMContentLoaded", () => {
    const categorySelect = document.getElementById("category_id");
    const monthSelect = document.getElementById("month");
    const yearSelect = document.getElementById("year");
    const budgetForm = document.getElementById("budgetForm");
    const budgetList = document.getElementById("budgetList");
    const budgetToast = document.getElementById("budgetToast");

    const deleteModal = document.getElementById("deleteBudgetModal");
    const cancelDeleteButton = document.getElementById("cancelDeleteBudget");
    const confirmDeleteButton = document.getElementById("confirmDeleteBudget");

    const editModal = document.getElementById("editBudgetModal");
    const editBudgetForm = document.getElementById("editBudgetForm");
    const editBudgetCategory = document.getElementById("editBudgetCategory");
    const editBudgetAmount = document.getElementById("editBudgetAmount");
    const cancelEditButton = document.getElementById("cancelEditBudget");
    const saveEditButton = document.getElementById("saveEditBudget");

    if (!budgetForm) return;

    const now = new Date();

    const monthNames = [
        "January", "February", "March", "April",
        "May", "June", "July", "August",
        "September", "October", "November", "December"
    ];

    let budgets = [];
    let selectedBudgetId = null;
    let selectedEditBudgetId = null;
    let previousFocusedElement = null;

    const currency = value =>
        new Intl.NumberFormat("en-IN", {
            style: "currency",
            currency: "INR",
            maximumFractionDigits: 2
        }).format(Number(value) || 0);

    const escapeHTML = value =>
        String(value ?? "").replace(/[&<>"']/g, char => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#39;"
        })[char]);

    let toastTimer = null;

    function showMessage(text, type = "success") {
        if (!budgetToast) return;

        const isError = type === "error";
        const icon = isError ? "exclamation-circle-fill" : "check-circle-fill";

        budgetToast.innerHTML = `
            <div class="budget-toast-card ${isError ? "budget-toast-error" : ""}" role="${isError ? "alert" : "status"}">
                <span class="budget-toast-icon" aria-hidden="true">
                    <i class="bi bi-${icon}"></i>
                </span>
                <span class="budget-toast-message">${escapeHTML(text)}</span>
                <button
                    type="button"
                    class="budget-toast-close"
                    data-dismiss-budget-toast
                    aria-label="Dismiss notification"
                >
                    <i class="bi bi-x-lg" aria-hidden="true"></i>
                </button>
            </div>
        `;

        budgetToast.classList.add("is-visible");

        if (toastTimer) {
            window.clearTimeout(toastTimer);
        }

        toastTimer = window.setTimeout(clearMessage, 4200);
    }

    function clearMessage() {
        if (toastTimer) {
            window.clearTimeout(toastTimer);
            toastTimer = null;
        }

        if (budgetToast) {
            budgetToast.classList.remove("is-visible");
            budgetToast.innerHTML = "";
        }
    }

    budgetToast?.addEventListener("click", event => {
        if (event.target.closest("[data-dismiss-budget-toast]")) {
            clearMessage();
        }
    });

    function initializeDates() {
        monthNames.forEach((name, index) => {
            monthSelect.add(new Option(name, index + 1));
        });

        monthSelect.value = now.getMonth() + 1;

        for (
            let year = now.getFullYear() - 1;
            year <= now.getFullYear() + 2;
            year++
        ) {
            yearSelect.add(new Option(year, year));
        }

        yearSelect.value = now.getFullYear();
    }

    async function fetchJSON(url, options = {}) {
        const response = await fetch(url, options);
        const data = await response.json().catch(() => ({}));

        if (!response.ok) {
            throw new Error(data.error || "Something went wrong.");
        }

        return data;
    }

    async function loadCategories() {
        const categories = await fetchJSON("/transactions/categories");

        categorySelect.innerHTML =
            '<option value="">Select Category</option>';

        categories.forEach(category => {
            categorySelect.add(
                new Option(category.name, category.id)
            );
        });
    }

    async function loadBudgets() {
        budgetList.innerHTML =
            '<p class="budget-loading">Loading budgets...</p>';

        const params = new URLSearchParams({
            month: monthSelect.value,
            year: yearSelect.value
        });

        try {
            const [overview, savedBudgets] = await Promise.all([
                fetchJSON(`/budgets/overview?${params}`),
                fetchJSON(`/budgets/?${params}`)
            ]);

            budgets = overview.map(item => {
                const saved = savedBudgets.find(
                    budget => budget.id === item.id
                );

                return {
                    ...item,
                    amount: saved ? saved.amount : item.budget
                };
            });

            renderBudgets();
        } catch (error) {
            budgetList.innerHTML = `
                <div class="budget-empty">
                    ${escapeHTML(error.message)}
                </div>
            `;
        }
    }

    function renderBudgets() {
        if (!budgets.length) {
            budgetList.innerHTML = `
                <div class="budget-empty-state">
                    <div class="budget-empty-icon" aria-hidden="true">
                        <i class="bi bi-wallet2"></i>
                    </div>
                    <h3>No budgets set for ${escapeHTML(monthNames[Number(monthSelect.value) - 1])}</h3>
                    <p>Create your first category budget to keep your monthly spending on track.</p>
                </div>
            `;
            return;
        }

        const totalBudget = budgets.reduce(
            (sum, item) => sum + Number(item.budget), 0
        );

        const totalSpent = budgets.reduce(
            (sum, item) => sum + Number(item.spent), 0
        );

        const remaining = totalBudget - totalSpent;

        budgetList.innerHTML = `
            <section class="budget-summary-grid">
                <article class="budget-summary-card">
                    <span>Total Budget</span>
                    <strong>${currency(totalBudget)}</strong>
                </article>

                <article class="budget-summary-card">
                    <span>Total Spent</span>
                    <strong>${currency(totalSpent)}</strong>
                </article>

                <article class="budget-summary-card">
                    <span>${remaining < 0 ? "Over Budget" : "Remaining"}</span>
                    <strong class="${remaining < 0 ? "budget-danger-text" : ""}">
                        ${currency(Math.abs(remaining))}
                    </strong>
                </article>
            </section>

            <div class="budget-list-heading">
                <h3>Category Budgets</h3>
                <span>${budgets.length} categories</span>
            </div>

            <section class="budget-grid">
                ${budgets.map(renderBudgetCard).join("")}
            </section>
        `;
    }

    function renderBudgetCard(item) {
        const percentage = Number(item.percentage) || 0;
        const progressWidth = Math.min(percentage, 100);

        const statusLabels = {
            within: "Within Budget",
            warning: "Near Limit",
            exceeded: "Exceeded"
        };

        return `
            <article class="budget-card">
                <div class="budget-card-heading">
                    <div>
                        <h4>${escapeHTML(item.category)}</h4>
                        <span class="budget-status status-${item.status}">
                            ${statusLabels[item.status] || "Within Budget"}
                        </span>
                    </div>
                </div>

                <div class="budget-amount">
                    <strong>${currency(item.spent)}</strong>
                    <span>of ${currency(item.budget)}</span>
                </div>

                <div class="budget-progress">
                    <div class="budget-progress-track">
                        <div
                            class="budget-progress-fill progress-${item.status}"
                            style="width: ${progressWidth}%"
                        ></div>
                    </div>
                    <span>${percentage.toFixed(1)}%</span>
                </div>

                <div class="budget-remaining">
                    ${Number(item.remaining) < 0
                        ? `<span class="budget-danger-text">${currency(Math.abs(item.remaining))} over budget</span>`
                        : `<span>${currency(item.remaining)} remaining</span>`
                    }
                </div>

                <div class="budget-card-actions">
                    <button
                        type="button"
                        class="budget-edit-btn"
                        data-edit="${item.id}"
                    >Edit</button>

                    <button
                        type="button"
                        class="budget-delete-btn"
                        data-delete="${item.id}"
                    >Delete</button>
                </div>
            </article>
        `;
    }

    // Open the dedicated edit modal.
    function openEditModal(budget) {
        selectedEditBudgetId = budget.id;
        previousFocusedElement = document.activeElement;

        editBudgetCategory.textContent = budget.category;
        editBudgetAmount.value = budget.amount;
        saveEditButton.disabled = false;
        saveEditButton.textContent = "Save Changes";

        editModal.classList.add("is-open");
        editModal.setAttribute("aria-hidden", "false");
        document.body.classList.add("budget-modal-open");

        window.setTimeout(() => editBudgetAmount.focus(), 50);
    }

    // Close the edit modal and restore focus to the Edit button.
    function closeEditModal() {
        editModal.classList.remove("is-open");
        editModal.setAttribute("aria-hidden", "true");
        document.body.classList.remove("budget-modal-open");

        selectedEditBudgetId = null;

        if (previousFocusedElement) {
            previousFocusedElement.focus();
            previousFocusedElement = null;
        }
    }

    // Open custom delete modal
    function openDeleteModal(budgetId) {
        selectedBudgetId = budgetId;
        previousFocusedElement = document.activeElement;

        deleteModal.classList.add("is-open");
        deleteModal.setAttribute("aria-hidden", "false");

        document.body.classList.add("budget-modal-open");

        confirmDeleteButton.disabled = false;
        confirmDeleteButton.textContent = "Delete Budget";

        confirmDeleteButton.focus();
    }

    // Close custom delete modal
    function closeDeleteModal() {
        deleteModal.classList.remove("is-open");
        deleteModal.setAttribute("aria-hidden", "true");

        document.body.classList.remove("budget-modal-open");

        selectedBudgetId = null;

        if (previousFocusedElement) {
            previousFocusedElement.focus();
            previousFocusedElement = null;
        }
    }

    budgetForm.addEventListener("submit", async event => {
        event.preventDefault();
        clearMessage();

        const payload = {
            category_id: categorySelect.value,
            amount: document.getElementById("amount").value,
            month: monthSelect.value,
            year: yearSelect.value
        };

        const submitButton = budgetForm.querySelector(
            'button[type="submit"]'
        );

        submitButton.disabled = true;

        try {
            const result = await fetchJSON("/budgets/", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify(payload)
            });

            showMessage(result.message);
            resetForm();
            await loadBudgets();
        } catch (error) {
            showMessage(error.message, "error");
        } finally {
            submitButton.disabled = false;
        }
    });

    budgetList.addEventListener("click", event => {
        const editButton = event.target.closest("[data-edit]");
        const deleteButton = event.target.closest("[data-delete]");

        if (editButton) {
            const budget = budgets.find(
                item => item.id === Number(editButton.dataset.edit)
            );

            if (!budget) return;

            clearMessage();
            openEditModal(budget);
        }

        if (deleteButton) {
            openDeleteModal(Number(deleteButton.dataset.delete));
        }
    });

    // Edit modal actions.
    cancelEditButton.addEventListener("click", closeEditModal);

    editModal.addEventListener("click", event => {
        if (event.target.closest("[data-close-edit-modal]")) {
            closeEditModal();
        }
    });

    editBudgetForm.addEventListener("submit", async event => {
        event.preventDefault();

        if (!selectedEditBudgetId) return;

        const selectedBudget = budgets.find(
            item => item.id === selectedEditBudgetId
        );

        if (!selectedBudget) {
            showMessage("The selected budget could not be found.", "error");
            closeEditModal();
            return;
        }

        const amount = editBudgetAmount.value;

        if (!editBudgetForm.reportValidity()) return;

        saveEditButton.disabled = true;
        saveEditButton.textContent = "Saving...";

        try {
            const result = await fetchJSON("/budgets/", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    category_id: selectedBudget.category_id,
                    amount,
                    month: monthSelect.value,
                    year: yearSelect.value
                })
            });

            closeEditModal();
            await loadBudgets();
            showMessage(result.message || "Budget updated successfully.");

        } catch (error) {
            showMessage(error.message, "error");

        } finally {
            saveEditButton.disabled = false;
            saveEditButton.textContent = "Save Changes";
        }
    });

    // Cancel button
    cancelDeleteButton.addEventListener("click", closeDeleteModal);

    // Click outside modal
    deleteModal.addEventListener("click", event => {
        if (event.target.closest("[data-close-modal]")) {
            closeDeleteModal();
        }
    });

    // Escape key closes whichever budget modal is open.
    document.addEventListener("keydown", event => {
        if (event.key !== "Escape") return;

        if (editModal.classList.contains("is-open")) {
            closeEditModal();
        } else if (deleteModal.classList.contains("is-open")) {
            closeDeleteModal();
        }
    });

    // Confirm deletion
    confirmDeleteButton.addEventListener("click", async () => {
        if (!selectedBudgetId) return;

        const budgetId = selectedBudgetId;

        confirmDeleteButton.disabled = true;
        confirmDeleteButton.textContent = "Deleting...";

        try {
            const result = await fetchJSON(`/budgets/${budgetId}`, {
                method: "DELETE"
            });

            closeDeleteModal();
            showMessage(result.message);
            await loadBudgets();

        } catch (error) {
            closeDeleteModal();
            showMessage(error.message, "error");

        } finally {
            confirmDeleteButton.disabled = false;
            confirmDeleteButton.textContent = "Delete Budget";
        }
    });

    function resetForm() {
        budgetForm.reset();
        categorySelect.disabled = false;
        categorySelect.value = "";

        budgetForm.querySelector('button[type="submit"]').textContent =
            "Save Budget";
    }

    monthSelect.addEventListener("change", async () => {
        resetForm();
        clearMessage();
        await loadBudgets();
    });

    yearSelect.addEventListener("change", async () => {
        resetForm();
        clearMessage();
        await loadBudgets();
    });

    async function initialize() {
        initializeDates();

        try {
            await loadCategories();
            await loadBudgets();
        } catch (error) {
            showMessage(error.message, "error");
        }
    }

    initialize();
});
