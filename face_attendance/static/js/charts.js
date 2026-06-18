/**
 * charts.js — All Chart.js chart definitions
 * Used by: dashboard/index.html and reports/index.html
 */

// ── Shared chart defaults ──────────────────────────────────
Chart.defaults.color            = '#8b97b8';
Chart.defaults.borderColor      = 'rgba(255,255,255,0.07)';
Chart.defaults.font.family      = "'DM Sans', sans-serif";
Chart.defaults.font.size        = 12;
Chart.defaults.plugins.legend.display = false;

const TEAL   = '#00e6b4';
const AMBER  = '#f59e0b';
const RED    = '#f43f5e';
const BLUE   = '#3b82f6';
const PURPLE = '#8b5cf6';

const TEAL_FILL  = 'rgba(0,230,180,0.15)';
const RED_FILL   = 'rgba(244,63,94,0.15)';
const AMBER_FILL = 'rgba(245,158,11,0.15)';

function getCSSVar(v) {
  return getComputedStyle(document.documentElement).getPropertyValue(v).trim();
}


// ── Dashboard charts ───────────────────────────────────────

async function initDashboardCharts() {
  await loadWeeklyChart();
  await loadMonthlyChart();
}

async function loadWeeklyChart() {
  const resp = await fetch('/api/dashboard/weekly-chart');
  const data = await resp.json();

  const ctx = document.getElementById('weeklyChart');
  if (!ctx) return;

  new Chart(ctx, {
    type: 'bar',
    data: {
      labels: data.labels,
      datasets: [
        {
          label: 'Present',
          data: data.present,
          backgroundColor: TEAL_FILL,
          borderColor: TEAL,
          borderWidth: 2,
          borderRadius: 6,
          borderSkipped: false,
        },
        {
          label: 'Late',
          data: data.late,
          backgroundColor: AMBER_FILL,
          borderColor: AMBER,
          borderWidth: 2,
          borderRadius: 6,
          borderSkipped: false,
        },
        {
          label: 'Absent',
          data: data.absent,
          backgroundColor: RED_FILL,
          borderColor: RED,
          borderWidth: 2,
          borderRadius: 6,
          borderSkipped: false,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          display: false,
        },
        tooltip: {
          backgroundColor: '#0f1628',
          borderColor: 'rgba(255,255,255,0.1)',
          borderWidth: 1,
          padding: 12,
          titleColor: '#e8edf8',
          bodyColor: '#8b97b8',
          callbacks: {
            label: ctx => ` ${ctx.dataset.label}: ${ctx.parsed.y} employees`,
          },
        },
      },
      scales: {
        x: {
          grid: { display: false },
          ticks: { color: '#8b97b8' },
        },
        y: {
          beginAtZero: true,
          ticks: {
            stepSize: 1,
            color: '#8b97b8',
          },
          grid: {
            color: 'rgba(255,255,255,0.05)',
          },
        },
      },
    },
  });
}

async function loadMonthlyChart() {
  const resp = await fetch('/api/dashboard/monthly-chart');
  const data = await resp.json();

  const ctx = document.getElementById('monthlyChart');
  if (!ctx) return;

  new Chart(ctx, {
    type: 'line',
    data: {
      labels: data.labels,
      datasets: [
        {
          label: 'Present',
          data: data.present,
          borderColor: TEAL,
          backgroundColor: TEAL_FILL,
          fill: true,
          tension: 0.4,
          pointRadius: 5,
          pointBackgroundColor: TEAL,
          pointBorderColor: '#0f1628',
          pointBorderWidth: 2,
          borderWidth: 2,
        },
        {
          label: 'Absent',
          data: data.absent,
          borderColor: RED,
          backgroundColor: RED_FILL,
          fill: true,
          tension: 0.4,
          pointRadius: 5,
          pointBackgroundColor: RED,
          pointBorderColor: '#0f1628',
          pointBorderWidth: 2,
          borderWidth: 2,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: '#0f1628',
          borderColor: 'rgba(255,255,255,0.1)',
          borderWidth: 1,
          padding: 12,
          titleColor: '#e8edf8',
          bodyColor: '#8b97b8',
        },
      },
      scales: {
        x: {
          grid: { display: false },
          ticks: { color: '#8b97b8' },
        },
        y: {
          beginAtZero: true,
          ticks: { stepSize: 1, color: '#8b97b8' },
          grid: { color: 'rgba(255,255,255,0.05)' },
        },
      },
    },
  });
}


// ── Report charts (used by reports/index.html) ─────────────

/**
 * initBarChart — grouped bar for weekly report
 */
function initBarChart(canvasId, labels, presentData, absentData) {
  const ctx = document.getElementById(canvasId);
  if (!ctx) return null;

  return new Chart(ctx, {
    type: 'bar',
    data: {
      labels,
      datasets: [
        {
          label: 'Present',
          data: presentData,
          backgroundColor: TEAL_FILL,
          borderColor: TEAL,
          borderWidth: 2,
          borderRadius: 6,
        },
        {
          label: 'Absent',
          data: absentData,
          backgroundColor: RED_FILL,
          borderColor: RED,
          borderWidth: 2,
          borderRadius: 6,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          display: true,
          labels: { color: '#8b97b8', boxWidth: 14, padding: 16 },
        },
        tooltip: {
          backgroundColor: '#0f1628',
          borderColor: 'rgba(255,255,255,0.1)',
          borderWidth: 1,
          padding: 12,
        },
      },
      scales: {
        x: {
          grid: { display: false },
          ticks: { color: '#8b97b8' },
        },
        y: {
          beginAtZero: true,
          ticks: { stepSize: 1, color: '#8b97b8' },
          grid: { color: 'rgba(255,255,255,0.05)' },
        },
      },
    },
  });
}


/**
 * initHorizontalBarChart — attendance % per employee for monthly report
 */
function initHorizontalBarChart(canvasId, labels, percentages) {
  const ctx = document.getElementById(canvasId);
  if (!ctx) return null;

  // Color bars based on attendance rate
  const colors = percentages.map(p =>
    p >= 80 ? TEAL : p >= 60 ? AMBER : RED
  );
  const fills = percentages.map(p =>
    p >= 80 ? TEAL_FILL : p >= 60 ? AMBER_FILL : RED_FILL
  );

  return new Chart(ctx, {
    type: 'bar',
    data: {
      labels,
      datasets: [
        {
          label: 'Attendance %',
          data: percentages,
          backgroundColor: fills,
          borderColor: colors,
          borderWidth: 2,
          borderRadius: 4,
        },
      ],
    },
    options: {
      indexAxis: 'y',
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: '#0f1628',
          borderColor: 'rgba(255,255,255,0.1)',
          borderWidth: 1,
          padding: 12,
          callbacks: {
            label: ctx => ` ${ctx.parsed.x}% attendance`,
          },
        },
      },
      scales: {
        x: {
          min: 0,
          max: 100,
          ticks: {
            color: '#8b97b8',
            callback: v => v + '%',
          },
          grid: { color: 'rgba(255,255,255,0.05)' },
        },
        y: {
          ticks: { color: '#e8edf8', font: { size: 12 } },
          grid: { display: false },
        },
      },
    },
  });
}


/**
 * initDoughnutChart — presence vs absence donut
 */
function initDoughnutChart(canvasId, presentCount, absentCount) {
  const ctx = document.getElementById(canvasId);
  if (!ctx) return null;

  return new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels: ['Present', 'Absent'],
      datasets: [
        {
          data: [presentCount, absentCount],
          backgroundColor: [TEAL_FILL, RED_FILL],
          borderColor: [TEAL, RED],
          borderWidth: 2,
          hoverOffset: 6,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: '70%',
      plugins: {
        legend: {
          display: true,
          position: 'bottom',
          labels: { color: '#8b97b8', boxWidth: 14, padding: 16 },
        },
        tooltip: {
          backgroundColor: '#0f1628',
          borderColor: 'rgba(255,255,255,0.1)',
          borderWidth: 1,
          padding: 12,
        },
      },
    },
  });
}


/**
 * initEmployeeHistoryChart — per-employee 30-day attendance sparkline
 */
async function initEmployeeHistoryChart(canvasId, employeeId) {
  const resp = await fetch(`/attendance/api/employee/${employeeId}/history`);
  const data = await resp.json();

  const labels = Object.keys(data);
  const values = labels.map(d => {
    const s = data[d];
    if (s === 'Present') return 1;
    if (s === 'Late')    return 0.5;
    return 0;
  });
  const colors = values.map(v =>
    v === 1 ? TEAL : v === 0.5 ? AMBER : RED
  );

  const ctx = document.getElementById(canvasId);
  if (!ctx) return null;

  return new Chart(ctx, {
    type: 'bar',
    data: {
      labels,
      datasets: [{
        data: values,
        backgroundColor: colors.map(c => c + '33'),
        borderColor: colors,
        borderWidth: 1,
        borderRadius: 2,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false }, tooltip: { display: false } },
      scales: {
        x: { display: false },
        y: { display: false, min: 0, max: 1 },
      },
    },
  });
}
