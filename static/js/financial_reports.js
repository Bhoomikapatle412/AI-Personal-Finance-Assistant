
document.addEventListener("DOMContentLoaded", function () {
    "use strict";

    const dataElement = document.getElementById("financial-report-data");

    if (!dataElement) {
        console.error("Financial report chart data was not found.");
        return;
    }

    let reportData;

    try {
        reportData = JSON.parse(dataElement.textContent);
    } catch (error) {
        console.error("Unable to read financial report data:", error);
        return;
    }

    if (typeof Chart === "undefined") {
        console.error("Chart.js could not be loaded.");
        return;
    }

    const chartFont = {
        family: "Inter, system-ui, sans-serif"
    };

    const commonOptions = {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
            legend: {
                position: "bottom",
                labels: {
                    font: chartFont,
                    padding: 18
                }
            }
        }
    };

    // Income vs Expense Chart
    const incomeExpenseCanvas = document.getElementById("incomeExpenseChart");

    if (incomeExpenseCanvas && reportData.trend.length > 0) {
        new Chart(incomeExpenseCanvas, {
            type: "bar",
            data: {
                labels: reportData.trend.map(item => item.period),
                datasets: [
                    {
                        label: "Income",
                        data: reportData.trend.map(item => item.income),
                        backgroundColor: "#16866A",
                        borderRadius: 5
                    },
                    {
                        label: "Expenses",
                        data: reportData.trend.map(item => item.net_expenses),
                        backgroundColor: "#DC716D",
                        borderRadius: 5
                    }
                ]
            },
            options: {
                ...commonOptions,
                plugins: {
                    ...commonOptions.plugins,
                    legend: {
                        position: "top",
                        labels: { font: chartFont }
                    }
                },
                scales: {
                    y: { beginAtZero: true }
                }
            }
        });
    }

    // Category-wise Spending Chart
    const categoryCanvas = document.getElementById("categoryChart");

    if (categoryCanvas && reportData.categories.length > 0) {
        new Chart(categoryCanvas, {
            type: "doughnut",
            data: {
                labels: reportData.categories.map(item => item.category_name),
                datasets: [{
                    label: "Net Expenses",
                    data: reportData.categories.map(item => item.net_expenses),
                    backgroundColor: reportData.categories.map(
                        item => item.color || "#16866A"
                    ),
                    borderWidth: 1,
                    hoverOffset: 8
                }]
            },
            options: {
                ...commonOptions,
                cutout: "65%"
            }
        });
    }

    // Payment Method Breakdown Chart
    const paymentCanvas = document.getElementById("paymentMethodChart");

    if (paymentCanvas && reportData.paymentMethods.length > 0) {
        const paymentColors = [
            "#16866A",
            "#263B50",
            "#E6A34B",
            "#DC716D",
            "#65D6A3",
            "#788695",
            "#101C2C"
        ];

        new Chart(paymentCanvas, {
            type: "doughnut",
            data: {
                labels: reportData.paymentMethods.map(
                    item => item.payment_method
                ),
                datasets: [{
                    label: "Net Expenses",
                    data: reportData.paymentMethods.map(
                        item => item.net_expenses
                    ),
                    backgroundColor: paymentColors,
                    borderWidth: 1,
                    hoverOffset: 8
                }]
            },
            options: {
                ...commonOptions,
                cutout: "65%"
            }
        });
    }
});
