
"use strict";

const API_BASE = "/subscription-bills";

let billsCache = [];
let billsLoadFailed = false;

let billModal;
let paymentModal;
let billHistoryModal;
let confirmActionModal;

let pendingConfirmation = null;


// ======================================================
// HELPERS
// ======================================================

function getElement(id) {
    return document.getElementById(id);
}


function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, character => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    })[character]);
}


function isBillActive(bill) {
    const value = bill?.is_active;

    return value === true ||
        value === 1 ||
        (typeof value === "string" &&
            ["true", "1"].includes(value.trim().toLowerCase()));
}


function formatCurrency(value) {
    const amount = Number(value);

    return new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR",
        maximumFractionDigits: 2
    }).format(Number.isFinite(amount) ? amount : 0);
}


function formatDate(value) {
    if (!value) return "—";

    const match = String(value).match(/^(\d{4})-(\d{2})-(\d{2})/);

    if (match) {
        const [, year, month, day] = match;

        return new Intl.DateTimeFormat("en-IN", {
            day: "2-digit",
            month: "short",
            year: "numeric"
        }).format(
            new Date(Number(year), Number(month) - 1, Number(day))
        );
    }

    const parsed = new Date(value);

    if (Number.isNaN(parsed.getTime())) {
        return escapeHTML(value);
    }

    return new Intl.DateTimeFormat("en-IN", {
        day: "2-digit",
        month: "short",
        year: "numeric"
    }).format(parsed);
}


function getTodayDate() {
    const today = new Date();

    const year = today.getFullYear();
    const month = String(today.getMonth() + 1).padStart(2, "0");
    const day = String(today.getDate()).padStart(2, "0");

    return `${year}-${month}-${day}`;
}


function getStatusClass(status) {
    const allowed = [
        "upcoming",
        "due_soon",
        "overdue",
        "paused",
        "completed",
        "cancelled",
        "ended"
    ];

    return allowed.includes(status) ? status : "upcoming";
}


function readableStatus(status) {
    const labels = {
        upcoming: "Upcoming",
        due_soon: "Due soon",
        overdue: "Overdue",
        paused: "Paused",
        completed: "Completed",
        cancelled: "Cancelled",
        ended: "Ended"
    };

    return labels[status] || "Upcoming";
}


function getBillIconClass(bill) {
    const name = String(bill.name || "").toLowerCase();
    const category = String(bill.category || "").toLowerCase();

    if (name.includes("spotify")) return "bi-spotify";
    if (name.includes("youtube")) return "bi-youtube";
    if (name.includes("netflix") || name.includes("prime video") ||
        name.includes("disney") || name.includes("hotstar")) {
        return "bi-play-circle-fill";
    }

    if (/rent|housing|home/.test(category)) return "bi-house-door";
    if (/internet|broadband|wifi|recharge|mobile/.test(category)) return "bi-wifi";
    if (/electric|utilities|water|gas/.test(category)) return "bi-lightning-charge";
    if (/travel|transport|fuel/.test(category)) return "bi-fuel-pump";
    if (/health|medical|healthcare/.test(category)) return "bi-heart-pulse";
    if (/education|books/.test(category)) return "bi-book";
    if (/food|grocery|shopping/.test(category)) return "bi-basket";
    if (/entertainment/.test(category)) return "bi-tv";

    return bill.item_type === "subscription" ? "bi-arrow-repeat" : "bi-receipt";
}

function getDueTimingLabel(bill) {
    if (bill.status === "cancelled") return "Subscription cancelled";
    if (bill.status === "ended") return "Bill schedule ended";
    if (bill.status === "completed") return "Schedule completed";
    if (!isBillActive(bill)) return "Schedule paused";
    if (!bill.next_due_date) return "Due date not set";

    const parts = String(bill.next_due_date).split("-").map(Number);
    if (parts.length !== 3 || parts.some(Number.isNaN)) return "Due date unavailable";

    const dueDate = new Date(parts[0], parts[1] - 1, parts[2]);
    const todayParts = getTodayDate().split("-").map(Number);
    const today = new Date(todayParts[0], todayParts[1] - 1, todayParts[2]);
    const daysUntilDue = Math.round((dueDate.getTime() - today.getTime()) / 86400000);

    if (daysUntilDue < 0) {
        const daysOverdue = Math.abs(daysUntilDue);
        return "Overdue by " + daysOverdue + (daysOverdue === 1 ? " day" : " days");
    }
    if (daysUntilDue === 0) return "Due today";
    if (daysUntilDue === 1) return "Due tomorrow";
    return "Due in " + daysUntilDue + " days";
}

function showAlert(message, type = "success") {
    const alertArea = getElement("alertArea");

    if (!alertArea) return;

    const allowedTypes = ["success", "danger", "warning", "info"];
    const alertType = allowedTypes.includes(type) ? type : "info";

    alertArea.innerHTML = `
        <div class="alert alert-${alertType} alert-dismissible fade show"
             role="alert">
            ${escapeHTML(message)}
            <button type="button"
                    class="btn-close"
                    data-bs-dismiss="alert"
                    aria-label="Close">
            </button>
        </div>
    `;

    const alertElement = alertArea.querySelector(".alert");

    window.setTimeout(() => {
        if (alertElement?.isConnected) {
            bootstrap.Alert.getOrCreateInstance(alertElement).close();
        }
    }, 5000);
}


// ======================================================
// API REQUEST
// ======================================================

async function apiRequest(url, options = {}) {
    const requestOptions = {
        ...options,
        method: options.method || "GET",
        headers: {
            Accept: "application/json",
            ...(options.headers || {})
        }
    };

    if (requestOptions.body) {
        requestOptions.headers["Content-Type"] = "application/json";
    }

    let response;

    try {
        response = await fetch(url, requestOptions);
    } catch (error) {
        throw new Error(
            "Unable to connect to the server. Please try again."
        );
    }

    let result = {};
    const contentType = response.headers.get("content-type") || "";

    if (contentType.includes("application/json")) {
        try {
            result = await response.json();
        } catch (error) {
            result = {};
        }
    } else if (response.status !== 204) {
        result.error = await response.text();
    }

    if (!response.ok || result.success === false) {
        throw new Error(
            result.error ||
            result.message ||
            `Request failed (${response.status}).`
        );
    }

    return result;
}


// ======================================================
// LOAD SCHEDULES
// ======================================================

async function loadBills() {
    const container = getElement("billsContainer");

    container.innerHTML = `
        <div class="sb-loading-state">
            Loading schedules...
        </div>
    `;

    try {
        const result = await apiRequest(`${API_BASE}/`);

        billsCache = result.bills || [];
        billsLoadFailed = false;

        renderBills();

    } catch (error) {
        billsCache = [];
        billsLoadFailed = true;

        container.innerHTML = `
            <div class="sb-empty-state">
                ${escapeHTML(error.message)}
            </div>
        `;

        updateItemsMeta();
        updateOverviewCards();
    }
}


// ======================================================
// SEARCH AND FILTERS
// ======================================================

function getFilteredBills() {
    const searchTerm = (
        getElement("billSearch").value || ""
    ).trim().toLowerCase();

    const statusFilter = getElement("statusFilter").value;
    const typeFilter = getElement("typeFilter").value;

    return billsCache.filter(bill => {
        const searchableText = [
            bill.name,
            bill.category,
            bill.item_type,
            bill.frequency,
            bill.description
        ].filter(Boolean).join(" ").toLowerCase();

        const matchesSearch =
            !searchTerm || searchableText.includes(searchTerm);

        const matchesType =
            typeFilter === "all" || bill.item_type === typeFilter;

        const active = isBillActive(bill);

        let matchesStatus = true;

        if (statusFilter === "active") {
            matchesStatus = active;
        } else if (statusFilter === "paused") {
            matchesStatus = !active && bill.status === "paused";
        } else if (
            statusFilter === "overdue" ||
            statusFilter === "due_soon"
        ) {
            matchesStatus = active && bill.status === statusFilter;
        } else if (
            statusFilter === "cancelled" ||
            statusFilter === "ended" ||
            statusFilter === "completed"
        ) {
            matchesStatus = bill.status === statusFilter;
        }

        return matchesSearch && matchesType && matchesStatus;
    });
}


function updateItemsMeta() {
    const filtered = getFilteredBills();
    const activeCount = billsCache.filter(isBillActive).length;

    getElement("itemsCountLabel").textContent =
        `${filtered.length} ${filtered.length === 1 ? "item" : "items"}`;

    getElement("itemsActiveLabel").textContent =
        `${activeCount} active`;
}


function updateOverviewCards() {
    const subscriptionCount = getElement("overviewSubscriptionsCount");
    const billsCount = getElement("overviewBillsCount");
    const attentionCount = getElement("overviewAttentionCount");

    if (billsLoadFailed) {
        subscriptionCount.textContent = "—";
        billsCount.textContent = "—";
        attentionCount.textContent = "—";
        getElement("overviewSubscriptionsNote").textContent = "Unable to load schedules";
        getElement("overviewBillsNote").textContent = "Unable to load schedules";
        getElement("overviewAttentionNote").textContent = "Check your connection and refresh";
        return;
    }

    const activeBills = billsCache.filter(isBillActive);
    const subscriptions = activeBills.filter(
        bill => bill.item_type === "subscription"
    );
    const bills = activeBills.filter(
        bill => bill.item_type === "bill"
    );
    const overdueCount = activeBills.filter(
        bill => bill.status === "overdue"
    ).length;
    const dueSoonCount = activeBills.filter(
        bill => bill.status === "due_soon"
    ).length;

    subscriptionCount.textContent = subscriptions.length;
    billsCount.textContent = bills.length;
    attentionCount.textContent = overdueCount + dueSoonCount;

    getElement("overviewSubscriptionsNote").textContent =
        subscriptions.length === 1 ? "1 active service" : "Active services";
    getElement("overviewBillsNote").textContent =
        bills.length === 1 ? "1 active bill schedule" : "Active bill schedules";

    const attentionParts = [];
    if (overdueCount) {
        attentionParts.push(
            `${overdueCount} overdue`
        );
    }
    if (dueSoonCount) {
        attentionParts.push(
            `${dueSoonCount} due soon`
        );
    }

    getElement("overviewAttentionNote").textContent =
        attentionParts.length
            ? attentionParts.join(" · ")
            : "No payments need attention";
}


// ======================================================
// RENDER SCHEDULE CARDS
// ======================================================

function renderBills() {
    const container = getElement("billsContainer");
    const filteredBills = getFilteredBills();

    updateItemsMeta();
    updateOverviewCards();

    if (!filteredBills.length) {
        const hasBills = billsCache.length > 0;

        container.innerHTML = `
            <div class="sb-empty-state">

                <h5>
                    ${hasBills
                        ? "No matching schedules"
                        : "No subscriptions or bills yet"}
                </h5>

                <p>
                    ${hasBills
                        ? "Try changing your search or filters."
                        : "Add your first subscription or bill to start tracking payments."}
                </p>

            </div>
        `;

        return;
    }

    container.innerHTML = filteredBills.map(bill => {
        const active = isBillActive(bill);
        const cancelled = bill.status === "cancelled" || Boolean(bill.cancelled_at);
        const status = cancelled
            ? (bill.item_type === "subscription" ? "cancelled" : "ended")
            : bill.status === "completed"
                ? "completed"
                : active ? getStatusClass(bill.status) : "paused";
        const timingLabel = getDueTimingLabel(bill);
        const badgeLabel = timingLabel === "Due today"
            ? "Due today"
            : readableStatus(status);
        const id = Number(bill.id);
        const typeLabel = bill.item_type === "subscription" ? "Subscription" : "Bill";
        const iconClass = getBillIconClass(bill);
        const frequencyLabel = String(bill.frequency || "—")
            .replace(/_/g, " ")
            .replace(/\b\w/g, character => character.toUpperCase());

        return [
            '<div class="sb-card-column">',
            '<article class="sb-bill-card">',
            '<div class="sb-bill-primary">',
                '<div class="sb-bill-card-top">',
                    '<div class="sb-bill-identity">',
                        '<div class="sb-bill-icon" aria-hidden="true"><i class="bi ' + iconClass + '"></i></div>',
                        '<div class="sb-bill-title-wrap">',
                            '<h3 class="sb-bill-name" title="' + escapeHTML(bill.name) + '">' + escapeHTML(bill.name) + '</h3>',
                            '<span class="sb-bill-category">' + escapeHTML(bill.category || "Uncategorized") + '</span>',
                        '</div>',
                    '</div>',
                    '<span class="sb-status-badge status-' + status + '">' + escapeHTML(badgeLabel) + '</span>',
                '</div>',
                '<div class="sb-bill-financials">',
                    '<strong class="sb-bill-amount">' + formatCurrency(bill.expected_amount) + '</strong>',
                    '<span class="sb-bill-meta"><i class="bi bi-arrow-repeat" aria-hidden="true"></i>' + escapeHTML(frequencyLabel) + " · " + typeLabel + '</span>',
                '</div>',
                bill.description ? '<p class="sb-bill-description">' + escapeHTML(bill.description) + '</p>' : "",
            '</div>',
            '<div class="sb-bill-due-block">',
                '<span class="sb-bill-due-label"><i class="bi bi-calendar-event" aria-hidden="true"></i>Next payment</span>',
                '<strong class="sb-bill-due-date">' + formatDate(bill.next_due_date) + '</strong>',
                '<span class="sb-bill-due-caption status-' + status + '">' + escapeHTML(timingLabel) + '</span>',
            '</div>',
            '<div class="sb-bill-footer">',
                '<div class="sb-bill-actions">',
                    active ? '<button type="button" class="btn sb-btn-primary" onclick="openPaymentModal(' + id + ')" aria-label="Record payment for ' + escapeHTML(bill.name) + '">Pay</button>' : "",
                    '<button type="button" class="btn sb-btn-outline" onclick="openEditModal(' + id + ')" aria-label="Edit ' + escapeHTML(bill.name) + '">Edit</button>',
                    '<button type="button" class="btn sb-btn-light" onclick="viewPaymentHistory(' + id + ')" aria-label="View payment history for ' + escapeHTML(bill.name) + '">History</button>',
                '</div>',
                '<div class="dropdown">',
                    '<button type="button" class="btn sb-more-button" data-bs-toggle="dropdown" aria-expanded="false" aria-label="More actions for ' + escapeHTML(bill.name) + '">More <i class="bi bi-chevron-down" aria-hidden="true"></i></button>',
                    '<ul class="dropdown-menu dropdown-menu-end">',
                        cancelled
                            ? '<li><span class="dropdown-item-text text-muted">' + (bill.item_type === "subscription" ? "Subscription cancelled" : "Bill schedule ended") + '</span></li>'
                            : '<li><button type="button" class="dropdown-item" onclick="toggleBillStatus(' + id + ', ' + (!active) + ')">' + (active ? "Pause" : "Resume") + '</button></li>' +
                              '<li><button type="button" class="dropdown-item text-danger" onclick="cancelBill(' + id + ')">' + (bill.item_type === "subscription" ? "Cancel subscription" : "Mark as ended") + '</button></li>',
                        '<li><hr class="dropdown-divider"></li>',
                        '<li><button type="button" class="dropdown-item text-danger" onclick="deleteBill(' + id + ')">Delete</button></li>',
                    '</ul>',
                '</div>',
            '</div>',
            '</article>',
            '</div>'
        ].join("");
    }).join("");
}


// ======================================================
// LOAD REMINDERS
// ======================================================

async function loadReminders() {
    const container = getElement("remindersContainer");

    container.innerHTML = `
        <p class="sb-muted">Loading reminders...</p>
    `;

    try {
        const result = await apiRequest(`${API_BASE}/reminders`);
        const reminders = result.reminders || [];

        if (!reminders.length) {
            container.innerHTML = `
                <div class="sb-reminder-empty">
                    No upcoming or overdue payments. You're all caught up.
                </div>
            `;

            return;
        }

        container.innerHTML = reminders.map(item => {
            const bill = item.bill;
            const days = Number(item.days_until_due);
            const overdue = item.status === "overdue";
            const dueToday = days === 0;

            const urgency = overdue
                ? "overdue"
                : dueToday
                    ? "due_today"
                    : "due_soon";

            const statusLabel = overdue
                ? "Overdue"
                : dueToday
                    ? "Due today"
                    : "Due soon";

            const dueText = overdue
                ? `Overdue by ${Math.abs(days)} ${Math.abs(days) === 1 ? "day" : "days"}`
                : dueToday
                    ? "Due today"
                    : days === 1
                        ? "Due tomorrow"
                        : `Due in ${days} days`;

            const reminderIcon = overdue
                ? "bi-exclamation-lg"
                : dueToday
                    ? "bi-calendar-event"
                    : "bi-clock";

            return `
                <article class="sb-reminder-row reminder-${urgency}">
                    <div class="sb-reminder-main">
                        <div class="sb-reminder-icon" aria-hidden="true">
                            <i class="bi ${reminderIcon}"></i>
                        </div>

                        <div class="sb-reminder-info">
                            <div class="sb-reminder-titleline">
                                <strong>${escapeHTML(bill.name)}</strong>
                                <span class="sb-status-badge status-${urgency}">
                                    ${statusLabel}
                                </span>
                            </div>

                            <span class="sb-reminder-due">
                                ${escapeHTML(dueText)} · ${formatDate(bill.next_due_date)}
                            </span>
                        </div>
                    </div>

                    <div class="sb-reminder-right">
                        <strong>${formatCurrency(bill.expected_amount)}</strong>
                        <button
                            type="button"
                            class="btn sb-btn-primary"
                            onclick="openPaymentModal(${Number(bill.id)})"
                            aria-label="Record payment for ${escapeHTML(bill.name)}"
                        >
                            Pay
                        </button>
                    </div>
                </article>
            `;
        }).join("");

    } catch (error) {
        container.innerHTML = `
            <p class="text-danger mb-0">
                ${escapeHTML(error.message)}
            </p>
        `;
    }
}


// ======================================================
// CREATE AND EDIT
// ======================================================

function openCreateModal() {
    getElement("billForm").reset();

    getElement("billId").value = "";

    getElement("billModalTitle").textContent =
        "Add Subscription / Bill";

    getElement("startDate").value = getTodayDate();

    getElement("saveBillButton").textContent = "Save schedule";

    billModal.show();
}


function openEditModal(billId) {
    const bill = billsCache.find(
        item => Number(item.id) === Number(billId)
    );

    if (!bill) {
        showAlert("Unable to find this schedule.", "danger");
        return;
    }

    getElement("billId").value = bill.id;
    getElement("billName").value = bill.name || "";
    getElement("itemType").value = bill.item_type || "bill";
    getElement("expectedAmount").value = bill.expected_amount ?? "";
    getElement("categoryId").value = bill.category_id ?? "";
    getElement("frequency").value = bill.frequency || "monthly";
    getElement("startDate").value = bill.start_date || "";
    getElement("endDate").value = bill.end_date || "";
    getElement("reminderDays").value = bill.reminder_days ?? 3;
    getElement("billDescription").value = bill.description || "";

    getElement("billModalTitle").textContent =
        "Edit Subscription / Bill";

    getElement("saveBillButton").textContent = "Update schedule";

    billModal.show();
}


async function handleBillFormSubmit(event) {
    event.preventDefault();

    const billId = getElement("billId").value;

    const payload = {
        name: getElement("billName").value.trim(),
        item_type: getElement("itemType").value,
        expected_amount: getElement("expectedAmount").value,
        category_id: getElement("categoryId").value,
        frequency: getElement("frequency").value,
        start_date: getElement("startDate").value,
        end_date: getElement("endDate").value || null,
        reminder_days: Number(getElement("reminderDays").value),
        description: getElement("billDescription").value.trim()
    };

    const button = getElement("saveBillButton");
    const originalText = button.textContent;

    button.disabled = true;
    button.textContent = "Saving...";

    try {
        const result = await apiRequest(
            billId
                ? `${API_BASE}/${billId}`
                : `${API_BASE}/`,
            {
                method: billId ? "PUT" : "POST",
                body: JSON.stringify(payload)
            }
        );

        billModal.hide();

        showAlert(
            result.message || "Schedule saved successfully."
        );

        await refreshDashboard();

    } catch (error) {
        showAlert(error.message, "danger");

    } finally {
        button.disabled = false;
        button.textContent = originalText;
    }
}


// ======================================================
// RECORD PAYMENT
// ======================================================

function openPaymentModal(billId) {
    const bill = billsCache.find(
        item => Number(item.id) === Number(billId)
    );

    if (!bill) {
        showAlert("Unable to find this schedule.", "danger");
        return;
    }

    if (!isBillActive(bill)) {
        showAlert(
            "Resume this schedule before recording a payment.",
            "warning"
        );
        return;
    }

    getElement("paymentBillId").value = bill.id;
    getElement("paymentDueDate").value = bill.next_due_date;

    getElement("paymentBillName").textContent =
        `${bill.name} · Expected ${formatCurrency(bill.expected_amount)}`;

    getElement("paymentAmount").value = bill.expected_amount;
    getElement("paymentDate").value = getTodayDate();
    getElement("paymentNotes").value = "";

    paymentModal.show();
}


async function handlePaymentFormSubmit(event) {
    event.preventDefault();

    const billId = getElement("paymentBillId").value;

    const payload = {
        amount: getElement("paymentAmount").value,
        payment_date: getElement("paymentDate").value,
        due_date: getElement("paymentDueDate").value,
        payment_method: getElement("paymentMethod").value,
        notes: getElement("paymentNotes").value.trim()
    };

    const button = getElement("confirmPaymentButton");
    const originalText = button.textContent;

    button.disabled = true;
    button.textContent = "Processing...";

    try {
        const result = await apiRequest(
            `${API_BASE}/${billId}/payments`,
            {
                method: "POST",
                body: JSON.stringify(payload)
            }
        );

        paymentModal.hide();

        showAlert(
            result.message || "Payment recorded successfully."
        );

        await refreshDashboard();

    } catch (error) {
        showAlert(error.message, "danger");

    } finally {
        button.disabled = false;
        button.textContent = originalText;
    }
}


// ======================================================
// CONFIRMATION MODAL
// ======================================================

function resolveConfirmation(value) {
    if (!pendingConfirmation) return;

    const resolve = pendingConfirmation;
    pendingConfirmation = null;

    resolve(value);
}


function confirmAction({
    title = "Confirm action",
    message = "Are you sure you want to continue?",
    confirmText = "Confirm",
    confirmStyle = "primary"
} = {}) {
    return new Promise(resolve => {
        // Reset the information-popup layout.
        const cancelButton = getElement("confirmActionModal").querySelector(
            '.modal-footer [data-bs-dismiss="modal"]'
        );

        cancelButton.hidden = false;
        cancelButton.textContent = "Cancel";

        // Resolve any previous pending confirmation.
        if (pendingConfirmation) {
            pendingConfirmation(false);
        }

        pendingConfirmation = resolve;

        getElement("confirmActionTitle").textContent = title;
        getElement("confirmActionMessage").textContent = message;

        const button = getElement("confirmActionButton");

        button.textContent = confirmText;

        button.className = confirmStyle === "danger"
            ? "btn btn-danger"
            : "btn sb-btn-primary";

        confirmActionModal.show();
    });
}


// ======================================================
// INFORMATION POPUP
// ======================================================

async function showInfoPopup(title, message) {
    const modalElement = getElement("confirmActionModal");

    const cancelButton = modalElement.querySelector(
        '.modal-footer [data-bs-dismiss="modal"]'
    );

    const confirmButton = getElement("confirmActionButton");

    // Hide Cancel. This popup only needs an Okay button.
    cancelButton.hidden = true;

    getElement("confirmActionTitle").textContent = title;
    getElement("confirmActionMessage").textContent = message;

    confirmButton.textContent = "Okay";
    confirmButton.className = "btn sb-btn-primary";

    await new Promise(resolve => {
        if (pendingConfirmation) {
            pendingConfirmation(false);
        }

        pendingConfirmation = resolve;

        confirmActionModal.show();
    });

    // Restore the normal confirmation modal layout.
    cancelButton.hidden = false;
    cancelButton.textContent = "Cancel";
}


// ======================================================
// PAUSE AND RESUME
// ======================================================

async function toggleBillStatus(billId, isActive) {
    const confirmed = await confirmAction({
        title: isActive ? "Resume schedule?" : "Pause schedule?",

        message: isActive
            ? "This schedule will become active and its reminders will resume."
            : "This schedule will be paused. You can resume it later.",

        confirmText: isActive ? "Resume" : "Pause",
        confirmStyle: "primary"
    });

    if (!confirmed) return;

    try {
        const result = await apiRequest(
            `${API_BASE}/${billId}/status`,
            {
                method: "PATCH",
                body: JSON.stringify({
                    is_active: isActive
                })
            }
        );

        showAlert(
            result.message ||
            `Schedule ${isActive ? "resumed" : "paused"} successfully.`
        );

        await refreshDashboard();

    } catch (error) {
        showAlert(error.message, "danger");
    }
}


async function cancelBill(billId) {
    const bill = billsCache.find(item => Number(item.id) === Number(billId));
    if (!bill || bill.status === "cancelled" || bill.cancelled_at) return;

    const isSubscription = bill.item_type === "subscription";
    const actionLabel = isSubscription ? "Cancel subscription" : "End bill schedule";

    const confirmed = await confirmAction({
        title: isSubscription ? "Cancel this subscription?" : "End this bill schedule?",
        message: isSubscription
            ? "Future reminders and payments will stop. All previous payment history and ledger entries will be kept."
            : "This bill schedule will stop. All previous payment history and ledger entries will be kept.",
        confirmText: isSubscription ? "Cancel subscription" : "End schedule",
        confirmStyle: "danger"
    });

    if (!confirmed) return;

    try {
        const result = await apiRequest(`${API_BASE}/${billId}/cancel`, {
            method: "PATCH"
        });
        showAlert(result.message || actionLabel + " completed. Payment history was preserved.");
        await refreshDashboard();
    } catch (error) {
        showAlert(error.message, "danger");
    }
}


// ======================================================
// DELETE SUBSCRIPTION / BILL
// ======================================================

async function deleteBill(billId) {
    try {
        // First check whether this schedule has payment history.
        const history = await apiRequest(
            `${API_BASE}/${billId}/payments`
        );

        const payments = history.payments || [];

        // Do not attempt deletion if payment records exist.
        if (payments.length > 0) {
            await showInfoPopup(
                "Cannot delete this schedule",
                "This schedule has payment history and cannot be deleted. Cancel it to stop future reminders while preserving payment history."
            );

            return;
        }

        // No payment history: ask for confirmation.
        const confirmed = await confirmAction({
            title: "Delete this schedule?",
            message:
                "Are you sure you want to permanently delete this schedule?",
            confirmText: "Delete schedule",
            confirmStyle: "danger"
        });

        if (!confirmed) return;

        const result = await apiRequest(
            `${API_BASE}/${billId}`,
            {
                method: "DELETE"
            }
        );

        showAlert(
            result.message || "Schedule deleted successfully."
        );

        await refreshDashboard();

    } catch (error) {
        // Also handle backend rejection in case payment history
        // was added after the initial history check.
        if (/payment history|cannot be deleted/i.test(error.message)) {
            await showInfoPopup(
                "Cannot delete this schedule",
                "This schedule has payment history and cannot be deleted. Cancel it to stop future reminders while preserving payment history."
            );
        } else {
            showAlert(error.message, "danger");
        }
    }
}


// ======================================================
// RECENT PAYMENT HISTORY
// ======================================================

async function loadPaymentHistory() {
    const tbody = getElement("paymentHistoryBody");

    tbody.innerHTML = `
        <tr>
            <td colspan="3" class="text-center sb-muted py-3">
                Loading...
            </td>
        </tr>
    `;

    try {
        const result = await apiRequest(
            `${API_BASE}/payments/history`
        );

        const payments = result.payments || [];

        if (!payments.length) {
            tbody.innerHTML = `
                <tr>
                    <td colspan="3" class="text-center sb-muted py-3">
                        No payments recorded yet.
                    </td>
                </tr>
            `;

            return;
        }

        tbody.innerHTML = payments.slice(0, 10).map(payment => {
            const bill = billsCache.find(
                item =>
                    Number(item.id) ===
                    Number(payment.subscription_bill_id)
            );

            const name = bill
                ? bill.name
                : "Subscription / Bill";

            return `
                <tr>

                    <td>
                        <span class="sb-history-name">
                            ${escapeHTML(name)}
                        </span>

                        <span class="sb-history-method">
                            ${escapeHTML(payment.payment_method || "—")}
                        </span>
                    </td>

                    <td class="sb-history-amount">
                        ${formatCurrency(payment.amount)}
                    </td>

                    <td>
                        ${formatDate(payment.payment_date)}
                    </td>

                </tr>
            `;
        }).join("");

    } catch (error) {
        tbody.innerHTML = `
            <tr>
                <td colspan="3" class="text-center text-danger py-3">
                    ${escapeHTML(error.message)}
                </td>
            </tr>
        `;
    }
}


// ======================================================
// INDIVIDUAL PAYMENT HISTORY
// ======================================================

async function viewPaymentHistory(billId) {
    const bill = billsCache.find(
        item => Number(item.id) === Number(billId)
    );

    getElement("billHistoryTitle").textContent = bill
        ? `Payment history · ${bill.name}`
        : "Payment history";

    const container = getElement("billHistoryContainer");

    container.innerHTML = `
        <p class="text-muted mb-0">Loading payment history...</p>
    `;

    billHistoryModal.show();

    try {
        const result = await apiRequest(
            `${API_BASE}/${billId}/payments`
        );

        const payments = result.payments || [];

        if (!payments.length) {
            container.innerHTML = `
                <div class="text-center text-muted py-4">
                    No payments recorded for this schedule yet.
                </div>
            `;

            return;
        }

        container.innerHTML = `
            <div class="table-responsive">

                <table class="table sb-history-modal-table align-middle mb-0">

                    <thead>
                        <tr>
                            <th>Due date</th>
                            <th>Payment date</th>
                            <th>Amount</th>
                            <th>Method</th>
                            <th>Notes</th>
                        </tr>
                    </thead>

                    <tbody>
                        ${payments.map(payment => `
                            <tr>
                                <td>${formatDate(payment.due_date)}</td>
                                <td>${formatDate(payment.payment_date)}</td>

                                <td class="fw-semibold">
                                    ${formatCurrency(payment.amount)}
                                </td>

                                <td>
                                    ${escapeHTML(payment.payment_method || "—")}
                                </td>

                                <td>
                                    ${escapeHTML(payment.notes || "—")}
                                </td>
                            </tr>
                        `).join("")}
                    </tbody>

                </table>

            </div>
        `;

    } catch (error) {
        container.innerHTML = `
            <div class="alert alert-danger mb-0">
                ${escapeHTML(error.message)}
            </div>
        `;
    }
}


// ======================================================
// REFRESH DASHBOARD
// ======================================================

async function refreshDashboard() {
    await loadBills();

    await Promise.all([
        loadReminders(),
        loadPaymentHistory()
    ]);
}


// ======================================================
// INITIALIZATION
// ======================================================

function initializeSubscriptionBillsPage() {
    billModal = bootstrap.Modal.getOrCreateInstance(
        getElement("billModal")
    );

    paymentModal = bootstrap.Modal.getOrCreateInstance(
        getElement("paymentModal")
    );

    billHistoryModal = bootstrap.Modal.getOrCreateInstance(
        getElement("billHistoryModal")
    );

    confirmActionModal = bootstrap.Modal.getOrCreateInstance(
        getElement("confirmActionModal")
    );


    // Form submissions.
    getElement("billForm").addEventListener(
        "submit",
        handleBillFormSubmit
    );

    getElement("paymentForm").addEventListener(
        "submit",
        handlePaymentFormSubmit
    );


    // Search and filters.
    getElement("billSearch").addEventListener(
        "input",
        renderBills
    );

    getElement("typeFilter").addEventListener(
        "change",
        renderBills
    );

    getElement("statusFilter").addEventListener(
        "change",
        renderBills
    );


    // Confirmation modal: clicking the main button confirms.
    getElement("confirmActionButton").addEventListener("click", () => {
        resolveConfirmation(true);
        confirmActionModal.hide();
    });


    // Closing the modal without confirming resolves as Cancel.
    getElement("confirmActionModal").addEventListener(
        "hidden.bs.modal",
        () => {
            resolveConfirmation(false);
        }
    );


    // Load initial page data.
    refreshDashboard();
}


// ======================================================
// GLOBAL FUNCTIONS USED BY HTML
// ======================================================

window.openCreateModal = openCreateModal;
window.openEditModal = openEditModal;
window.openPaymentModal = openPaymentModal;

window.loadBills = loadBills;
window.loadReminders = loadReminders;
window.loadPaymentHistory = loadPaymentHistory;

window.viewPaymentHistory = viewPaymentHistory;
window.toggleBillStatus = toggleBillStatus;
window.cancelBill = cancelBill;
window.deleteBill = deleteBill;

window.refreshDashboard = refreshDashboard;


// ======================================================
// START
// ======================================================

if (document.readyState === "loading") {
    document.addEventListener(
        "DOMContentLoaded",
        initializeSubscriptionBillsPage
    );
} else {
    initializeSubscriptionBillsPage();
}
