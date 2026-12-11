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

    const palette = [
        "#16866A", "#F4AD62", "#F16C72", "#5279A8",
        "#65BFB8", "#8C78B8", "#D18AAB", "#A7A66B"
    ];
    const font = { family: "Inter, system-ui, sans-serif" };

    const commonOptions = {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
            legend: {
                position: "bottom",
                labels: {
                    usePointStyle: true,
                    pointStyle: "circle",
                    padding: 16,
                    font: font
                }
            },
            tooltip: {
                callbacks: {
                    label: function (context) {
                        const value = Number(context.raw || 0);
                        const dataset = context.dataset.data || [];
                        const total = dataset.reduce((sum, item) => sum + Number(item || 0), 0);
                        const share = total > 0 ? value / total * 100 : 0;
                        return " ₹" + value.toLocaleString("en-IN", {
                            minimumFractionDigits: 2,
                            maximumFractionDigits: 2
                        }) + " (" + share.toFixed(1) + "%)";
                    }
                }
            }
        }
    };

    function showNoData(canvas, message) {
        if (!canvas) return;
        const container = canvas.parentElement;
        if (!container) return;
        container.innerHTML = '<div class="analytics-empty-state">' + message + '</div>';
    }

    // Income vs. Expenses trend.
    const trendCanvas = document.getElementById("incomeExpenseChart");
    const trend = Array.isArray(reportData.trend) ? reportData.trend : [];
    if (trendCanvas && trend.length > 0) {
        new Chart(trendCanvas, {
            type: "bar",
            data: {
                labels: trend.map(item => item.period),
                datasets: [
                    {
                        label: "Income",
                        data: trend.map(item => Number(item.income || 0)),
                        backgroundColor: "#16866A",
                        borderRadius: 5
                    },
                    {
                        label: "Net expenses",
                        data: trend.map(item => Number(item.net_expenses || 0)),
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
                        labels: { font: font }
                    }
                },
                scales: {
                    y: { beginAtZero: true }
                }
            }
        });
    }

    // Pie charts show gross expenses so the slices describe spending share.
    // Refunds remain reflected in the report tables and net cash calculations.
    const categoryCanvas = document.getElementById("categoryChart");
    const categoryRows = (Array.isArray(reportData.categories) ? reportData.categories : [])
        .filter(item => Number.isFinite(Number(item.expenses)) && Number(item.expenses) > 0);

    if (categoryCanvas && categoryRows.length > 0) {
        new Chart(categoryCanvas, {
            type: "pie",
            data: {
                labels: categoryRows.map(item => item.category_name || "Uncategorised"),
                datasets: [{
                    label: "Expenses",
                    data: categoryRows.map(item => Number(item.expenses)),
                    backgroundColor: categoryRows.map((item, index) => item.color || palette[index % palette.length]),
                    borderColor: "#FFFFFF",
                    borderWidth: 2,
                    hoverOffset: 8
                }]
            },
            options: commonOptions
        });
    } else if (categoryCanvas) {
        showNoData(categoryCanvas, "No category spending available for this period.");
    }

    const paymentCanvas = document.getElementById("paymentMethodChart");
    const paymentRows = (Array.isArray(reportData.paymentMethods) ? reportData.paymentMethods : [])
        .filter(item => Number.isFinite(Number(item.expenses)) && Number(item.expenses) > 0);

    if (paymentCanvas && paymentRows.length > 0) {
        new Chart(paymentCanvas, {
            type: "pie",
            data: {
                labels: paymentRows.map(item => item.payment_method || "Unknown"),
                datasets: [{
                    label: "Expenses",
                    data: paymentRows.map(item => Number(item.expenses)),
                    backgroundColor: paymentRows.map((item, index) => palette[index % palette.length]),
                    borderColor: "#FFFFFF",
                    borderWidth: 2,
                    hoverOffset: 8
                }]
            },
            options: commonOptions
        });
    } else if (paymentCanvas) {
        showNoData(paymentCanvas, "No payment method spending available for this period.");
    }
});
