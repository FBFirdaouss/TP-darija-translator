const openPanelBtn = document.getElementById("openPanelBtn");
const openPanelStatus = document.getElementById("openPanelStatus");

let activeTabId;

openPanelBtn.disabled = true;

chrome.tabs.query({ active: true, currentWindow: true }).then(([tab]) => {
    if (!tab?.id) {
        throw new Error("Aucun onglet actif trouvé.");
    }

    activeTabId = tab.id;
    openPanelBtn.disabled = false;
}).catch((error) => {
    openPanelStatus.textContent = "Impossible de détecter l’onglet actif.";
    console.error("Erreur de récupération de l’onglet actif :", error);
});

openPanelBtn.addEventListener("click", async () => {
    if (!activeTabId) {
        return;
    }

    openPanelBtn.disabled = true;
    openPanelStatus.textContent = "";

    try {
        await chrome.sidePanel.open({ tabId: activeTabId });
        window.close();
    } catch (error) {
        openPanelStatus.textContent = "Impossible d’ouvrir le traducteur. Réessayez.";
        openPanelBtn.disabled = false;
        console.error("Erreur d’ouverture du panneau latéral :", error);
    }
});
