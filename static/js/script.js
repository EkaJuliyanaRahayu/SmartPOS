function escapeHtml(value) {
    return String(value ?? '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}

function showToast({ title, message, tone = 'warning', linkUrl = '', linkLabel = 'Lihat' }) {
    const container = document.querySelector('#sajiwa-toast-container');
    if (!container) return;

    const iconMap = {
        danger: 'bi-x-octagon-fill text-danger',
        warning: 'bi-exclamation-triangle-fill text-warning',
        success: 'bi-check-circle-fill text-success',
        info: 'bi-info-circle-fill text-primary'
    };

    const toast = document.createElement('div');
    toast.className = `sajiwa-toast toast-${escapeHtml(tone)}`;
    toast.innerHTML = `
        <i class="bi ${iconMap[tone] || iconMap.warning} fs-5 flex-shrink-0 mt-1"></i>
        <div class="flex-grow-1" style="min-width: 0;">
            <div class="fw-bold text-dark" style="font-size: 0.86rem;">${escapeHtml(title)}</div>
            <div class="text-secondary" style="font-size: 0.79rem; line-height: 1.4;">${escapeHtml(message)}</div>
            ${linkUrl ? `<a href="${escapeHtml(linkUrl)}" class="d-inline-block mt-1 small fw-semibold text-success text-decoration-none">${escapeHtml(linkLabel)} →</a>` : ''}
        </div>
        <button type="button" class="btn-close btn-sm flex-shrink-0" aria-label="Tutup"></button>
    `;

    const closeBtn = toast.querySelector('.btn-close');
    const removeToast = () => toast.remove();
    if (closeBtn) closeBtn.addEventListener('click', removeToast);

    container.append(toast);
    setTimeout(removeToast, 6500);
}

function initNotificationCenter() {
    const wrapper = document.querySelector('#notif-wrapper');
    const toggleBtn = document.querySelector('#notif-toggle-btn');
    const dropdown = document.querySelector('#notif-dropdown');
    const bellIcon = document.querySelector('#notif-bell-icon');
    const badgeEl = document.querySelector('#notif-unread-badge');
    const headerCountEl = document.querySelector('#notif-header-count');
    const markAllBtn = document.querySelector('#notif-mark-all-btn');
    const stockBannerEl = document.querySelector('#notif-stock-banner');
    const stockBannerTextEl = document.querySelector('#notif-stock-banner-text');
    const stockTabCountEl = document.querySelector('#notif-stock-tab-count');
    const listEl = document.querySelector('#notif-dropdown-list');
    const filterTabs = document.querySelectorAll('[data-notif-filter]');

    if (!wrapper || !toggleBtn || !dropdown || !listEl) return;

    let activeFilter = 'all';

    function applyFilter() {
        const items = listEl.querySelectorAll('.notif-item');
        const emptyFilterEl = listEl.querySelector('.notif-empty-filter');
        if (emptyFilterEl) emptyFilterEl.remove();

        let visibleCount = 0;
        items.forEach(item => {
            const group = item.dataset.notifGroup || 'aktivitas';
            const show = activeFilter === 'all' || group === activeFilter;
            item.classList.toggle('d-none', !show);
            if (show) visibleCount++;
        });

        if (items.length > 0 && visibleCount === 0) {
            const emptyMsg = document.createElement('div');
            emptyMsg.className = 'notif-empty-state notif-empty-filter';
            emptyMsg.innerHTML = '<i class="bi bi-funnel fs-4 d-block mb-2 text-secondary opacity-50"></i><p class="mb-0 small text-muted">Tidak ada notifikasi pada kategori ini.</p>';
            listEl.append(emptyMsg);
        }
    }

    function renderNotificationSummary(data) {
        const unreadCount = Number(data.unread_count || 0);
        const lowStockCount = Number(data.low_stock_count || 0);
        const outOfStockCount = Number(data.out_of_stock_count || 0);
        const notifications = Array.isArray(data.notifications) ? data.notifications : [];

        toggleBtn.classList.toggle('has-unread', unreadCount > 0);
        toggleBtn.classList.toggle('has-stock-alert', lowStockCount > 0);

        if (bellIcon) {
            bellIcon.classList.toggle('bi-bell-fill', unreadCount > 0);
            bellIcon.classList.toggle('bi-bell', unreadCount === 0);
        }

        if (badgeEl) {
            badgeEl.textContent = unreadCount > 99 ? '99+' : String(unreadCount);
            badgeEl.classList.toggle('d-none', unreadCount === 0);
        }

        if (headerCountEl) {
            headerCountEl.textContent = `${unreadCount} baru`;
        }

        if (markAllBtn) {
            markAllBtn.classList.toggle('disabled', unreadCount === 0);
            markAllBtn.classList.toggle('opacity-50', unreadCount === 0);
        }

        if (stockBannerEl && stockBannerTextEl) {
            stockBannerEl.classList.toggle('d-none', lowStockCount === 0);
            const habisText = outOfStockCount > 0 ? ` (${outOfStockCount} habis)` : '';
            stockBannerTextEl.innerHTML = `<strong>${lowStockCount} produk</strong> stok menipis${habisText}`;
        }

        if (stockTabCountEl) {
            stockTabCountEl.textContent = String(lowStockCount);
            stockTabCountEl.classList.toggle('d-none', lowStockCount === 0);
        }

        if (!notifications.length) {
            listEl.innerHTML = `
                <div class="notif-empty-state">
                    <i class="bi bi-bell-slash fs-3 d-block mb-2 text-secondary opacity-50"></i>
                    <p class="mb-0 small text-muted">Belum ada notifikasi saat ini.</p>
                </div>
            `;
        } else {
            listEl.innerHTML = notifications.map(n => `
                <div class="notif-item ${n.sudah_dibaca ? '' : 'unread'}"
                     data-notif-id="${escapeHtml(n.id)}"
                     data-notif-group="${escapeHtml(n.group)}"
                     data-notif-kategori="${escapeHtml(n.kategori)}">
                    <a href="/notifikasi/buka/${encodeURIComponent(n.id)}" class="notif-item-link">
                        <div class="notif-item-icon notif-tone-${escapeHtml(n.tingkat)}">
                            <i class="bi ${escapeHtml(n.icon)}"></i>
                        </div>
                        <div class="notif-item-body">
                            <div class="d-flex align-items-center justify-content-between gap-2 mb-1">
                                <span class="notif-item-title">${escapeHtml(n.judul)}</span>
                                ${n.sudah_dibaca ? '' : '<span class="notif-unread-dot" title="Belum dibaca"></span>'}
                            </div>
                            <p class="notif-item-message">${escapeHtml(n.pesan)}</p>
                            <div class="notif-item-meta">
                                <span class="notif-cat-pill notif-tone-${escapeHtml(n.tingkat)}">${escapeHtml(n.label)}</span>
                                <span class="text-muted" title="${escapeHtml(n.created_at)}">${escapeHtml(n.waktu_relatif)}</span>
                            </div>
                        </div>
                    </a>
                    ${n.sudah_dibaca ? '' : `
                        <button type="button"
                                class="notif-item-mark-btn"
                                data-mark-read="${escapeHtml(n.id)}"
                                title="Tandai sudah dibaca">
                            <i class="bi bi-check2"></i>
                        </button>
                    `}
                </div>
            `).join('');
        }

        applyFilter();
        notifyUnseenStockAlerts(notifications);
    }

    function notifyUnseenStockAlerts(notifications) {
        try {
            const storageKey = 'smartpos_seen_stock_toasts';
            const seenRaw = sessionStorage.getItem(storageKey);
            const seen = seenRaw ? JSON.parse(seenRaw) : {};
            const hasWarningFlash = Boolean(document.querySelector('.alert-warning'));

            const unreadStockAlerts = notifications.filter(
                n => !n.sudah_dibaca && (n.kategori === 'stok_habis' || n.kategori === 'stok_menipis')
            );

            let updated = false;
            let toastedCount = 0;

            unreadStockAlerts.forEach(n => {
                const sig = `${n.id}:${n.created_at}`;
                if (!seen[sig]) {
                    seen[sig] = true;
                    updated = true;
                    if (!hasWarningFlash && toastedCount < 2) {
                        showToast({
                            title: n.judul,
                            message: n.pesan,
                            tone: n.tingkat === 'danger' ? 'danger' : 'warning',
                            linkUrl: `/notifikasi/buka/${n.id}`,
                            linkLabel: 'Kelola Stok'
                        });
                        toastedCount++;
                    }
                }
            });

            if (updated) {
                sessionStorage.setItem(storageKey, JSON.stringify(seen));
            }
        } catch (err) {
            // Abaikan error sessionStorage bila mode privat membatasinya
        }
    }

    async function refreshNotifications() {
        try {
            const resp = await fetch('/api/notifikasi', { headers: { 'Accept': 'application/json' } });
            if (!resp.ok) return;
            const data = await resp.json();
            renderNotificationSummary(data);
        } catch (err) {
            // Abaikan kegagalan polling jaringan sementara
        }
    }

    function setDropdownOpen(isOpen) {
        dropdown.classList.toggle('d-none', !isOpen);
        toggleBtn.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
        if (isOpen) {
            refreshNotifications();
        }
    }

    toggleBtn.addEventListener('click', e => {
        e.stopPropagation();
        const isClosed = dropdown.classList.contains('d-none');
        setDropdownOpen(isClosed);
    });

    document.addEventListener('click', e => {
        if (!wrapper.contains(e.target)) {
            setDropdownOpen(false);
        }
    });

    document.addEventListener('keydown', e => {
        if (e.key === 'Escape') {
            setDropdownOpen(false);
        }
    });

    filterTabs.forEach(tab => {
        tab.addEventListener('click', () => {
            activeFilter = tab.dataset.notifFilter || 'all';
            filterTabs.forEach(t => t.classList.toggle('active', t === tab));
            applyFilter();
        });
    });

    listEl.addEventListener('click', async e => {
        const markBtn = e.target.closest('[data-mark-read]');
        if (!markBtn) return;
        e.preventDefault();
        e.stopPropagation();
        const id = markBtn.dataset.markRead;
        if (!id) return;

        try {
            const resp = await fetch(`/api/notifikasi/${encodeURIComponent(id)}/baca`, {
                method: 'POST',
                headers: { 'Accept': 'application/json' }
            });
            if (resp.ok) {
                const data = await resp.json();
                renderNotificationSummary(data);
            }
        } catch (err) {
            // Fallback tetap biarkan pengguna membuka halaman /notifikasi
        }
    });

    if (markAllBtn) {
        markAllBtn.addEventListener('click', async () => {
            if (markAllBtn.classList.contains('disabled')) return;
            try {
                const resp = await fetch('/api/notifikasi/baca-semua', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
                    body: JSON.stringify({ kategori: activeFilter === 'stok' ? 'stok' : 'all' })
                });
                if (resp.ok) {
                    const data = await resp.json();
                    renderNotificationSummary(data);
                }
            } catch (err) {
                // Abaikan error jaringan
            }
        });
    }

    // Periksa toast stok menipis awal saat halaman selesai dimuat
    const initialUnreadStock = Array.from(listEl.querySelectorAll('.notif-item.unread'))
        .filter(el => el.dataset.notifGroup === 'stok')
        .map(el => ({
            id: el.dataset.notifId,
            kategori: el.dataset.notifKategori,
            tingkat: el.dataset.notifKategori === 'stok_habis' ? 'danger' : 'warning',
            judul: el.querySelector('.notif-item-title')?.textContent?.trim() || 'Peringatan Stok',
            pesan: el.querySelector('.notif-item-message')?.textContent?.trim() || '',
            created_at: el.querySelector('.notif-item-meta span[title]')?.getAttribute('title') || '',
            sudah_dibaca: false
        }));
    notifyUnseenStockAlerts(initialUnreadStock);

    // Polling ringan setiap 25 detik ketika tab aktif
    setInterval(() => {
        if (!document.hidden) {
            refreshNotifications();
        }
    }, 25000);
}

function initRevenueChart() {
    const dataScript = document.querySelector('#revenue-chart-data');
    const svg = document.querySelector('#revenue-chart-svg');
    const wrap = document.querySelector('#revenue-chart-wrap');
    const tooltip = document.querySelector('#revenue-chart-tooltip');
    const emptyEl = document.querySelector('#revenue-chart-empty');
    if (!dataScript || !svg || !wrap) return;

    let reportData;
    try {
        reportData = JSON.parse(dataScript.textContent || '{}');
    } catch (err) {
        return;
    }

    let chartMode = 'bar';
    const money = n => 'Rp' + Number(n || 0).toLocaleString('id-ID');

    function shortMoney(value) {
        const val = Number(value || 0);
        if (val === 0) return 'Rp0';
        if (val >= 1000000) {
            const jt = val / 1000000;
            const formatted = Number.isInteger(jt) ? String(jt) : jt.toFixed(1).replace('.', ',');
            return `Rp${formatted}jt`;
        }
        if (val >= 1000) {
            return `Rp${Math.round(val / 1000)}rb`;
        }
        return `Rp${val}`;
    }

    function computeNiceMax(rawMax) {
        if (rawMax <= 0) return 100000;
        const targetStep = rawMax / 4;
        const exp = Math.pow(10, Math.floor(Math.log10(targetStep)));
        const frac = targetStep / exp;
        let niceFrac = 10;
        if (frac <= 1) niceFrac = 1;
        else if (frac <= 2) niceFrac = 2;
        else if (frac <= 2.5) niceFrac = 2.5;
        else if (frac <= 5) niceFrac = 5;
        return niceFrac * exp * 4;
    }

    function hideTooltip() {
        if (tooltip) tooltip.classList.add('d-none');
    }

    function showPointTooltip(point, relX, relY) {
        if (!tooltip) return;
        const todayBadge = point.is_today
            ? '<span class="badge bg-success ms-1" style="font-size: 0.65rem;">Hari Ini</span>'
            : '';
        const clickHint = point.jumlah_transaksi > 0
            ? '<div class="mt-1 pt-1 border-top border-secondary text-info" style="font-size: 0.7rem;">Klik untuk lihat daftar transaksi →</div>'
            : '';

        tooltip.innerHTML = `
            <div class="fw-bold mb-1">${escapeHtml(point.tanggal_label)}${todayBadge}</div>
            <div>Pendapatan: <strong class="text-success-emphasis" style="color: #86EFAC !important;">${money(point.total_pendapatan)}</strong></div>
            <div class="text-light opacity-75">Transaksi: ${Number(point.jumlah_transaksi || 0)} trx</div>
            <div class="text-light opacity-75" style="font-size: 0.72rem;">Cash ${money(point.total_cash)} · QRIS ${money(point.total_qris)}</div>
            ${clickHint}
        `;
        tooltip.classList.remove('d-none');

        const wrapW = wrap.clientWidth || 600;
        const clampedX = Math.max(108, Math.min(wrapW - 108, relX));
        const clampedY = Math.max(92, relY);
        tooltip.style.left = `${clampedX}px`;
        tooltip.style.top = `${clampedY - 12}px`;
    }

    function renderChart() {
        const points = Array.isArray(reportData.chart_points) ? reportData.chart_points : [];
        const hasAnyData = Number(reportData.summary?.total_transaksi || 0) > 0;
        if (emptyEl) emptyEl.classList.toggle('d-none', hasAnyData);

        const W = 860;
        const H = 280;
        const padLeft = 74;
        const padRight = 22;
        const padTop = 28;
        const padBottom = 42;
        const plotW = W - padLeft - padRight;
        const plotH = H - padTop - padBottom;

        if (!points.length) {
            svg.innerHTML = '';
            return;
        }

        const rawMax = Math.max(...points.map(p => Number(p.total_pendapatan || 0)), 0);
        const maxVal = computeNiceMax(rawMax);
        const n = points.length;
        const slotW = plotW / n;

        let svgParts = [
            `<defs>
                <linearGradient id="sajiwaBarGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stop-color="#488A4F"/>
                    <stop offset="100%" stop-color="#2F5D34"/>
                </linearGradient>
                <linearGradient id="sajiwaAreaGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stop-color="#2F5D34" stop-opacity="0.28"/>
                    <stop offset="100%" stop-color="#2F5D34" stop-opacity="0.02"/>
                </linearGradient>
            </defs>`
        ];

        // Y-axis gridlines & labels
        for (let step = 0; step <= 4; step++) {
            const val = (maxVal / 4) * step;
            const y = padTop + plotH - (plotH * (step / 4));
            const strokeColor = step === 0 ? '#CBD5E1' : '#E2E8F0';
            const dash = step === 0 ? '' : 'stroke-dasharray="4 4"';
            svgParts.push(
                `<line x1="${padLeft}" y1="${y.toFixed(1)}" x2="${W - padRight}" y2="${y.toFixed(1)}" stroke="${strokeColor}" stroke-width="1" ${dash}/>`
            );
            svgParts.push(
                `<text x="${padLeft - 10}" y="${(y + 4).toFixed(1)}" text-anchor="end" fill="#64748B" font-size="11" font-family="Inter, sans-serif">${escapeHtml(shortMoney(val))}</text>`
            );
        }

        const labelStep = n > 24 ? 4 : n > 14 ? 2 : 1;
        const coords = points.map((p, idx) => {
            const val = Number(p.total_pendapatan || 0);
            const cx = padLeft + slotW * idx + slotW / 2;
            const ratio = maxVal > 0 ? val / maxVal : 0;
            const cy = padTop + plotH - ratio * plotH;
            return { p, idx, val, cx, cy };
        });

        if (chartMode === 'line') {
            if (coords.length > 1) {
                const linePath = coords.map((c, idx) => `${idx === 0 ? 'M' : 'L'} ${c.cx.toFixed(1)} ${c.cy.toFixed(1)}`).join(' ');
                const baseY = (padTop + plotH).toFixed(1);
                const areaPath = `${linePath} L ${coords[coords.length - 1].cx.toFixed(1)} ${baseY} L ${coords[0].cx.toFixed(1)} ${baseY} Z`;
                svgParts.push(`<path d="${areaPath}" fill="url(#sajiwaAreaGrad)"/>`);
                svgParts.push(`<path d="${linePath}" fill="none" stroke="#2F5D34" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>`);
            }
            coords.forEach(({ p, idx, val, cx, cy }) => {
                const r = val > 0 ? 5 : 3;
                const fill = val > 0 ? '#2F5D34' : '#CBD5E1';
                svgParts.push(
                    `<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="${r}" fill="${fill}" stroke="#FFFFFF" stroke-width="2"/>`
                );
                if (val > 0 && n <= 16) {
                    svgParts.push(
                        `<text x="${cx.toFixed(1)}" y="${(cy - 10).toFixed(1)}" text-anchor="middle" fill="#1E293B" font-size="10.5" font-weight="600" font-family="Inter, sans-serif">${escapeHtml(shortMoney(val))}</text>`
                    );
                }
                if (idx % labelStep === 0 || idx === n - 1 || p.is_today) {
                    svgParts.push(
                        `<text x="${cx.toFixed(1)}" y="${H - 16}" text-anchor="middle" fill="${p.is_today ? '#2F5D34' : '#64748B'}" font-weight="${p.is_today ? '700' : '500'}" font-size="11" font-family="Inter, sans-serif">${escapeHtml(p.tanggal_short)}</text>`
                    );
                }
            });
        } else {
            const barW = Math.min(38, Math.max(8, slotW * 0.56));
            coords.forEach(({ p, idx, val, cx, cy }) => {
                const barH = val > 0 ? Math.max(4, padTop + plotH - cy) : 3;
                const barY = val > 0 ? padTop + plotH - barH : padTop + plotH - 3;
                const barX = cx - barW / 2;
                const fill = val > 0 ? 'url(#sajiwaBarGrad)' : '#E2E8F0';
                svgParts.push(
                    `<rect class="rev-bar-rect" x="${barX.toFixed(1)}" y="${barY.toFixed(1)}" width="${barW.toFixed(1)}" height="${barH.toFixed(1)}" rx="${val > 0 ? 6 : 1.5}" fill="${fill}"/>`
                );
                if (val > 0 && n <= 16) {
                    svgParts.push(
                        `<text x="${cx.toFixed(1)}" y="${(barY - 6).toFixed(1)}" text-anchor="middle" fill="#1E293B" font-size="10.5" font-weight="600" font-family="Inter, sans-serif">${escapeHtml(shortMoney(val))}</text>`
                    );
                }
                if (idx % labelStep === 0 || idx === n - 1 || p.is_today) {
                    svgParts.push(
                        `<text x="${cx.toFixed(1)}" y="${H - 16}" text-anchor="middle" fill="${p.is_today ? '#2F5D34' : '#64748B'}" font-weight="${p.is_today ? '700' : '500'}" font-size="11" font-family="Inter, sans-serif">${escapeHtml(p.tanggal_short)}</text>`
                    );
                }
            });
        }

        // Full-height transparent hit areas for easy hover & click
        coords.forEach(({ p, idx, cy }) => {
            const slotX = padLeft + slotW * idx;
            svgParts.push(
                `<rect class="rev-hit-area" data-point-idx="${idx}" x="${slotX.toFixed(1)}" y="${padTop}" width="${slotW.toFixed(1)}" height="${plotH}" fill="transparent"/>`
            );
            // Store pixel y ratio on point for tooltip positioning
            p._cyRatio = cy / H;
        });

        svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
        svg.innerHTML = svgParts.join('');

        svg.querySelectorAll('.rev-hit-area').forEach(hit => {
            const idx = Number(hit.dataset.pointIdx);
            const point = points[idx];
            if (!point) return;

            const handleHover = () => {
                const svgRect = svg.getBoundingClientRect();
                const wrapRect = wrap.getBoundingClientRect();
                const hitRect = hit.getBoundingClientRect();
                const relX = hitRect.left - wrapRect.left + hitRect.width / 2;
                const relY = svgRect.top - wrapRect.top + svgRect.height * (point._cyRatio || 0.5);
                showPointTooltip(point, relX, relY);
            };

            hit.addEventListener('mouseenter', handleHover);
            hit.addEventListener('mousemove', handleHover);
            hit.addEventListener('click', () => {
                if (point.jumlah_transaksi > 0) {
                    window.location.href = `/transaksi?mulai=${encodeURIComponent(point.tanggal)}&sampai=${encodeURIComponent(point.tanggal)}`;
                }
            });
        });
    }

    function updateDomFromReport(data) {
        reportData = data;
        const s = data.summary || {};

        const rangeLabelEl = document.querySelector('#rev-range-label');
        const startInput = document.querySelector('#rev-start');
        const endInput = document.querySelector('#rev-end');
        const kpiTotal = document.querySelector('#rev-kpi-total');
        const kpiMethods = document.querySelector('#rev-kpi-methods');
        const kpiCount = document.querySelector('#rev-kpi-count');
        const kpiDays = document.querySelector('#rev-kpi-days');
        const kpiAvgDay = document.querySelector('#rev-kpi-avg-day');
        const kpiAvgTrx = document.querySelector('#rev-kpi-avg-trx');
        const kpiPeak = document.querySelector('#rev-kpi-peak');
        const kpiPeakDate = document.querySelector('#rev-kpi-peak-date');
        const tbody = document.querySelector('#revenue-daily-tbody');
        const tfoot = document.querySelector('#revenue-daily-tfoot');

        if (rangeLabelEl) rangeLabelEl.textContent = data.range_label || '';
        if (startInput && data.range_start) startInput.value = data.range_start;
        if (endInput && data.range_end) endInput.value = data.range_end;
        if (kpiTotal) kpiTotal.textContent = money(s.total_pendapatan);
        if (kpiMethods) kpiMethods.textContent = `Cash ${money(s.total_cash)} · QRIS ${money(s.total_qris)}`;
        if (kpiCount) kpiCount.textContent = `${Number(s.total_transaksi || 0)} transaksi`;
        if (kpiDays) kpiDays.textContent = `Tersebar di ${Number(s.hari_aktif || 0)} hari aktif`;
        if (kpiAvgDay) kpiAvgDay.textContent = money(s.rata_rata_harian);
        if (kpiAvgTrx) kpiAvgTrx.textContent = `Rata-rata/struk: ${money(s.rata_rata_transaksi)}`;

        if (kpiPeak && kpiPeakDate) {
            if (s.hari_tertinggi) {
                kpiPeak.textContent = money(s.hari_tertinggi.total_pendapatan);
                kpiPeak.classList.remove('text-muted');
                kpiPeakDate.textContent = `${s.hari_tertinggi.tanggal_label} (${s.hari_tertinggi.jumlah_transaksi} trx)`;
            } else {
                kpiPeak.textContent = 'Rp0';
                kpiPeak.classList.add('text-muted');
                kpiPeakDate.textContent = 'Belum ada transaksi pada periode ini';
            }
        }

        document.querySelectorAll('[data-revenue-periode]').forEach(btn => {
            btn.classList.toggle('active', btn.dataset.revenuePeriode === data.periode);
        });

        const rows = Array.isArray(data.daily_rows) ? data.daily_rows : [];
        if (tbody) {
            if (!rows.length) {
                tbody.innerHTML = `
                    <tr>
                        <td colspan="8" class="text-center text-muted py-4">
                            Belum ada ringkasan pendapatan pada rentang tanggal yang dipilih.
                        </td>
                    </tr>
                `;
            } else {
                tbody.innerHTML = rows.map(row => `
                    <tr>
                        <td>
                            <span class="fw-semibold text-dark">${escapeHtml(row.tanggal_label)}</span>
                            ${row.is_today ? '<span class="badge rounded-pill bg-success-subtle text-success border border-success-subtle ms-1" style="font-size: 0.68rem;">Hari Ini</span>' : ''}
                        </td>
                        <td class="text-center">
                            <span class="badge bg-light text-dark border px-3 py-1 rounded-pill fw-semibold">${Number(row.jumlah_transaksi)} trx</span>
                        </td>
                        <td class="text-end text-muted">${money(row.total_cash)}</td>
                        <td class="text-end text-muted">${money(row.total_qris)}</td>
                        <td class="text-end text-muted">${money(row.total_pajak)}</td>
                        <td class="text-end fw-bold text-success">${money(row.total_pendapatan)}</td>
                        <td class="text-center">
                            <span class="badge bg-success-subtle text-success border border-success-subtle rounded-pill px-2 py-1" style="font-size: 0.72rem;">${escapeHtml(row.persentase)}%</span>
                        </td>
                        <td class="text-end">
                            <a href="/transaksi?mulai=${encodeURIComponent(row.tanggal)}&sampai=${encodeURIComponent(row.tanggal)}" class="btn btn-sm btn-sajiwa-outline py-1 px-3">
                                <i class="bi bi-receipt me-1"></i>Lihat
                            </a>
                        </td>
                    </tr>
                `).join('');
            }
        }

        if (tfoot) {
            tfoot.classList.toggle('d-none', rows.length === 0);
            const setFoot = (id, text) => {
                const el = document.querySelector(id);
                if (el) el.textContent = text;
            };
            setFoot('#rev-foot-count', `${Number(s.total_transaksi || 0)} trx`);
            setFoot('#rev-foot-cash', money(s.total_cash));
            setFoot('#rev-foot-qris', money(s.total_qris));
            setFoot('#rev-foot-tax', money(s.total_pajak));
            setFoot('#rev-foot-total', money(s.total_pendapatan));
        }

        hideTooltip();
        renderChart();
    }

    async function fetchRevenueReport(queryString, nextBrowserUrl) {
        try {
            const resp = await fetch(`/api/pendapatan?${queryString}`, { headers: { 'Accept': 'application/json' } });
            if (!resp.ok) return false;
            const data = await resp.json();
            updateDomFromReport(data);
            if (nextBrowserUrl && window.history && window.history.replaceState) {
                window.history.replaceState(null, '', nextBrowserUrl);
            }
            return true;
        } catch (err) {
            return false;
        }
    }

    svg.addEventListener('mouseleave', hideTooltip);
    wrap.addEventListener('mouseleave', hideTooltip);

    document.querySelectorAll('[data-chart-mode]').forEach(btn => {
        btn.addEventListener('click', () => {
            chartMode = btn.dataset.chartMode || 'bar';
            document.querySelectorAll('[data-chart-mode]').forEach(b => b.classList.toggle('active', b === btn));
            hideTooltip();
            renderChart();
        });
    });

    document.querySelectorAll('[data-revenue-periode]').forEach(link => {
        link.addEventListener('click', async e => {
            e.preventDefault();
            const periode = link.dataset.revenuePeriode || '14d';
            const qs = `periode=${encodeURIComponent(periode)}`;
            const ok = await fetchRevenueReport(qs, `/?${qs}`);
            if (!ok) window.location.href = link.href;
        });
    });

    const filterForm = document.querySelector('#revenue-filter-form');
    if (filterForm) {
        filterForm.addEventListener('submit', async e => {
            e.preventDefault();
            const startVal = document.querySelector('#rev-start')?.value || '';
            const endVal = document.querySelector('#rev-end')?.value || '';
            const params = new URLSearchParams();
            if (startVal) params.set('mulai', startVal);
            if (endVal) params.set('sampai', endVal);
            const qs = params.toString();
            const ok = await fetchRevenueReport(qs, qs ? `/?${qs}` : '/');
            if (!ok) filterForm.submit();
        });
    }

    const resetBtn = document.querySelector('#rev-reset-btn');
    if (resetBtn) {
        resetBtn.addEventListener('click', async e => {
            e.preventDefault();
            const ok = await fetchRevenueReport('periode=14d', '/');
            if (!ok) window.location.href = resetBtn.href;
        });
    }

    renderChart();
}

document.addEventListener('DOMContentLoaded', () => {
    initNotificationCenter();
    initRevenueChart();

    const buttons = document.querySelectorAll('.product-choice');
    const list = document.querySelector('#cart-items');
    const subtotalEl = document.querySelector('#cart-subtotal');
    const taxEl = document.querySelector('#cart-tax');
    const totalEl = document.querySelector('#cart-total');
    const dataEl = document.querySelector('#cart-data');
    const paymentInput = document.querySelector('#payment');
    const paymentMethodRadios = document.querySelectorAll('input[name="metode_pembayaran"]');
    const qrisInfo = document.querySelector('#qris-info');
    const categoryBar = document.querySelector('#kasir-category-bar');
    const categoryPills = document.querySelectorAll('.category-pill');
    const productItems = document.querySelectorAll('.kasir-product-item');
    const visibleCountEl = document.querySelector('#visible-product-count');
    const emptyCategoryState = document.querySelector('#empty-category-state');

    // Filter kategori di halaman Kasir (berjalan walau produk kosong)
    if (categoryPills.length) {
        categoryPills.forEach(pill => {
            pill.addEventListener('click', () => {
                const selected = pill.dataset.categoryFilter;
                const isServerFiltered = categoryBar && categoryBar.dataset.serverFiltered === 'true';

                if (isServerFiltered) {
                    window.location.href = selected === 'all' ? '/kasir' : `/kasir?kategori=${encodeURIComponent(selected)}`;
                    return;
                }

                categoryPills.forEach(p => p.classList.remove('active'));
                pill.classList.add('active');

                let visibleCount = 0;
                productItems.forEach(item => {
                    const match = selected === 'all' || item.dataset.category === selected;
                    item.classList.toggle('d-none', !match);
                    if (match) visibleCount++;
                });

                if (visibleCountEl) {
                    visibleCountEl.textContent = visibleCount;
                }
                if (emptyCategoryState) {
                    emptyCategoryState.classList.toggle('d-none', visibleCount > 0 || !productItems.length);
                }
            });
        });
    }

    if (!buttons.length) return;

    const cart = {};
    let currentTotal = 0;
    const money = n => 'Rp' + Number(n).toLocaleString('id-ID');

    function getSelectedMethod() {
        const checked = document.querySelector('input[name="metode_pembayaran"]:checked');
        return checked ? checked.value : 'Cash';
    }

    function syncPaymentMethod() {
        if (!paymentInput) return;
        const isQris = getSelectedMethod() === 'QRIS';
        if (qrisInfo) {
            qrisInfo.classList.toggle('d-none', !isQris);
        }
        if (isQris) {
            paymentInput.value = currentTotal > 0 ? currentTotal : '';
            paymentInput.readOnly = true;
            paymentInput.classList.add('bg-light');
        } else {
            paymentInput.readOnly = false;
            paymentInput.classList.remove('bg-light');
        }
    }

    function draw() {
        list.innerHTML = '';
        let subtotal = 0;
        let taxableSubtotal = 0;
        Object.values(cart).forEach(i => {
            const lineSubtotal = i.price * i.qty;
            subtotal += lineSubtotal;
            if (i.taxable) {
                taxableSubtotal += lineSubtotal;
            }
            const remainingAfterCart = i.stock - i.qty;
            const stockNote = remainingAfterCart <= 5 ? ` · Sisa stok: ${remainingAfterCart}` : '';
            const row = document.createElement('div');
            row.className = 'cart-line d-flex justify-content-between align-items-center';
            const taxLabel = i.taxable ? ' · +Pajak 10%' : '';
            row.innerHTML = `<span>${escapeHtml(i.name)}<small class="d-block text-muted">${money(i.price)} × ${i.qty}${taxLabel}${stockNote}</small></span><button type="button" class="btn btn-sm btn-outline-danger" data-remove="${escapeHtml(i.id)}">×</button>`;
            list.append(row);
        });

        if (!Object.keys(cart).length) {
            list.innerHTML = '<p class="text-muted">Belum ada produk.</p>';
        }

        const tax = Math.round(taxableSubtotal * 0.10);
        const total = subtotal + tax;
        currentTotal = total;

        if (subtotalEl) subtotalEl.textContent = money(subtotal);
        if (taxEl) taxEl.textContent = money(tax);
        totalEl.textContent = money(total);
        dataEl.value = Object.values(cart).map(i => `${i.id}:${i.qty}`).join(',');
        syncPaymentMethod();
    }

    buttons.forEach(b => {
        b.addEventListener('click', () => {
            const id = b.dataset.id;
            if (!cart[id]) {
                cart[id] = {
                    id,
                    name: b.dataset.name,
                    price: Number(b.dataset.price),
                    qty: 0,
                    stock: Number(b.dataset.stock),
                    taxable: b.dataset.taxable === '1'
                };
            }
            if (cart[id].qty < cart[id].stock) {
                cart[id].qty++;
            } else {
                showToast({
                    title: 'Batas Stok Tercapai',
                    message: `Stok ${cart[id].name} hanya tersedia ${cart[id].stock} unit.`,
                    tone: 'warning'
                });
            }
            draw();
        });
    });

    list.addEventListener('click', e => {
        const id = e.target.dataset.remove;
        if (id) {
            delete cart[id];
            draw();
        }
    });

    paymentMethodRadios.forEach(radio => {
        radio.addEventListener('change', () => {
            if (getSelectedMethod() === 'Cash' && paymentInput) {
                paymentInput.value = '';
                paymentInput.focus();
            }
            syncPaymentMethod();
        });
    });

    const checkoutForm = document.querySelector('#checkout-form');
    if (checkoutForm) {
        checkoutForm.addEventListener('submit', e => {
            if (!Object.keys(cart).length) {
                e.preventDefault();
                alert('Keranjang masih kosong.');
                return;
            }
            if (getSelectedMethod() === 'QRIS' && paymentInput) {
                paymentInput.value = currentTotal;
            }
        });
    }

    draw();
});
