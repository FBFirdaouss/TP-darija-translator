chrome.runtime.onInstalled.addListener(() => {
    chrome.contextMenus.create({
        id: "translate-darija",
        title: "Traduire en Darija",
        contexts: ["selection"]
    });
});

// Register a right-click menu item that appears when the user selects text.
chrome.contextMenus.onClicked.addListener((info, tab) => {
    if (info.menuItemId === "translate-darija" && info.selectionText) {

        // Pass the selected text to the side panel so it can prefill the input field.
        chrome.storage.local.set({
            selectedText: info.selectionText
        });

        // Open the translator side panel in the window where the selection was made.
        chrome.sidePanel.open({
            windowId: tab.windowId
        });
    }
});
