/* ── Phone Remote Control ── */

let connected = false;
let refreshInterval = null;
let refreshRate = 3; // FPS
let deviceWidth = 1080;
let deviceHeight = 1920;
let isDragging = false;
let dragStart = null;
let allApps = [];
let currentFilePath = "/sdcard/";
let frameCount = 0;
let lastFpsTime = Date.now();

// ── Init ──

document.addEventListener("DOMContentLoaded", () => {
    setupTabs();
    setupScreenTouch();
    setupKeyboard();
    refreshDevices();
});

// ── API Helpers ──

async function apiFetch(url) {
    const res = await fetch(url);
    return res.json();
}

async function apiPost(url) {
    await fetch(url, { method: "POST" });
}

async function apiPostJson(url, data) {
    await fetch(url, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data),
    });
}

// ── Devices ──

async function refreshDevices() {
    const data = await apiFetch("/api/devices");
    const sel = document.getElementById("deviceSelect");
    const current = sel.value;

    sel.innerHTML = '<option value="">-- Select device --</option>';
    for (const d of data.devices) {
        const opt = document.createElement("option");
        opt.value = d.serial;
        opt.textContent = (d.model || d.serial) + (d.type === "wifi" ? " 📡" : " 🔌");
        sel.appendChild(opt);
    }

    // Auto-select first device or restore selection
    if (data.devices.length === 1) {
        sel.value = data.devices[0].serial;
        selectDevice(data.devices[0].serial);
    } else if (current && data.devices.some(d => d.serial === current)) {
        sel.value = current;
    }

    sel.onchange = () => selectDevice(sel.value);
}

async function selectDevice(serial) {
    if (!serial) {
        setDisconnected();
        return;
    }
    await apiPostJson("/api/select-device", { serial });
    setConnected();
    loadDeviceInfo();
    loadScreenSize();
    startScreenRefresh();
    updateWifiStatus();
}

function setConnected() {
    connected = true;
    document.getElementById("statusDot").className = "status-dot connected";
    document.getElementById("statusText").textContent = "Connected";
    document.getElementById("noDevice").classList.add("hidden");
}

function setDisconnected() {
    connected = false;
    document.getElementById("statusDot").className = "status-dot disconnected";
    document.getElementById("statusText").textContent = "Not connected";
    document.getElementById("noDevice").classList.remove("hidden");
    stopScreenRefresh();
}

// ── Device Info ──

async function loadDeviceInfo() {
    const info = await apiFetch("/api/info");
    const el = document.getElementById("deviceInfo");

    let batteryColor = "#2ecc71";
    if (info.battery_level < 20) batteryColor = "#e74c3c";
    else if (info.battery_level < 50) batteryColor = "#f39c12";

    el.innerHTML = `
        <div class="info-item">
            <div class="label">Model</div>
            <div class="value">${info.model || "?"}</div>
        </div>
        <div class="info-item">
            <div class="label">Brand</div>
            <div class="value">${info.brand || "?"}</div>
        </div>
        <div class="info-item">
            <div class="label">Android</div>
            <div class="value">${info.android || "?"}</div>
        </div>
        <div class="info-item">
            <div class="label">Screen</div>
            <div class="value">${info.resolution || "?"}</div>
        </div>
        <div class="info-item full">
            <div class="label">Battery ${info.battery_level || 0}% — ${info.battery_status || ""}</div>
            <div class="battery-bar">
                <div class="battery-fill" style="width:${info.battery_level||0}%;background:${batteryColor}"></div>
            </div>
        </div>
        ${info.ip ? `<div class="info-item full"><div class="label">IP</div><div class="value">${info.ip}</div></div>` : ""}
    `;
}

async function loadScreenSize() {
    const data = await apiFetch("/api/screen-size");
    deviceWidth = data.width;
    deviceHeight = data.height;
}

// ── Screen Refresh ──

function startScreenRefresh() {
    stopScreenRefresh();
    refreshScreen();
    refreshInterval = setInterval(refreshScreen, 1000 / refreshRate);
}

function stopScreenRefresh() {
    if (refreshInterval) {
        clearInterval(refreshInterval);
        refreshInterval = null;
    }
}

function refreshScreen() {
    if (!connected) return;
    const img = document.getElementById("screenImg");
    const newImg = new Image();
    newImg.onload = () => {
        img.src = newImg.src;
        frameCount++;
        const now = Date.now();
        if (now - lastFpsTime >= 1000) {
            document.getElementById("fpsDisplay").textContent =
                frameCount + " FPS";
            frameCount = 0;
            lastFpsTime = now;
        }
    };
    newImg.onerror = () => {
        // Device may have disconnected
    };
    newImg.src = "/api/screen?t=" + Date.now();
}

function setRefreshRate(val) {
    refreshRate = parseInt(val);
    document.getElementById("fpsLabel").textContent = refreshRate + " FPS";
    if (connected) startScreenRefresh();
}

// ── Screen Touch Handling ──

function setupScreenTouch() {
    const container = document.getElementById("screenContainer");
    const img = document.getElementById("screenImg");

    // Prevent context menu on the screen
    container.addEventListener("contextmenu", (e) => e.preventDefault());

    // Mouse events
    img.addEventListener("mousedown", onPointerDown);
    img.addEventListener("mousemove", onPointerMove);
    img.addEventListener("mouseup", onPointerUp);
    img.addEventListener("mouseleave", onPointerUp);

    // Touch events for mobile browsers
    img.addEventListener("touchstart", (e) => {
        e.preventDefault();
        const t = e.touches[0];
        onPointerDown({ clientX: t.clientX, clientY: t.clientY, target: img, button: 0 });
    });
    img.addEventListener("touchmove", (e) => {
        e.preventDefault();
        const t = e.touches[0];
        onPointerMove({ clientX: t.clientX, clientY: t.clientY, target: img });
    });
    img.addEventListener("touchend", (e) => {
        e.preventDefault();
        onPointerUp({});
    });
}

function imgToDevice(clientX, clientY) {
    const img = document.getElementById("screenImg");
    const rect = img.getBoundingClientRect();
    const x = clientX - rect.left;
    const y = clientY - rect.top;
    const scaleX = deviceWidth / rect.width;
    const scaleY = deviceHeight / rect.height;
    return {
        x: Math.round(x * scaleX),
        y: Math.round(y * scaleY),
        imgX: x,
        imgY: y,
    };
}

function onPointerDown(e) {
    if (!connected) return;
    isDragging = true;
    const pos = imgToDevice(e.clientX, e.clientY);
    dragStart = { ...pos, time: Date.now() };
    showTouchIndicator(pos.imgX, pos.imgY);
}

function onPointerMove(e) {
    if (!isDragging || !dragStart) return;
    // Could show swipe line here
}

function onPointerUp(e) {
    if (!isDragging || !dragStart) {
        isDragging = false;
        return;
    }

    const end = e.clientX != null
        ? imgToDevice(e.clientX, e.clientY)
        : dragStart;

    const dx = end.x - dragStart.x;
    const dy = end.y - dragStart.y;
    const dist = Math.sqrt(dx * dx + dy * dy);
    const elapsed = Date.now() - dragStart.time;

    if (dist < 30) {
        // Tap (or long press if held > 500ms)
        if (elapsed > 500) {
            apiPostJson("/api/long-press", {
                x: dragStart.x,
                y: dragStart.y,
                duration: Math.min(elapsed, 2000),
            });
        } else {
            apiPostJson("/api/tap", { x: dragStart.x, y: dragStart.y });
        }
    } else {
        // Swipe
        const duration = Math.max(100, Math.min(elapsed, 1000));
        apiPostJson("/api/swipe", {
            x1: dragStart.x,
            y1: dragStart.y,
            x2: end.x,
            y2: end.y,
            duration: duration,
        });
    }

    fadeTouchIndicator();
    isDragging = false;
    dragStart = null;
}

function showTouchIndicator(x, y) {
    const el = document.getElementById("touchIndicator");
    el.className = "touch-indicator active";
    el.style.left = x + "px";
    el.style.top = y + "px";
}

function fadeTouchIndicator() {
    const el = document.getElementById("touchIndicator");
    el.className = "touch-indicator fade";
    setTimeout(() => {
        el.className = "touch-indicator";
    }, 300);
}

// ── Swipe Directions ──

function swipeDir(dir) {
    const cx = deviceWidth / 2;
    const cy = deviceHeight / 2;
    const dist = Math.min(deviceWidth, deviceHeight) / 3;
    const moves = {
        up:    { x1: cx, y1: cy + dist, x2: cx, y2: cy - dist },
        down:  { x1: cx, y1: cy - dist, x2: cx, y2: cy + dist },
        left:  { x1: cx + dist, y1: cy, x2: cx - dist, y2: cy },
        right: { x1: cx - dist, y1: cy, x2: cx + dist, y2: cy },
    };
    apiPostJson("/api/swipe", { ...moves[dir], duration: 300 });
}

function tapCenter() {
    apiPostJson("/api/tap", { x: deviceWidth / 2, y: deviceHeight / 2 });
}

// ── Keyboard Handling ──

function setupKeyboard() {
    document.addEventListener("keydown", (e) => {
        // Don't capture when typing in inputs
        if (e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA" || e.target.tagName === "SELECT") return;
        if (!connected) return;

        const keyMap = {
            "Backspace": "back",
            "Home": "home",
            "Escape": "back",
            "ArrowUp": null,
            "ArrowDown": null,
            "ArrowLeft": null,
            "ArrowRight": null,
        };

        if (e.key === "ArrowUp") { e.preventDefault(); swipeDir("up"); return; }
        if (e.key === "ArrowDown") { e.preventDefault(); swipeDir("down"); return; }
        if (e.key === "ArrowLeft") { e.preventDefault(); swipeDir("left"); return; }
        if (e.key === "ArrowRight") { e.preventDefault(); swipeDir("right"); return; }

        if (keyMap[e.key] !== undefined) {
            e.preventDefault();
            apiPostJson("/api/key", { key: keyMap[e.key] });
            return;
        }

        if (e.key === "Enter") {
            e.preventDefault();
            apiPostJson("/api/key", { key: "enter" });
        }
    });
}

// ── Text Input ──

function sendText() {
    const el = document.getElementById("textInput");
    const text = el.value.trim();
    if (!text) return;
    apiPostJson("/api/text", { text });
    el.value = "";
    toast("Text sent");
}

// ── Screenshot ──

async function saveScreenshot() {
    const res = await fetch("/api/save-screenshot", { method: "POST" });
    const data = await res.json();
    if (data.ok) {
        toast("📸 Saved: " + data.path);
    } else {
        toast("❌ Error: " + (data.error || "unknown"));
    }
}

// ── Rotation ──

let autoRotate = true;
function toggleRotation() {
    autoRotate = !autoRotate;
    if (autoRotate) {
        apiPostJson("/api/rotate", { auto: true });
        toast("🔄 Auto rotate: ON");
    } else {
        apiPostJson("/api/rotate", { auto: false, orientation: 1 });
        toast("🔄 Landscape");
    }
    // Reload screen size after rotation
    setTimeout(loadScreenSize, 500);
}

// ── Tabs ──

function setupTabs() {
    document.querySelectorAll(".tab").forEach((tab) => {
        tab.addEventListener("click", () => {
            document.querySelectorAll(".tab").forEach(t => t.classList.remove("active"));
            document.querySelectorAll(".tab-content").forEach(c => c.classList.remove("active"));
            tab.classList.add("active");
            document.getElementById("tab-" + tab.dataset.tab).classList.add("active");
        });
    });
}

// ── Apps ──

async function loadApps() {
    const thirdParty = document.getElementById("thirdPartyOnly").checked;
    const data = await apiFetch("/api/apps?third_party=" + thirdParty);
    allApps = data.apps;
    renderApps(allApps);
    toast(`📦 ${allApps.length} apps`);
}

function filterApps() {
    const q = document.getElementById("appSearch").value.toLowerCase();
    const filtered = allApps.filter(a => a.package.toLowerCase().includes(q));
    renderApps(filtered);
}

function renderApps(apps) {
    const el = document.getElementById("appList");
    if (!apps.length) {
        el.innerHTML = '<p class="placeholder">Not found</p>';
        return;
    }
    el.innerHTML = apps.map(a => `
        <div class="app-item">
            <span>${a.package}</span>
            <div class="app-actions">
                <button onclick="launchApp('${a.package}')" title="Open">▶️</button>
                <button onclick="stopApp('${a.package}')" title="Stop">⏹️</button>
                <button onclick="removeApp('${a.package}')" title="Uninstall">🗑️</button>
            </div>
        </div>
    `).join("");
}

async function launchApp(pkg) {
    await apiPostJson("/api/launch", { package: pkg });
    toast("▶️ Opening " + pkg.split(".").pop());
}

async function stopApp(pkg) {
    await apiPostJson("/api/force-stop", { package: pkg });
    toast("⏹️ Stopped " + pkg.split(".").pop());
}

async function removeApp(pkg) {
    if (!confirm("Uninstall " + pkg + "?")) return;
    const res = await fetch("/api/uninstall", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ package: pkg }),
    });
    const data = await res.json();
    toast(data.result || "Done");
    loadApps();
}

async function installApk(input) {
    if (!input.files.length) return;
    const form = new FormData();
    form.append("file", input.files[0]);
    toast("📥 Installing...");
    const res = await fetch("/api/install", { method: "POST", body: form });
    const data = await res.json();
    toast(data.result || "Done");
    input.value = "";
}

// ── Files ──

async function loadFiles(path) {
    if (path) document.getElementById("currentPath").value = path;
    currentFilePath = document.getElementById("currentPath").value;
    if (!currentFilePath.endsWith("/")) currentFilePath += "/";
    document.getElementById("currentPath").value = currentFilePath;

    const data = await apiFetch("/api/files?path=" + encodeURIComponent(currentFilePath));
    renderFiles(data.files);
}

function navigateUp() {
    let p = currentFilePath.replace(/\/$/, "");
    const idx = p.lastIndexOf("/");
    if (idx > 0) p = p.substring(0, idx + 1);
    else p = "/";
    loadFiles(p);
}

function renderFiles(files) {
    const el = document.getElementById("fileList");
    if (!files || !files.length) {
        el.innerHTML = '<p class="placeholder">Folder is empty</p>';
        return;
    }
    el.innerHTML = files.map(f => {
        const icon = f.is_dir ? "📁" : getFileIcon(f.name);
        const size = f.is_dir ? "" : formatSize(f.size);
        return `
            <div class="file-item" onclick="${f.is_dir
                ? `loadFiles('${currentFilePath}${f.name}/')`
                : `downloadFile('${currentFilePath}${f.name}')`
            }">
                <span class="file-icon">${icon}</span>
                <span class="file-name">${f.name}</span>
                <span class="file-size">${size}</span>
            </div>
        `;
    }).join("");
}

function getFileIcon(name) {
    const ext = name.split(".").pop().toLowerCase();
    const icons = {
        jpg: "🖼️", jpeg: "🖼️", png: "🖼️", gif: "🖼️", webp: "🖼️",
        mp4: "🎬", mkv: "🎬", avi: "🎬", mov: "🎬",
        mp3: "🎵", flac: "🎵", wav: "🎵", ogg: "🎵",
        pdf: "📄", doc: "📝", docx: "📝", txt: "📝",
        apk: "📦", zip: "🗜️", rar: "🗜️", "7z": "🗜️",
    };
    return icons[ext] || "📄";
}

function formatSize(size) {
    const n = parseInt(size);
    if (isNaN(n)) return size;
    if (n < 1024) return n + " B";
    if (n < 1024 * 1024) return (n / 1024).toFixed(1) + " KB";
    if (n < 1024 * 1024 * 1024) return (n / 1024 / 1024).toFixed(1) + " MB";
    return (n / 1024 / 1024 / 1024).toFixed(1) + " GB";
}

function downloadFile(path) {
    window.open("/api/pull?path=" + encodeURIComponent(path), "_blank");
}

async function pushFile(input) {
    if (!input.files.length) return;
    const form = new FormData();
    form.append("file", input.files[0]);
    form.append("path", currentFilePath);
    toast("📤 Uploading...");
    const res = await fetch("/api/push", { method: "POST", body: form });
    const data = await res.json();
    toast(data.result || "Done");
    input.value = "";
    loadFiles();
}

// ── Toast ──

function toast(msg) {
    const el = document.getElementById("toast");
    el.textContent = msg;
    el.classList.add("show");
    clearTimeout(el._timer);
    el._timer = setTimeout(() => el.classList.remove("show"), 2500);
}

// ── scrcpy ──

let scrcpyRunning = false;

async function toggleScrcpy() {
    if (scrcpyRunning) {
        await fetch("/api/scrcpy/stop", { method: "POST" });
        scrcpyRunning = false;
        updateScrcpyUI();
        startScreenRefresh();
        toast("scrcpy off — using screenshot mode");
    } else {
        const res = await fetch("/api/scrcpy/start", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ turn_screen_off: false }),
        });
        const data = await res.json();
        if (data.ok) {
            scrcpyRunning = true;
            updateScrcpyUI();
            stopScreenRefresh();
            toast("🚀 scrcpy on — see the Phone Remote window");
        } else {
            toast("❌ " + (data.error || "Failed to start scrcpy"));
        }
    }
}

function updateScrcpyUI() {
    const btn = document.getElementById("scrcpyBtn");
    const overlay = document.getElementById("scrcpyOverlay");
    const icon = document.getElementById("scrcpyIcon");

    if (scrcpyRunning) {
        btn.classList.add("active");
        overlay.classList.remove("hidden");
        icon.textContent = "⏹️";
    } else {
        btn.classList.remove("active");
        overlay.classList.add("hidden");
        icon.textContent = "🚀";
    }
}

async function checkScrcpyStatus() {
    try {
        const data = await apiFetch("/api/scrcpy/status");
        scrcpyRunning = data.running;
        updateScrcpyUI();
    } catch (e) {}
}

// Check scrcpy on load
setTimeout(checkScrcpyStatus, 2000);

// ── Open URL ──

function openUrl() {
    const el = document.getElementById("urlInput");
    const url = el.value.trim();
    if (!url) return;
    apiPostJson("/api/open-url", { url });
    el.value = "";
    toast("🌐 Opening: " + url);
}


// ── Wi-Fi ──

async function connectWifi() {
    toast("📡 Connecting to Wi-Fi...");
    const res = await fetch("/api/wifi/tcpip", { method: "POST" });
    const data = await res.json();
    if (data.ok) {
        toast("📡 Wi-Fi: " + data.addr);
        setTimeout(refreshDevices, 1000);
    } else {
        toast("❌ " + (data.error || data.result));
    }
    updateWifiStatus();
}

async function returnUsb() {
    await fetch("/api/wifi/usb", { method: "POST" });
    toast("🔌 Back to USB");
    setTimeout(refreshDevices, 1000);
    updateWifiStatus();
}

async function updateWifiStatus() {
    try {
        const data = await apiFetch("/api/wifi/status");
        const el = document.getElementById("wifiType");
        if (el) {
            el.textContent = data.type === "wifi" ? "Wi-Fi 📡 (" + data.ip + ")" : "USB 🔌";
        }
    } catch (e) {}
}

// ── Elements ──

async function loadElements() {
    const data = await apiFetch("/api/elements");
    const el = document.getElementById("elementList");
    if (!data.elements || !data.elements.length) {
        el.innerHTML = '<p class="placeholder">No elements found</p>';
        return;
    }
    el.innerHTML = data.elements.map(e => {
        const tags = [];
        if (e.password) tags.push("🔒");
        else if (e.editable) tags.push("⌨️");
        else if (e.clickable) tags.push("👆");
        const label = e.text || e.desc || e.id || e["class"];
        const tagStr = tags.length ? tags.join("") + " " : "";
        return '<div class="app-item" onclick="tapElement(' + e.x + ',' + e.y + ')" style="cursor:pointer">' +
            '<span>' + tagStr + '#' + e.index + ' ' + escapeHtml(label) + '</span>' +
            '<span style="color:var(--text-dim);font-size:11px">(' + e.x + ',' + e.y + ')</span>' +
            '</div>';
    }).join("");
    toast("📋 " + data.elements.length + " elements");
}

function tapElement(x, y) {
    apiPostJson("/api/tap", { x: x, y: y });
    toast("👆 Tap (" + x + "," + y + ")");
}

function escapeHtml(text) {
    var d = document.createElement("div");
    d.textContent = text || "";
    return d.innerHTML;
}
