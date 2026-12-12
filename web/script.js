const buttonBadge = document.getElementById("button-badge");
const buttonIndicator = document.getElementById("button-indicator");
const rfidBadge = document.getElementById("rfid-badge");
const rfidUid = document.getElementById("rfid-uid");
const rfidTs = document.getElementById("rfid-ts");
const ledBadge = document.getElementById("led-badge");
const ledToggle = document.getElementById("led-toggle");

function setBadge(el, on) {
  el.textContent = on ? "ON" : "OFF";
  el.classList.toggle("on", on);
  el.classList.toggle("off", !on);
}

async function refreshStatus() {
  try {
    const res = await fetch("/api/status");
    const data = await res.json();

    setBadge(buttonBadge, data.button_pressed);
    buttonIndicator.classList.toggle("active", data.button_pressed);

    setBadge(ledBadge, data.led);

    if (data.last_card_uid) {
      rfidUid.textContent = data.last_card_uid;
      rfidBadge.textContent = "SEEN";
      rfidBadge.classList.add("on");
      if (data.last_card_ts) {
        const d = new Date(data.last_card_ts * 1000);
        rfidTs.textContent = "last seen " + d.toLocaleTimeString();
      }
    }
  } catch (err) {
    console.error("status poll failed", err);
  }
}

ledToggle.addEventListener("click", async () => {
  ledToggle.disabled = true;
  try {
    await fetch("/api/led", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: "toggle" }),
    });
    await refreshStatus();
  } finally {
    ledToggle.disabled = false;
  }
});

refreshStatus();
setInterval(refreshStatus, 1000);
