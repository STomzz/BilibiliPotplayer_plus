// ==UserScript==
// @name         BilibiliPotPlayer
// @icon         https://www.bilibili.com/favicon.ico?v=1
// @namespace    https://github.com/chen310
// @version      1.2.0
// @description  Use PotPlayer to play Bilibili videos with danmaku support
// @author       chen310
// @match        https://www.bilibili.com/*
// @match        https://space.bilibili.com/*
// @match        https://live.bilibili.com/*
// @match        https://link.bilibili.com/*
// @match        https://search.bilibili.com/*
// @match        https://t.bilibili.com/*
// @grant        none
// ==/UserScript==

(function () {
    "use strict";

    // Skip blanc page for live
    if (window.location.href.indexOf("live.bilibili.com/blanc") !== -1) {
        return;
    }

    var protocol = "bilibili-player";

    // Create button
    var img = document.createElement("img");
    img.id = "btnPotplayer";
    img.src = "https://www.bilibili.com/favicon.ico";
    img.style.cssText = "width:50px;height:50px;position:fixed;cursor:pointer;right:30px;bottom:70px;z-index:9999;background:#00a1d6;border-radius:8px;padding:10px;";
    img.title = "Use PotPlayer to play";

    img.onclick = function () {
        var url = window.location.href;

        // Handle space.bilibili.com special case
        if (url.indexOf("space.bilibili.com") !== -1) {
            if (url.indexOf("/video") !== -1 || url.indexOf("/audio") !== -1) {
                var activeInput = document.querySelector(".is-active input");
                var order = activeInput ? activeInput.value : "";
                if (url.search("order=") !== -1) {
                    url = url.replace(/order=([a-zA-Z]+)/, "order=" + order);
                } else {
                    url = url + (url.indexOf("?") !== -1 ? "&" : "?") + "order=" + order;
                }
            }
        }

        // Open with custom protocol
        url = protocol + "://" + url;
        window.open(url, "_self");
    };

    document.body.appendChild(img);
})();
