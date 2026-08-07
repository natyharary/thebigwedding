// THE BIG WEDDING — chaos.js
// Splash gate + audio gating, mute persistence, fake hit counter,
// title marquee, cube pause toggle, cursor sparkle trail.
(function () {
  "use strict";

  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // ---------- Splash gate + audio ----------
  var gate = document.getElementById("splash-gate");
  var bgm = document.getElementById("bgm");
  var muteBtn = document.getElementById("mute-btn");

  function setMuted(muted) {
    if (!bgm) return;
    bgm.muted = muted;
    localStorage.setItem("bigwedding_muted", muted ? "1" : "0");
    if (muteBtn) muteBtn.textContent = muted ? "🔇" : "🔊";
  }

  if (gate) {
    gate.addEventListener("click", function enter() {
      gate.classList.add("hidden");
      if (bgm) {
        var wantMuted = localStorage.getItem("bigwedding_muted") === "1";
        setMuted(wantMuted);
        bgm.play().catch(function () { /* autoplay blocked, user already clicked so retry silently fails ok */ });
      }
      gate.removeEventListener("click", enter);
    });
  }

  if (muteBtn) {
    muteBtn.addEventListener("click", function () {
      setMuted(!(bgm && bgm.muted));
    });
  }

  // ---------- Fake hit counter ----------
  var counterEl = document.getElementById("hit-counter-digits");
  if (counterEl) {
    var count = parseInt(localStorage.getItem("bigwedding_hits") || "133742", 10);
    count += 1;
    localStorage.setItem("bigwedding_hits", String(count));
    var digits = String(count).padStart(7, "0").split("");
    counterEl.innerHTML = digits.map(function (d) { return "<span>" + d + "</span>"; }).join("");
  }

  // ---------- Scrolling document title ----------
  if (!reduceMotion) {
    var baseTitle = "✨ מזל טוב עומר ושחר ✨ ";
    var scrollTitle = baseTitle + baseTitle;
    var titlePos = 0;
    setInterval(function () {
      document.title = scrollTitle.substring(titlePos, titlePos + baseTitle.length);
      titlePos = (titlePos + 1) % baseTitle.length;
    }, 350);
  }

  // ---------- Cube pause/spin toggle ----------
  var cube = document.querySelector(".cube");
  var cubeBtn = document.getElementById("cube-toggle");
  if (cube && cubeBtn) {
    cubeBtn.addEventListener("click", function () {
      cube.classList.toggle("paused");
      cubeBtn.textContent = cube.classList.contains("paused") ? "▶ סובב" : "⏸ עצור";
    });
  }

  // ---------- Cursor sparkle trail ----------
  if (!reduceMotion && window.matchMedia("(pointer: fine)").matches) {
    var colors = ["#ff00ff", "#00ffff", "#ffff00", "#00ff00"];
    var last = 0;
    document.addEventListener("mousemove", function (e) {
      var now = Date.now();
      if (now - last < 40) return; // throttle
      last = now;
      var star = document.createElement("div");
      star.textContent = "✦";
      star.style.position = "fixed";
      star.style.left = e.clientX + "px";
      star.style.top = e.clientY + "px";
      star.style.color = colors[Math.floor(Math.random() * colors.length)];
      star.style.pointerEvents = "none";
      star.style.zIndex = "9999";
      star.style.fontSize = "16px";
      star.style.transition = "transform 0.6s ease-out, opacity 0.6s ease-out";
      document.body.appendChild(star);
      requestAnimationFrame(function () {
        star.style.transform = "translateY(-20px) scale(0.3)";
        star.style.opacity = "0";
      });
      setTimeout(function () { star.remove(); }, 650);
    });
  }
})();
