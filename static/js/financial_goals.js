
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
        goal => !goal.is_completed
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
                    <h4>No financial goals yet</h4>
                    <p>
                        Start planning your savings by creating your first
                        financial goal.
                    </p>
                    <button
                        class="btn btn-primary"
                        data-bs-toggle="modal"
                        data-bs-target="#goalModal"
                        onclick="openCreateGoalModal()">
                        Create Your First Goal
                    </button>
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

        const monthlyRequirement =
            goal.monthly_savings_required !== null &&
            goal.monthly_savings_required !== undefined
                ? `
                    <p class="goal-meta mb-2">
                        Monthly savings needed:
                        <strong>
                            ${formatCurrency(goal.monthly_savings_required)}
                        </strong>
                    </p>
                `
                : "";

        return `
            <div class="col-md-6 col-xl-4">
                <div class="card goal-card">
                    <div class="card-body">

                        <div class="d-flex justify-content-between align-items-start gap-2 mb-3">
                            <h5 class="fw-bold mb-0">
                                ${escapeHTML(goal.name)}
                            </h5>
                            ${statusBadge}
                        </div>

                        <p class="goal-description">
                            ${escapeHTML(
                                goal.description || "No description provided."
                            )}
                        </p>

                        <p class="goal-amount mb-1">
                            ${formatCurrency(goal.saved_amount)}
                        </p>

                        <p class="goal-meta mb-3">
                            of ${formatCurrency(goal.target_amount)} saved
                        </p>

                        <div class="d-flex justify-content-between small mb-2">
                            <span>Progress</span>
                            <strong>${percentage.toFixed(2)}%</strong>
                        </div>

                        <div
                            class="progress mb-3"
                            role="progressbar"
                            aria-label="Goal progress"
                            aria-valuenow="${percentage}"
                            aria-valuemin="0"
                            aria-valuemax="100">

                            <div
                                class="progress-bar ${goal.is_completed ? "bg-success" : ""}"
                                style="width: ${percentage}%">
                            </div>
                        </div>

                        <p class="mb-2">
                            <span class="text-muted">Remaining:</span>
                            <strong>
                                ${formatCurrency(goal.remaining_amount)}
                            </strong>
                        </p>

                        <p class="goal-meta mb-2">
                            Target date:
                            <strong>
                                ${escapeHTML(
                                    goal.target_date || "Not specified"
                                )}
                            </strong>
                        </p>

                        ${monthlyRequirement}

                        <hr>

                        <div class="goal-actions d-flex flex-wrap">

                            ${
                                !goal.is_completed
                                    ? `
                                        <button
                                            class="btn btn-success btn-sm"
                                            onclick="openContributionModal(${Number(goal.id)})">
                                            + Add Savings
                                        </button>
                                    `
                                    : ""
                            }

                            <button
                                class="btn btn-outline-primary btn-sm"
                                onclick="viewContributionHistory(${Number(goal.id)})">
                                History
                            </button>

                            <button
                                class="btn btn-outline-secondary btn-sm"
                                onclick="editGoal(${Number(goal.id)})">
                                Edit
                            </button>

                            <button
                                class="btn btn-outline-danger btn-sm"
                                onclick="deleteGoal(${Number(goal.id)})">
                                Delete
                            </button>

                        </div>
                    </div>
                </div>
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
