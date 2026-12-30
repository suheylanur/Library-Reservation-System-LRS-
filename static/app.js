// Kullanıcının seçtiği masa ID'si ve seçili saat (varsayılan 1 saat)
let selectedDeskId = null;
let selectedHours = 1;

// HTML'deki öğeleri id'leriyle yakalayıp değişkenlere alıyoruz
const deskGridEl = document.getElementById("desk-grid");
const occupancyTextEl = document.getElementById("occupancy-text");
const occupancyBarEl = document.getElementById("occupancy-bar");
const myResCardEl = document.getElementById("my-reservation-card");
const myResDetailsEl = document.getElementById("my-res-details");
const messageBoxEl = document.getElementById("message-box");
const bookingEmptyEl = document.getElementById("booking-empty");
const bookingFormEl = document.getElementById("booking-form");
const selectedDeskLabelEl = document.getElementById("selected-desk-label");

// Ekranda yeşil (success) veya kırmızı (error) bilgi kutusu gösterir
function showMessage(text, type) {
    messageBoxEl.textContent = text;
    messageBoxEl.className = `alert alert-${type}`;
}

// Bilgi kutusunu gizler
function clearMessage() {
    messageBoxEl.className = "alert hidden";
}

// Backend'den gelen 24 masayı haritaya buton olarak çizer
function renderDesks(desks) {
    // Önce eski butonları temizle ki üst üste binmesin
    deskGridEl.innerHTML = "";

    desks.forEach((desk) => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.classList.add("desk-btn");

        let statusText = "Müsait";
        if (desk.is_mine) {
            // Giriş yapan öğrencinin kendi masasıysa mavi yap ve tıklamayı kapat
            btn.classList.add("desk-mine");
            statusText = `${desk.until}'e kadar`;
            btn.disabled = true;
        } else if (desk.is_reserved) {
            // Başkası aldıysa kırmızı yap ve tıklamayı kapat
            btn.classList.add("desk-busy");
            statusText = `${desk.until}'e kadar`;
            btn.disabled = true;
        } else {
            // Müsaitse yeşil yap; seçiliyse kenarlık ekle ve tıklanınca selectDesk çalışsın
            btn.classList.add("desk-free");
            if (desk.id === selectedDeskId) {
                btn.classList.add("desk-selected");
            }
            btn.addEventListener("click", () => selectDesk(desk));
        }

        btn.innerHTML = `Masa ${desk.desk_number}<span class="desk-sub">${statusText}</span>`;
        deskGridEl.appendChild(btn);
    });
}

// Müsait bir masaya tıklandığında sağdaki rezervasyon formunu açar
function selectDesk(desk) {
    clearMessage();
    selectedDeskId = desk.id;
    selectedDeskLabelEl.textContent = `Masa ${desk.desk_number}`;
    bookingEmptyEl.classList.add("hidden");
    bookingFormEl.classList.remove("hidden");
    loadDesks();
}

// Sunucudan (/api/desks) güncel masa ve doluluk bilgilerini çeker
async function loadDesks() {
    const response = await fetch("/api/desks");
    // Oturum süresi dolduysa giriş sayfasına at
    if (response.status === 401) {
        window.location.href = "/login";
        return;
    }

    const data = await response.json();

    // Doluluk yüzdesini ve mavi çubuğu güncelle
    occupancyTextEl.textContent = `%${data.occupancy_percent} (${data.occupied_count} / ${data.total_desks} Masa)`;
    occupancyBarEl.style.width = `${data.occupancy_percent}%`;

    // Öğrencinin aktif rezervasyonu varsa üstteki kartı göster
    if (data.my_reservation) {
        const r = data.my_reservation;
        myResDetailsEl.textContent = `Masa ${r.desk_number} — ${r.start_time} - ${r.end_time} arası rezerve edildi.`;
        myResCardEl.classList.remove("hidden");
    } else {
        myResCardEl.classList.add("hidden");
    }

    renderDesks(data.desks);
}

// Süre seçme butonları
document.querySelectorAll(".duration-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
        document.querySelectorAll(".duration-btn").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        selectedHours = Number(btn.dataset.hours);
    });
});

// "Rezervasyonu Onayla" butonuna basıldığında sunucuya POST isteği atar
document.getElementById("confirm-btn").addEventListener("click", async () => {
    if (!selectedDeskId) return;

    const response = await fetch("/api/reserve", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ desk_id: selectedDeskId, duration: selectedHours }),
    });

    const data = await response.json();
    if (response.ok) {
        showMessage(data.message, "success");
        selectedDeskId = null;
        bookingFormEl.classList.add("hidden");
        bookingEmptyEl.classList.remove("hidden");
    } else {
        showMessage(data.error, "error");
    }

    loadDesks();
});

// "Rezervasyonu İptal Et" butonuna basıldığında sunucuya iptal isteği atar
document.getElementById("cancel-btn").addEventListener("click", async () => {
    const response = await fetch("/api/cancel", { method: "POST" });
    const data = await response.json();

    if (response.ok) {
        showMessage(data.message, "success");
    } else {
        showMessage(data.error, "error");
    }

    loadDesks();
});

// Sayfa ilk açıldığında masaları yükle
loadDesks();
