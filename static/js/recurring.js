
/* =========================================================
   MONEY JOURNAL — RECURRING TRANSACTIONS
   ========================================================= */

"use strict";

let recurringTransactions = [];
let pendingAction = null;

let recurringModal;
let confirmActionModal;


// =========================================================
// INITIALIZATION
// =========================================================

document.addEventListener("DOMContentLoaded", () => {
    const recurringModalElement = document.getElementById("recurringModal");
    const confirmModalElement = document.getElementById("confirmActionModal");

    recurringModal = bootstrap.Modal.getOrCreateInstance(
        recurringModalElement
    );

    confirmActionModal = bootstrap.Modal.getOrCreateInstance(
        confirmModalElement
    );

    initializeEventListeners();
    setDefaultStartDate();
    loadRecurringTransactions();
});


// =========================================================
// EVENT LISTENERS
// =========================================================

function initializeEventListeners() {
    const recurringForm = document.getElementById("recurringForm");

    recurringForm.addEventListener("submit", handleFormSubmit);

    const recurringSearch = document.getElementById("recurringSearch");
    const clearRecurringSearch = document.getElementById("clearRecurringSearch");

    recurringSearch.addEventListener("input", () => {
        updateSearchClearButton();
        renderRecurringTransactions();
    });

    clearRecurringSearch.addEventListener("click", () => {
        recurringSearch.value = "";
        updateSearchClearButton();
        renderRecurringTransactions();
        recurringSearch.focus();
    });

    document.getElementById("statusFilter").addEventListener(
        "change",
        renderRecurringTransactions
    );

    document.getElementById("typeFilter").addEventListener(
        "change",
        renderRecurringTransactions
    );

    document.getElementById("clearFiltersButton").addEventListener(
        "click",
        clearFilters
    );

    document.getElementById("processDueButton").addEventListener(
        "click",
        confirmProcessDue
    );

    document.getElementById("confirmActionButton").addEventListener(
        "click",
        executePendingAction
    );

    document.getElementById("recurringTableBody").addEventListener(
        "click",
        handleTableAction
    );

    document.getElementById("recurringModal").addEventListener(
        "show.bs.modal",
        event => {
            if (
                event.relatedTarget &&
                event.relatedTarget.matches(
                    '[data-bs-target="#recurringModal"]'
                )
            ) {
                resetForm();
            }
        }
    );

    document.getElementById("recurringModal").addEventListener(
        "hidden.bs.modal",
        resetForm
    );
}


// =========================================================
// DATE UTILITIES
// =========================================================

function getTodayLocalDate() {
    const today = new Date();

    const localDate = new Date(
        today.getTime() - today.getTimezoneOffset() * 60000
    );

    return localDate.toISOString().split("T")[0];
}


function setDefaultStartDate() {
    document.getElementById("start_date").value =
        getTodayLocalDate();
}


function formatDate(dateString) {
    if (!dateString) {
        return "—";
    }

    const parsedDate = new Date(dateString + "T00:00:00");

    if (Number.isNaN(parsedDate.getTime())) {
        return "—";
    }

    return parsedDate.toLocaleDateString("en-IN", {
        day: "2-digit",
        month: "short",
        year: "numeric"
    });
}


// =========================================================
// FORMATTING UTILITIES
// =========================================================

function formatAmount(amount) {
    const value = Number(amount);

    if (!Number.isFinite(value)) {
        return "₹0.00";
    }

    return "₹" + value.toLocaleString("en-IN", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    });
}


function formatLabel(value) {
    if (!value) {
        return "—";
    }

    return String(value)
        .replace(/_/g, " ")
        .replace(/\b\w/g, character => character.toUpperCase());
}


function escapeHTML(value) {
    return String(value ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}


// =========================================================
// ALERT MESSAGES
// =========================================================

function showAlert(message, type = "success") {
    const container = document.getElementById("alertContainer");

    container.innerHTML = `
        <div
            class="alert alert-${escapeHTML(type)} alert-dismissible fade show"
            role="alert"
        >
            ${escapeHTML(message)}

            <button
                type="button"
                class="btn-close"
                data-bs-dismiss="alert"
                aria-label="Close"
            ></button>
        </div>
    `;

    container.scrollIntoView({
        behavior: "smooth",
        block: "nearest"
    });
}


// =========================================================
// LOAD RECURRING TRANSACTIONS
// =========================================================

async function loadRecurringTransactions() {
    const loadingState = document.getElementById("loadingState");

    loadingState.classList.remove("d-none");

    document.getElementById("emptyState").classList.add("d-none");
    document.getElementById("noResultsState").classList.add("d-none");
    document.getElementById("tableContainer").classList.add("d-none");

    try {
        const response = await fetch("/recurring/");
        const data = await response.json();

        if (!response.ok || data.success === false) {
            throw new Error(
                data.error || "Unable to load recurring transactions."
            );
        }

        recurringTransactions = Array.isArray(
            data.recurring_transactions
        )
            ? data.recurring_transactions
            : [];

        renderRecurringTransactions();

    } catch (error) {
        showAlert(error.message, "danger");

    } finally {
        loadingState.classList.add("d-none");
    }
}


// =========================================================
// SUMMARY CARDS
// =========================================================

function updateSummaryCards() {
    const total = recurringTransactions.length;

    const active = recurringTransactions.filter(
        item => item.is_active
    ).length;

    const paused = total - active;

    document.getElementById("totalCount").textContent = total;
    document.getElementById("activeCount").textContent = active;
    document.getElementById("pausedCount").textContent = paused;
}


// =========================================================
// FILTERING
// =========================================================

function getFilteredTransactions() {
    const searchTerm = document.getElementById(
        "recurringSearch"
    ).value.trim().toLowerCase();

    const statusFilter = document.getElementById(
        "statusFilter"
    ).value;

    const typeFilter = document.getElementById(
        "typeFilter"
    ).value;

    return recurringTransactions.filter(item => {
        const description = (
            item.description || ""
        ).toLowerCase();

        const merchant = (
            item.merchant || ""
        ).toLowerCase();

        const matchesSearch =
            description.includes(searchTerm) ||
            merchant.includes(searchTerm);

        const matchesStatus =
            !statusFilter ||
            (statusFilter === "active" && item.is_active) ||
            (statusFilter === "paused" && !item.is_active);

        const matchesType =
            !typeFilter ||
            item.entry_type === typeFilter;

        return (
            matchesSearch &&
            matchesStatus &&
            matchesType
        );
    });
}


function updateSearchClearButton() {
    const searchInput = document.getElementById("recurringSearch");
    const clearButton = document.getElementById("clearRecurringSearch");

    clearButton.hidden = !searchInput.value;
}


function clearFilters() {
    document.getElementById("recurringSearch").value = "";
    document.getElementById("statusFilter").value = "";
    document.getElementById("typeFilter").value = "";

    updateSearchClearButton();
    renderRecurringTransactions();
}


// =========================================================
// RENDER TRANSACTIONS
// =========================================================

function renderRecurringTransactions() {
    updateSummaryCards();

    const tbody = document.getElementById("recurringTableBody");
    const emptyState = document.getElementById("emptyState");
    const noResultsState = document.getElementById("noResultsState");
    const tableContainer = document.getElementById("tableContainer");

    const filteredTransactions = getFilteredTransactions();

    tbody.innerHTML = "";

    emptyState.classList.add("d-none");
    noResultsState.classList.add("d-none");
    tableContainer.classList.add("d-none");

    // No schedules exist.
    if (recurringTransactions.length === 0) {
        emptyState.classList.remove("d-none");
        return;
    }

    // Schedules exist, but filters return no matches.
    if (filteredTransactions.length === 0) {
        noResultsState.classList.remove("d-none");
        return;
    }

    tableContainer.classList.remove("d-none");

    filteredTransactions.forEach(item => {
        const statusBadge = item.is_active
            ? `
                <span class="badge bg-success">
                    Active
                </span>
            `
            : `
                <span class="badge bg-warning">
                    Paused
                </span>
            `;

        const merchant = item.merchant
            ? escapeHTML(item.merchant)
            : "No merchant specified";

        const toggleLabel = item.is_active
            ? "Pause"
            : "Resume";

        const frequency = formatLabel(item.frequency);
        const entryType = formatLabel(item.entry_type);

        const row = `
            <tr>

                <td>
                    <div class="recurring-description">
                        ${escapeHTML(item.description || "Unnamed")}
                    </div>

                    <span class="recurring-merchant">
                        ${merchant}
                    </span>
                </td>

                <td>
                    <span class="recurring-type">
                        ${escapeHTML(entryType)}
                    </span>
                </td>

                <td>
                    <span class="recurring-amount">
                        ${formatAmount(item.amount)}
                    </span>
                </td>

                <td>
                    ${escapeHTML(frequency)}
                </td>

                <td>
                    <span class="recurring-date">
                        ${escapeHTML(formatDate(item.next_due_date))}
                    </span>
                </td>

                <td>
                    ${statusBadge}
                </td>

                <td>
                    <div class="recurring-actions">

                        <button
                            type="button"
                            class="btn btn-sm btn-outline-primary"
                            data-action="edit"
                            data-id="${Number(item.id)}"
                        >
                            Edit
                        </button>

                        <button
                            type="button"
                            class="btn btn-sm btn-outline-warning"
                            data-action="toggle"
                            data-id="${Number(item.id)}"
                        >
                            ${toggleLabel}
                        </button>

                        <button
                            type="button"
                            class="btn btn-sm btn-outline-danger"
                            data-action="delete"
                            data-id="${Number(item.id)}"
                        >
                            Delete
                        </button>

                    </div>
                </td>

            </tr>
        `;

        tbody.insertAdjacentHTML("beforeend", row);
    });
}


// =========================================================
// TABLE ACTIONS
// =========================================================

function handleTableAction(event) {
    const button = event.target.closest("[data-action]");

    if (!button) {
        return;
    }

    const action = button.dataset.action;
    const id = Number(button.dataset.id);

    if (!Number.isInteger(id) || id <= 0) {
        showAlert("Invalid recurring transaction.", "danger");
        return;
    }

    if (action === "edit") {
        editRecurring(id);
    }

    if (action === "toggle") {
        confirmToggleRecurring(id);
    }

    if (action === "delete") {
        confirmDeleteRecurring(id);
    }
}


// =========================================================
// RESET FORM
// =========================================================

function resetForm() {
    const form = document.getElementById("recurringForm");

    form.reset();

    document.getElementById("recurringId").value = "";

    document.getElementById("formTitle").textContent =
        "Create Recurring Transaction";

    const saveButton = document.getElementById("saveButton");

    saveButton.textContent = "Save Schedule";
    saveButton.disabled = false;

    const startDate = document.getElementById("start_date");

    startDate.disabled = false;

    const startDateHelp = document.getElementById("startDateHelp");
    if (startDateHelp) {
        startDateHelp.textContent =
            "The start date can be changed until the first transaction is generated.";
    }

    setDefaultStartDate();
}


// =========================================================
// EDIT RECURRING TRANSACTION
// =========================================================

function editRecurring(id) {
    const item = recurringTransactions.find(
        transaction => Number(transaction.id) === id
    );

    if (!item) {
        showAlert("Recurring transaction not found.", "danger");
        return;
    }

    document.getElementById("recurringId").value = item.id;

    document.getElementById("description").value =
        item.description || "";

    document.getElementById("amount").value =
        item.amount ?? "";

    document.getElementById("category_id").value =
        item.category_id || "";

    document.getElementById("entry_type").value =
        item.entry_type || "";

    document.getElementById("frequency").value =
        item.frequency || "monthly";

    const startDateInput = document.getElementById("start_date");
    const startDateHelp = document.getElementById("startDateHelp");
    const startDateLocked = Boolean(item.last_generated_date);

    startDateInput.value = item.start_date || "";
    startDateInput.disabled = startDateLocked;

    if (startDateHelp) {
        startDateHelp.textContent = startDateLocked
            ? "The start date is locked because this schedule has already generated a transaction."
            : "You can change the start date until the first transaction is generated.";
    }

    document.getElementById("payment_method").value =
        item.payment_method || "";

    document.getElementById("merchant").value =
        item.merchant || "";

    document.getElementById("end_date").value =
        item.end_date || "";

    document.getElementById("formTitle").textContent =
        "Edit Recurring Transaction";

    document.getElementById("saveButton").textContent =
        "Update Schedule";

    recurringModal.show();
}


// =========================================================
// CREATE / UPDATE
// =========================================================

async function handleFormSubmit(event) {
    event.preventDefault();

    const recurringId = document.getElementById("recurringId").value;

    const saveButton = document.getElementById("saveButton");

    const payload = {
        description: document.getElementById("description").value.trim(),

        amount: document.getElementById("amount").value,

        category_id: Number(
            document.getElementById("category_id").value
        ),

        entry_type: document.getElementById("entry_type").value,

        frequency: document.getElementById("frequency").value,

        payment_method: document.getElementById("payment_method").value,

        merchant:
            document.getElementById("merchant").value.trim() || null,

        end_date:
            document.getElementById("end_date").value || null
    };

    // Do not submit a locked start date for schedules that have already
    // generated a transaction. Other schedule details remain editable.
    const startDateInput = document.getElementById("start_date");
    if (!startDateInput.disabled) {
        payload.start_date = startDateInput.value;
    }

    saveButton.disabled = true;
    saveButton.textContent = "Saving...";

    try {
        const url = recurringId
            ? `/recurring/${recurringId}`
            : "/recurring/";

        const method = recurringId ? "PUT" : "POST";

        const response = await fetch(url, {
            method,
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(payload)
        });

        const data = await response.json();

        if (!response.ok || data.success === false) {
            throw new Error(
                data.error || "Unable to save recurring transaction."
            );
        }

        recurringModal.hide();

        showAlert(
            recurringId
                ? "Recurring transaction updated successfully."
                : "Recurring transaction created successfully."
        );

        await loadRecurringTransactions();

    } catch (error) {
        showAlert(error.message, "danger");

    } finally {
        saveButton.disabled = false;
        saveButton.textContent = recurringId
            ? "Update Schedule"
            : "Save Schedule";
    }
}


// =========================================================
// CONFIRMATION MODAL
// =========================================================

function openConfirmation({
    title,
    message,
    buttonText = "Confirm",
    buttonClass = "btn-primary",
    action
}) {
    pendingAction = action;

    document.getElementById("confirmActionTitle").textContent =
        title;

    document.getElementById("confirmActionMessage").textContent =
        message;

    const confirmButton = document.getElementById(
        "confirmActionButton"
    );

    confirmButton.textContent = buttonText;
    confirmButton.className = `btn ${buttonClass}`;
    confirmButton.disabled = false;

    confirmActionModal.show();
}


// =========================================================
// PAUSE / RESUME CONFIRMATION
// =========================================================

function confirmToggleRecurring(id) {
    const item = recurringTransactions.find(
        transaction => Number(transaction.id) === id
    );

    if (!item) {
        showAlert("Recurring transaction not found.", "danger");
        return;
    }

    const newStatus = !item.is_active;

    openConfirmation({
        title: newStatus
            ? "Resume Schedule?"
            : "Pause Schedule?",

        message: newStatus
            ? "This recurring transaction will become active again."
            : "This recurring transaction will stop generating transactions until resumed.",

        buttonText: newStatus
            ? "Resume Schedule"
            : "Pause Schedule",

        buttonClass: "btn-primary",

        action: {
            type: "toggle",
            id,
            isActive: newStatus
        }
    });
}


// =========================================================
// DELETE CONFIRMATION
// =========================================================

function confirmDeleteRecurring(id) {
    const item = recurringTransactions.find(
        transaction => Number(transaction.id) === id
    );

    if (!item) {
        showAlert("Recurring transaction not found.", "danger");
        return;
    }

    openConfirmation({
        title: "Delete Schedule?",

        message:
            `Are you sure you want to delete "${item.description}"? This action cannot be undone.`,

        buttonText: "Delete Schedule",

        buttonClass: "btn-danger",

        action: {
            type: "delete",
            id
        }
    });
}


// =========================================================
// PROCESS DUE CONFIRMATION
// =========================================================

function confirmProcessDue() {
    openConfirmation({
        title: "Process Due Transactions?",

        message:
            "This will generate ledger transactions for all active recurring schedules that are currently due. Existing generated dates are protected against duplicates.",

        buttonText: "Process Transactions",

        buttonClass: "btn-primary",

        action: {
            type: "process"
        }
    });
}


// =========================================================
// EXECUTE CONFIRMED ACTION
// =========================================================

async function executePendingAction() {
    if (!pendingAction) {
        return;
    }

    const action = pendingAction;

    const confirmButton = document.getElementById(
        "confirmActionButton"
    );

    confirmButton.disabled = true;
    confirmButton.textContent = "Processing...";

    try {
        let response;
        let requestOptions = {};

        if (action.type === "toggle") {
            requestOptions = {
                method: "PATCH",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    is_active: action.isActive
                })
            };

            response = await fetch(
                `/recurring/${action.id}/toggle`,
                requestOptions
            );

        } else if (action.type === "delete") {
            response = await fetch(
                `/recurring/${action.id}`,
                {
                    method: "DELETE"
                }
            );

        } else if (action.type === "process") {
            response = await fetch(
                "/recurring/process-due",
                {
                    method: "POST"
                }
            );

        } else {
            throw new Error("Unknown action.");
        }

        const data = await response.json();

        if (!response.ok || data.success === false) {
            throw new Error(
                data.error || "Unable to complete the action."
            );
        }

        confirmActionModal.hide();
        pendingAction = null;

        let successMessage = data.message || "Action completed successfully.";

        if (action.type === "process") {
            successMessage +=
                ` Generated transactions: ${data.generated_count ?? 0}.`;
        }

        showAlert(successMessage);

        await loadRecurringTransactions();

    } catch (error) {
        showAlert(error.message, "danger");

    } finally {
        confirmButton.disabled = false;

        confirmButton.textContent = "Confirm";
    }
}


// =========================================================
// CLEAR PENDING ACTION WHEN MODAL CLOSES
// =========================================================

document.addEventListener("DOMContentLoaded", () => {
    document.getElementById("confirmActionModal").addEventListener(
        "hidden.bs.modal",
        () => {
            pendingAction = null;

            const confirmButton = document.getElementById(
                "confirmActionButton"
            );

            confirmButton.disabled = false;
            confirmButton.textContent = "Confirm";
        }
    );
});
