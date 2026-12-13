
"use strict";

// -----------------------------------------------------
// CONFIGURATION AND INITIAL DATA
// -----------------------------------------------------

const API_BASE = "/financial-goals";

let financialGoals = [];
let activeGoalFilter = "all";

let goalModal;
let contributionModal;
let historyModal;
let deleteGoalModal;

let pendingDeleteGoalId = null;


// -----------------------------------------------------
// INITIALIZE THE PAGE
// -----------------------------------------------------

function initializeFinancialGoalsPage() {
    const goalsDataElement = document.getElementById("financial-goals-data");

    if (goalsDataElement) {
        try {
            financialGoals = JSON.parse(goalsDataElement.textContent || "[]");
        } catch (error) {
            console.error("Could not read initial financial goals data:", error);
            financialGoals = [];
        }
    }

    if (!Array.isArray(financialGoals)) {
        financialGoals = [];
    }

    if (!window.bootstrap || !window.bootstrap.Modal) {
        console.error(
            "Bootstrap JavaScript is not available. " +
            "Load financial_goals.js after the Bootstrap bundle."
        );
        return;
    }

    goalModal = new window.bootstrap.Modal(
        document.getElementById("goalModal")
    );

    contributionModal = new window.bootstrap.Modal(
        document.getElementById("contributionModal")
    );

    historyModal = new window.bootstrap.Modal(
        document.getElementById("historyModal")
    );

    deleteGoalModal = new window.bootstrap.Modal(
        document.getElementById("deleteGoalModal")
    );

    document.getElementById("goalForm").addEventListener(
        "submit",
        handleGoalFormSubmit
    );

    document.getElementById("contributionForm").addEventListener(
        "submit",
        handleContributionFormSubmit
    );

    document.getElementById("goalFilter").addEventListener(
        "change",
        function (event) {
            activeGoalFilter = event.target.value;
            renderGoals();
        }
    );

    document.getElementById("confirmDeleteGoalButton").addEventListener(
        "click",
        confirmDeleteGoal
    );

    document.getElementById("deleteGoalModal").addEventListener(
        "hidden.bs.modal",
        function () {
            pendingDeleteGoalId = null;

            const deleteButton = document.getElementById(
                "confirmDeleteGoalButton"
            );

            deleteButton.disabled = false;
            deleteButton.textContent = "Delete Goal";
        }
    );

    updateOverview();
    renderGoals();
}


// -----------------------------------------------------
// CURRENCY AND DATE HELPERS
// -----------------------------------------------------

function formatCurrency(amount) {
    const numericAmount = Number(amount || 0);

    return new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR",
        minimumFractionDigits: 2
    }).format(Number.isFinite(numericAmount) ? numericAmount : 0);
}


function getLocalDateString() {
    const now = new Date();
    const offset = now.getTimezoneOffset() * 60000;

    return new Date(now.getTime() - offset)
        .toISOString()
        .split("T")[0];
}


// -----------------------------------------------------
// HTML ESCAPING
// -----------------------------------------------------

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, character => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[character]);
}


// -----------------------------------------------------
// ALERTS
// -----------------------------------------------------

function showAlert(message, type = "success") {
    const container = document.getElementById("alertContainer");

    if (!container) {
        console.error(message);
        return;
    }

    container.innerHTML = `
        <div class="alert alert-${type} alert-dismissible fade show"
             role="alert">
            ${escapeHTML(message)}
            <button
                type="button"
                class="btn-close"
                data-bs-dismiss="alert"
                aria-label="Close">
            </button>
        </div>
    `;

    window.scrollTo({
        top: 0,
        behavior: "smooth"
    });
}


// -----------------------------------------------------
// API REQUEST HELPER
// -----------------------------------------------------

async function apiRequest(url, options = {}) {
    const response = await fetch(url, {
        ...options,
        headers: {
            "Content-Type": "application/json",
            ...options.headers
        }
    });

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
        throw new Error(
            data.error || "Something went wrong. Please try again."
        );
    }

    return data;
}


// -----------------------------------------------------
// LOAD GOALS
// -----------------------------------------------------

async function loadGoals() {
    try {
        const data = await apiRequest(`${API_BASE}/`);

        financialGoals = Array.isArray(data.goals) ? data.goals : [];

        updateOverview();
        renderGoals();

    } catch (error) {
        showAlert(error.message, "danger");
    }
}


// -----------------------------------------------------
// UPDATE OVERVIEW
// -----------------------------------------------------

function updateOverview() {
    const totalGoals = financialGoals.length;

    const totalSaved = financialGoals.reduce(
        (total, goal) => total + Number(goal.saved_amount || 0),
        0
    );

    const completedGoals = financialGoals.filter(
        goal => goal.is_completed
    ).length;

    const activeGoals = financialGoals.filter(
        goal => !goal.is_completed && !goal.is_overdue
    ).length;

    document.getElementById("totalGoals").textContent = totalGoals;

    document.getElementById("totalSaved").textContent =
        formatCurrency(totalSaved);

    document.getElementById("activeGoals").textContent = activeGoals;

    document.getElementById("completedGoals").textContent =
        completedGoals;

    const goalCountLabel = document.getElementById("goalCountLabel");

    if (goalCountLabel) {
        goalCountLabel.textContent =
            `${totalGoals} goal${totalGoals === 1 ? "" : "s"}`;
    }

    renderOverallProgress();
    updateOverdueGoalsSummary();
}


// -----------------------------------------------------
// OVERALL SAVINGS PROGRESS
// -----------------------------------------------------

function renderOverallProgress() {
    const section = document.getElementById("overallSavingsProgress");

    if (!section) {
        return;
    }

    if (!financialGoals.length) {
        section.hidden = true;
        section.innerHTML = "";
        return;
    }

    const totalTarget = financialGoals.reduce(
        (total, goal) => total + Number(goal.target_amount || 0),
        0
    );

    const totalSaved = financialGoals.reduce(
        (total, goal) => total + Number(goal.saved_amount || 0),
        0
    );

    const remaining = Math.max(totalTarget - totalSaved, 0);
    const percentage = totalTarget > 0
        ? Math.min((totalSaved / totalTarget) * 100, 100)
        : 0;

    section.hidden = false;
    section.innerHTML = `
        <div class="overall-savings-panel">
            <div class="overall-savings-heading">
                <div>
                    <span class="overall-savings-eyebrow">THE BIG PICTURE</span>
                    <h2>Overall savings progress</h2>
                    <p>See how all your goals are moving forward together.</p>
                </div>
                <div class="overall-savings-percentage">
                    <strong>${percentage.toFixed(1)}%</strong>
                    <span>funded overall</span>
                </div>
            </div>

            <div
                class="overall-savings-track"
                role="progressbar"
                aria-label="Overall savings progress"
                aria-valuenow="${percentage.toFixed(1)}"
                aria-valuemin="0"
                aria-valuemax="100">
                <div
                    class="overall-savings-fill"
                    style="width: ${percentage}%">
                </div>
            </div>

            <div class="overall-savings-breakdown">
                <div>
                    <span>Total saved</span>
                    <strong>${formatCurrency(totalSaved)}</strong>
                </div>
                <div>
                    <span>Total target</span>
                    <strong>${formatCurrency(totalTarget)}</strong>
                </div>
                <div>
                    <span>Still to save</span>
                    <strong>${formatCurrency(remaining)}</strong>
                </div>
            </div>
        </div>
    `;
}


// -----------------------------------------------------
// OVERDUE GOAL SUMMARY
// -----------------------------------------------------

function updateOverdueGoalsSummary() {
    const summary = document.getElementById("overdueGoalsSummary");

    if (!summary) {
        return;
    }

    const overdueCount = financialGoals.filter(
        goal => goal.is_overdue && !goal.is_completed
    ).length;

    summary.hidden = overdueCount === 0;
    summary.textContent = overdueCount
        ? ` • ${overdueCount} overdue`
        : "";
}


// -----------------------------------------------------
// GOAL DEADLINE DISPLAY
// -----------------------------------------------------

function getGoalDeadlineInfo(goal) {
    if (!goal.target_date) {
        return {
            message: "No deadline set",
            date: "Add a target date when you're ready",
            tone: "muted"
        };
    }

    const parts = goal.target_date.split("-").map(Number);
    const target = new Date(parts[0], parts[1] - 1, parts[2]);
    target.setHours(0, 0, 0, 0);

    const today = new Date();
    today.setHours(0, 0, 0, 0);

    const dayDifference = Math.round(
        (target.getTime() - today.getTime()) / 86400000
    );

    const formattedDate = new Intl.DateTimeFormat("en-IN", {
        day: "numeric",
        month: "short",
        year: "numeric"
    }).format(target);

    if (goal.is_completed) {
        return {
            message: "Goal completed",
            date: formattedDate,
            tone: "success"
        };
    }

    if (goal.is_overdue || dayDifference < 0) {
        const overdueDays = Math.max(1, Math.abs(dayDifference));
        return {
            message: `Overdue by ${overdueDays} day${overdueDays === 1 ? "" : "s"}`,
            date: formattedDate,
            tone: "danger"
        };
    }

    if (dayDifference === 0) {
        return {
            message: "Due today",
            date: formattedDate,
            tone: "warning"
        };
    }

    if (dayDifference <= 7) {
        return {
            message: `${dayDifference} day${dayDifference === 1 ? "" : "s"} left`,
            date: formattedDate,
            tone: "warning"
        };
    }

    return {
        message: `${dayDifference} days left`,
        date: formattedDate,
        tone: "normal"
    };
}


// -----------------------------------------------------
// FILTER GOALS
// -----------------------------------------------------

function getFilteredGoals() {
    if (activeGoalFilter === "active") {
        return financialGoals.filter(
            goal => !goal.is_completed && !goal.is_overdue
        );
    }

    if (activeGoalFilter === "completed") {
        return financialGoals.filter(
            goal => goal.is_completed
        );
    }

    if (activeGoalFilter === "overdue") {
        return financialGoals.filter(
            goal => goal.is_overdue && !goal.is_completed
        );
    }

    return financialGoals;
}


// -----------------------------------------------------
// RENDER GOALS
// -----------------------------------------------------

function renderGoals() {
    const container = document.getElementById("goalsContainer");
    const filteredGoals = getFilteredGoals();

    if (!container) {
        return;
    }

    if (!financialGoals.length) {
        container.innerHTML = `
            <div class="col-12">
                <div class="empty-state">
                    <div class="empty-state-icon" aria-hidden="true">
                        <i class="bi bi-bullseye"></i>
                    </div>
                    <span class="empty-state-eyebrow">YOUR NEXT MILESTONE</span>
                    <h4>Your savings journey starts here</h4>
                    <p>
                        Give your next big plan a target. Create a goal, add
                        savings as you go, and watch your progress grow.
                    </p>
                    <button
                        class="btn btn-primary"
                        data-bs-toggle="modal"
                        data-bs-target="#goalModal"
                        onclick="openCreateGoalModal()">
                        <i class="bi bi-plus-lg" aria-hidden="true"></i>
                        Create Your First Goal
                    </button>
                    <span class="empty-state-footnote">You can update your target and contributions anytime.</span>
                </div>
            </div>
        `;
        return;
    }

    if (!filteredGoals.length) {
        const messages = {
            active: "You don't have any active goals right now.",
            completed: "You haven't completed any goals yet.",
            overdue: "You don't have any overdue goals."
        };

        container.innerHTML = `
            <div class="col-12">
                <div class="empty-state">
                    <h4>No goals found</h4>
                    <p>
                        ${escapeHTML(
                            messages[activeGoalFilter] || "No goals found."
                        )}
                    </p>
                </div>
            </div>
        `;
        return;
    }

    container.innerHTML = filteredGoals.map(goal => {
        const percentage = Math.min(
            Math.max(Number(goal.progress_percentage || 0), 0),
            100
        );

        let statusBadge = "";

        if (goal.is_completed) {
            statusBadge = `
                <span class="badge bg-success">Completed</span>
            `;
        } else if (goal.is_overdue) {
            statusBadge = `
                <span class="badge bg-danger">Overdue</span>
            `;
        } else {
            statusBadge = `
                <span class="badge bg-primary">In Progress</span>
            `;
        }

        const deadline = getGoalDeadlineInfo(goal);
        const monthlyRequirement =
            goal.monthly_savings_required !== null &&
            goal.monthly_savings_required !== undefined
                ? `
                    <div class="goal-monthly-hint">
                        <i class="bi bi-calendar-check" aria-hidden="true"></i>
                        Monthly savings needed:
                        <strong>${formatCurrency(goal.monthly_savings_required)}</strong>
                    </div>
                `
                : "";

        return `
            <div class="col-md-6 col-xl-4 d-flex">
                <article class="card goal-card w-100">
                    <div class="card-body">
                        <div class="goal-card-heading">
                            <div class="goal-card-title">
                                <span class="goal-card-eyebrow">SAVINGS GOAL</span>
                                <h5>${escapeHTML(goal.name)}</h5>
                            </div>
                            ${statusBadge}
                        </div>

                        <p class="goal-description">
                            ${escapeHTML(goal.description || "A little progress adds up. Keep building toward this goal.")}
                        </p>

                        <div class="goal-savings-summary">
                            <div class="goal-saved-amount">
                                <span class="goal-field-label">Saved so far</span>
                                <strong>${formatCurrency(goal.saved_amount)}</strong>
                            </div>
                            <div class="goal-target-amount">
                                <span class="goal-field-label">Target amount</span>
                                <strong>${formatCurrency(goal.target_amount)}</strong>
                            </div>
                        </div>

                        <div class="goal-progress-heading">
                            <span>Goal progress</span>
                            <strong>${percentage.toFixed(1)}%</strong>
                        </div>

                        <div
                            class="progress goal-progress"
                            role="progressbar"
                            aria-label="Progress for ${escapeHTML(goal.name)}"
                            aria-valuenow="${percentage}"
                            aria-valuemin="0"
                            aria-valuemax="100">
                            <div
                                class="progress-bar ${goal.is_completed ? "bg-success" : ""}"
                                style="width: ${percentage}%">
                            </div>
                        </div>

                        <div class="goal-details-grid">
                            <div class="goal-detail-item">
                                <span>Still to save</span>
                                <strong>${formatCurrency(goal.remaining_amount)}</strong>
                            </div>
                            <div class="goal-detail-item goal-deadline goal-deadline-${deadline.tone}">
                                <span>Deadline</span>
                                <strong>${escapeHTML(deadline.message)}</strong>
                                <small>${escapeHTML(deadline.date)}</small>
                            </div>
                        </div>

                        ${monthlyRequirement}

                        <div class="goal-actions">
                            ${
                                !goal.is_completed
                                    ? `
                                        <button
                                            class="btn btn-success btn-sm"
                                            onclick="openContributionModal(${Number(goal.id)})">
                                            <i class="bi bi-plus-lg" aria-hidden="true"></i>
                                            Add Savings
                                        </button>
                                    `
                                    : ""
                            }

                            <button
                                class="btn btn-outline-primary btn-sm"
                                onclick="viewContributionHistory(${Number(goal.id)})">
                                <i class="bi bi-clock-history" aria-hidden="true"></i>
                                History
                            </button>

                            <button
                                class="btn btn-outline-secondary btn-sm"
                                onclick="editGoal(${Number(goal.id)})">
                                <i class="bi bi-pencil" aria-hidden="true"></i>
                                Edit
                            </button>

                            <button
                                class="btn btn-outline-danger btn-sm"
                                onclick="deleteGoal(${Number(goal.id)})">
                                <i class="bi bi-trash3" aria-hidden="true"></i>
                                Delete
                            </button>
                        </div>
                    </div>
                </article>
            </div>
        `;
    }).join("");
}


// -----------------------------------------------------
// CREATE GOAL MODAL
// -----------------------------------------------------

function openCreateGoalModal() {
    document.getElementById("goalForm").reset();
    document.getElementById("goalId").value = "";

    document.getElementById("goalModalTitle").textContent =
        "Create Financial Goal";

    document.getElementById("saveGoalButton").textContent =
        "Save Goal";

    document.getElementById("goalFormError").classList.add("d-none");
}


// -----------------------------------------------------
// CREATE / UPDATE GOAL
// -----------------------------------------------------

async function handleGoalFormSubmit(event) {
    event.preventDefault();

    const goalId = document.getElementById("goalId").value;

    const payload = {
        name: document.getElementById("goalName").value.trim(),
        description: document.getElementById("goalDescription").value.trim(),
        target_amount: document.getElementById("targetAmount").value,
        target_date: document.getElementById("targetDate").value || null
    };

    const errorBox = document.getElementById("goalFormError");
    const saveButton = document.getElementById("saveGoalButton");

    errorBox.classList.add("d-none");
    saveButton.disabled = true;
    saveButton.textContent = "Saving...";

    try {
        if (goalId) {
            await apiRequest(`${API_BASE}/${goalId}`, {
                method: "PUT",
                body: JSON.stringify(payload)
            });

            showAlert("Financial goal updated successfully.");
        } else {
            await apiRequest(`${API_BASE}/`, {
                method: "POST",
                body: JSON.stringify(payload)
            });

            showAlert("Financial goal created successfully.");
        }

        goalModal.hide();
        await loadGoals();

    } catch (error) {
        errorBox.textContent = error.message;
        errorBox.classList.remove("d-none");

    } finally {
        saveButton.disabled = false;
        saveButton.textContent = goalId ? "Update Goal" : "Save Goal";
    }
}


// -----------------------------------------------------
// EDIT GOAL
// -----------------------------------------------------

function editGoal(goalId) {
    const goal = financialGoals.find(
        item => Number(item.id) === Number(goalId)
    );

    if (!goal) {
        showAlert("Goal not found.", "danger");
        return;
    }

    document.getElementById("goalId").value = goal.id;
    document.getElementById("goalName").value = goal.name;
    document.getElementById("goalDescription").value =
        goal.description || "";
    document.getElementById("targetAmount").value =
        goal.target_amount;
    document.getElementById("targetDate").value =
        goal.target_date || "";

    document.getElementById("goalModalTitle").textContent =
        "Edit Financial Goal";

    document.getElementById("saveGoalButton").textContent =
        "Update Goal";

    document.getElementById("goalFormError").classList.add("d-none");

    goalModal.show();
}


// -----------------------------------------------------
// OPEN CONTRIBUTION MODAL
// -----------------------------------------------------

function openContributionModal(goalId) {
    const goal = financialGoals.find(
        item => Number(item.id) === Number(goalId)
    );

    if (!goal || goal.is_completed) {
        showAlert(
            "This goal cannot receive more contributions.",
            "warning"
        );
        return;
    }

    document.getElementById("contributionForm").reset();

    document.getElementById("contributionGoalId").value = goalId;

    document.getElementById("contributionDate").value =
        getLocalDateString();

    document.getElementById("contributionAmount").max =
        goal.remaining_amount;

    document.getElementById("contributionError").classList.add("d-none");

    contributionModal.show();
}


// -----------------------------------------------------
// ADD CONTRIBUTION
// -----------------------------------------------------

async function handleContributionFormSubmit(event) {
    event.preventDefault();

    const goalId = document.getElementById("contributionGoalId").value;

    const payload = {
        amount: document.getElementById("contributionAmount").value,
        note: document.getElementById("contributionNote").value.trim(),
        contribution_date:
            document.getElementById("contributionDate").value || null
    };

    const errorBox = document.getElementById("contributionError");
    const saveButton = document.getElementById("saveContributionButton");

    errorBox.classList.add("d-none");
    saveButton.disabled = true;
    saveButton.textContent = "Adding...";

    try {
        await apiRequest(
            `${API_BASE}/${goalId}/contributions`,
            {
                method: "POST",
                body: JSON.stringify(payload)
            }
        );

        contributionModal.hide();

        showAlert("Savings contribution added successfully.");

        await loadGoals();

    } catch (error) {
        errorBox.textContent = error.message;
        errorBox.classList.remove("d-none");

    } finally {
        saveButton.disabled = false;
        saveButton.textContent = "Add Contribution";
    }
}


// -----------------------------------------------------
// VIEW CONTRIBUTION HISTORY
// -----------------------------------------------------

async function viewContributionHistory(goalId) {
    const container = document.getElementById("historyContainer");

    const goal = financialGoals.find(
        item => Number(item.id) === Number(goalId)
    );

    if (!goal) {
        showAlert("Goal not found.", "danger");
        return;
    }

    document.getElementById("historyModalTitle").textContent =
        `${goal.name} - Contribution History`;

    container.innerHTML = `
        <p class="text-muted">Loading contributions...</p>
    `;

    historyModal.show();

    try {
        const data = await apiRequest(`${API_BASE}/${goalId}`);
        const contributions = data.contributions || [];

        if (!contributions.length) {
            container.innerHTML = `
                <div class="text-center py-4">
                    <h6>No contributions yet</h6>
                    <p class="text-muted">
                        Your savings contributions will appear here.
                    </p>
                </div>
            `;
            return;
        }

        container.innerHTML = `
            <div class="table-responsive">
                <table class="table table-hover align-middle">
                    <thead>
                        <tr>
                            <th>Date</th>
                            <th>Note</th>
                            <th class="text-end">Amount</th>
                        </tr>
                    </thead>

                    <tbody>
                        ${contributions.map(item => `
                            <tr>
                                <td>
                                    ${escapeHTML(item.contribution_date)}
                                </td>

                                <td>
                                    ${escapeHTML(
                                        item.note || "Savings contribution"
                                    )}
                                </td>

                                <td class="text-end history-amount">
                                    + ${formatCurrency(item.amount)}
                                </td>
                            </tr>
                        `).join("")}
                    </tbody>
                </table>
            </div>
        `;

    } catch (error) {
        container.innerHTML = `
            <div class="alert alert-danger">
                ${escapeHTML(error.message)}
            </div>
        `;
    }
}


// -----------------------------------------------------
// OPEN DELETE CONFIRMATION MODAL
// -----------------------------------------------------

function deleteGoal(goalId) {
    const goal = financialGoals.find(
        item => Number(item.id) === Number(goalId)
    );

    if (!goal) {
        showAlert("Goal not found.", "danger");
        return;
    }

    pendingDeleteGoalId = goal.id;

    document.getElementById("deleteGoalName").textContent =
        goal.name;

    const deleteButton = document.getElementById(
        "confirmDeleteGoalButton"
    );

    deleteButton.disabled = false;
    deleteButton.textContent = "Delete Goal";

    deleteGoalModal.show();
}


// -----------------------------------------------------
// CONFIRM AND DELETE GOAL
// -----------------------------------------------------

async function confirmDeleteGoal() {
    if (pendingDeleteGoalId === null) {
        return;
    }

    const goalId = pendingDeleteGoalId;

    const deleteButton = document.getElementById(
        "confirmDeleteGoalButton"
    );

    deleteButton.disabled = true;
    deleteButton.textContent = "Deleting...";

    try {
        await apiRequest(`${API_BASE}/${goalId}`, {
            method: "DELETE"
        });

        deleteGoalModal.hide();

        showAlert("Financial goal deleted successfully.");

        await loadGoals();

    } catch (error) {
        showAlert(error.message, "danger");

    } finally {
        deleteButton.disabled = false;
        deleteButton.textContent = "Delete Goal";
    }
}


// -----------------------------------------------------
// EXPOSE FUNCTIONS USED BY HTML ONCLICK ATTRIBUTES
// -----------------------------------------------------

window.openCreateGoalModal = openCreateGoalModal;
window.openContributionModal = openContributionModal;
window.viewContributionHistory = viewContributionHistory;
window.editGoal = editGoal;
window.deleteGoal = deleteGoal;


// -----------------------------------------------------
// RUN INITIALIZATION
// -----------------------------------------------------

if (document.readyState === "loading") {
    document.addEventListener(
        "DOMContentLoaded",
        initializeFinancialGoalsPage
    );
} else {
    initializeFinancialGoalsPage();
}
