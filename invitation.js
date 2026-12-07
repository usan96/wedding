const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
// The same curve as --ease-out in styles.css.
const EASE_OUT = "cubic-bezier(0.22, 0.61, 0.36, 1)";
const revealTargets = document.querySelectorAll("[data-reveal]");

if (
  revealTargets.length &&
  "IntersectionObserver" in window &&
  !reduceMotion.matches
) {
  const revealObserver = new IntersectionObserver((entries) => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      entry.target.classList.add("is-revealed");
      revealObserver.unobserve(entry.target);
    }
  }, { rootMargin: "0px 0px -6% 0px" });

  // Anything already on screen stays visible; only what is still below the fold waits to be revealed.
  for (const target of revealTargets) {
    const box = target.getBoundingClientRect();
    if (box.top < window.innerHeight && box.bottom > 0) target.classList.add("is-revealed");
    else revealObserver.observe(target);
  }
  document.documentElement.classList.add("has-reveal");
}

const gallery = document.querySelector(".gallery");
const galleryDialog = gallery?.querySelector(".gallery-dialog");

// Thumbnails fade in over their average colour. Only script hides a photo, and only until it loads or fails.
if (gallery && !reduceMotion.matches) {
  for (const thumbnail of gallery.querySelectorAll(".gallery-photo img")) {
    if (thumbnail.complete) continue;
    const settle = () => thumbnail.classList.remove("is-waiting");
    thumbnail.addEventListener("load", settle, { once: true });
    thumbnail.addEventListener("error", settle, { once: true });
    thumbnail.classList.add("is-waiting");
  }
}

if (typeof galleryDialog?.showModal === "function") {
  const photos = [...gallery.querySelectorAll(".gallery-photo")];
  const stage = galleryDialog.querySelector(".gallery-stage");
  const fullPhoto = galleryDialog.querySelector(".gallery-full-photo");
  const message = galleryDialog.querySelector(".gallery-message");
  const position = galleryDialog.querySelector(".gallery-position");
  const controls = galleryDialog.querySelector(".gallery-controls");
  const canStep = photos.length > 1;
  const settleMs = 200;
  const preloaded = new Map();
  let currentPhoto = 0;
  let opener;
  let drag;
  let motion = 0;
  let pending;
  let suppressClick = false;

  function updatePhotoState() {
    if (!fullPhoto.complete) {
      fullPhoto.hidden = true;
      message.textContent = "사진을 불러오는 중이에요.";
      return;
    }

    const loaded = fullPhoto.naturalWidth > 0;
    fullPhoto.hidden = !loaded;
    message.textContent = loaded ? "" : "사진을 불러오지 못했어요.";
  }

  function preloadNeighbours() {
    if (!canStep || !galleryDialog.open) return;
    for (const step of [1, -1]) {
      const href = photos[(currentPhoto + step + photos.length) % photos.length].href;
      if (preloaded.has(href)) continue;
      const image = new Image();
      image.decoding = "async";
      image.src = href;
      preloaded.set(href, image);
    }
  }

  // Moves the photo; with a duration it eases there, without one it follows the finger exactly.
  function place(x, y, opacity, duration = 0) {
    const ms = reduceMotion.matches ? 0 : duration;
    fullPhoto.style.transition = ms ? `transform ${ms}ms ${EASE_OUT}, opacity ${ms}ms ${EASE_OUT}` : "none";
    fullPhoto.style.transform = x || y ? `translate3d(${x}px, ${y}px, 0)` : "";
    fullPhoto.style.opacity = opacity === 1 ? "" : String(opacity);
    return ms;
  }

  // Runs `action` once the release animation ends, unless something newer has moved the photo since.
  function later(ms, action) {
    const token = ++motion;
    if (!ms) {
      action();
      return;
    }
    pending = action;
    window.setTimeout(() => {
      if (token !== motion) return;
      pending = undefined;
      action();
    }, ms);
  }

  // A new press or step finishes the animation in progress at once instead of dropping it.
  function finishMotion() {
    const action = pending;
    pending = undefined;
    motion += 1;
    action?.();
  }

  function cancelMotion() {
    pending = undefined;
    motion += 1;
  }

  function showPhoto(index) {
    currentPhoto = (index + photos.length) % photos.length;
    const photo = photos[currentPhoto];
    const description = photo.querySelector("img").alt;
    fullPhoto.alt = description;
    fullPhoto.src = photo.href;
    updatePhotoState();
    position.textContent = `${currentPhoto + 1} / ${photos.length}`;
    // Neighbours wait for the photo the guest is looking at; a photo already in memory counts as loaded.
    if (!fullPhoto.hidden) preloadNeighbours();
  }

  // The next photo slides in a little from the side it comes from.
  function stepTo(step) {
    finishMotion();
    showPhoto(currentPhoto + step);
    if (reduceMotion.matches) {
      place(0, 0, 1);
      return;
    }
    place(step * 48, 0, 0);
    void fullPhoto.offsetWidth;
    place(0, 0, 1, settleMs);
  }

  fullPhoto.addEventListener("load", () => {
    updatePhotoState();
    preloadNeighbours();
  });
  fullPhoto.addEventListener("error", updatePhotoState);

  for (const [index, photo] of photos.entries()) {
    photo.addEventListener("click", (event) => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      opener = photo;
      cancelMotion();
      place(0, 0, 1);
      galleryDialog.showModal();
      showPhoto(index);
    });
  }

  controls.hidden = !canStep;
  for (const button of controls.querySelectorAll("button")) {
    button.addEventListener("click", () => stepTo(Number(button.dataset.galleryStep)));
  }

  // Drag: sideways to step, downwards to close; anything shorter springs back.
  if (canStep) {
    // While the page is pinch-zoomed, one finger pans around the photo instead of switching photos.
    const zoomed = () => (window.visualViewport?.scale ?? 1) > 1;
    window.visualViewport?.addEventListener("resize", () => {
      stage.style.touchAction = zoomed() ? "auto" : "";
    });

    stage.addEventListener("pointerdown", (event) => {
      // The same pointer pressing again means its last press ended out of reach; that press is dropped.
      if ((drag && drag.id !== event.pointerId) || !event.isPrimary || event.button !== 0 || zoomed()) return;
      finishMotion();
      drag = { id: event.pointerId, x: event.clientX, y: event.clientY, dx: 0, dy: 0, axis: "" };
    });

    // Moves and releases are heard on the whole dialog, so a press that slips off the stage before it
    // becomes a drag still ends cleanly.
    galleryDialog.addEventListener("pointermove", (event) => {
      if (event.pointerId !== drag?.id) return;
      // A mouse whose button is no longer down was released where the dialog could not hear it.
      if (!(event.buttons & 1)) {
        release(event);
        return;
      }
      drag.dx = event.clientX - drag.x;
      drag.dy = event.clientY - drag.y;
      if (!drag.axis) {
        if (Math.hypot(drag.dx, drag.dy) < 8) return;
        // Only a real drag takes the pointer, so a click keeps its own target (the photo, a button).
        try {
          stage.setPointerCapture(event.pointerId);
        } catch {
          drag = undefined;
          return;
        }
        drag.axis = Math.abs(drag.dx) > Math.abs(drag.dy) ? "x" : "y";
      }
      if (drag.axis === "x") place(drag.dx, 0, 1);
      else {
        const y = drag.dy > 0 ? drag.dy : drag.dy / 4;
        place(0, y, Math.max(0.35, 1 - Math.max(0, drag.dy) / 400));
      }
    });

    // Runs once per press: the first of pointerup, pointercancel or lostpointercapture clears `drag`,
    // so the capture release that follows a pointerup finds nothing left to apply.
    function release(event) {
      if (event.pointerId !== drag?.id) return;
      // Taking the pointer from the photo (a touch's implicit capture) is not the stage losing it.
      if (event.type === "lostpointercapture" && event.target !== stage) return;
      // The release point is the final word on how far the photo travelled.
      const dx = event.type === "pointerup" ? event.clientX - drag.x : drag.dx;
      const dy = event.type === "pointerup" ? event.clientY - drag.y : drag.dy;
      const { axis } = drag;
      drag = undefined;
      if (stage.hasPointerCapture(event.pointerId)) stage.releasePointerCapture(event.pointerId);
      if (!axis) return;
      // Swallows the click a mouse drag ends with, then lets every later click through.
      suppressClick = true;
      window.setTimeout(() => {
        suppressClick = false;
      }, 0);
      if (event.type === "pointerup" && axis === "x" && Math.abs(dx) > 50) {
        const step = dx < 0 ? 1 : -1;
        const width = stage.clientWidth;
        later(place(-step * width * 0.6, 0, 0, settleMs), () => stepTo(step));
      } else if (event.type === "pointerup" && axis === "y" && dy > 90) {
        later(place(0, dy + 120, 0, settleMs - 20), () => galleryDialog.close());
      } else {
        place(0, 0, 1, settleMs);
      }
    }
    galleryDialog.addEventListener("pointerup", release);
    galleryDialog.addEventListener("pointercancel", release);
    galleryDialog.addEventListener("lostpointercapture", release);
  }

  galleryDialog.querySelector(".gallery-close").addEventListener("click", () => galleryDialog.close());
  galleryDialog.addEventListener("close", () => {
    cancelMotion();
    drag = undefined;
    place(0, 0, 1);
    opener?.focus({ preventScroll: true });
  });
  // The dialog fills the screen, so its empty space acts as the backdrop: the dialog itself, the safe-area
  // margins and the stage beside a loaded photo. While the photo is loading or missing, the stage is where
  // it will be, not empty space. The photo, the bar and the controls strip are never empty space.
  const content = galleryDialog.querySelector(".gallery-dialog-content");
  const isEmptySpace = (target) =>
    target === galleryDialog || target === content || (target === stage && !fullPhoto.hidden);
  let pressTarget;
  galleryDialog.addEventListener("pointerdown", (event) => {
    pressTarget = event.target;
  }, true);
  galleryDialog.addEventListener("click", (event) => {
    const pressed = pressTarget;
    pressTarget = undefined;
    if (suppressClick) {
      suppressClick = false;
      return;
    }
    // A press that began on the photo or a button and slid off it is a near miss, not a backdrop click.
    if (isEmptySpace(event.target) && (!pressed || isEmptySpace(pressed))) galleryDialog.close();
  });
  galleryDialog.addEventListener("keydown", (event) => {
    if (!canStep || !["ArrowLeft", "ArrowRight"].includes(event.key)) return;
    event.preventDefault();
    stepTo(event.key === "ArrowLeft" ? -1 : 1);
  });
}

const countdown = document.querySelector(".countdown");

if (countdown) {
  const eventTime = Date.parse(`${countdown.dataset.event}+09:00`);
  const dayMs = 86400000;
  const koreaOffsetMs = 9 * 60 * 60 * 1000;
  const status = document.querySelector(".wedding-status");
  const statusText = status.querySelector(".wedding-status-text");
  const daysLabel = document.createElement("strong");
  // The sentence after the names stays on one line, so it never leaves a lone syllable behind.
  const statusTail = document.createElement("span");
  statusTail.className = "wedding-status-tail";
  const parts = [...countdown.querySelectorAll("dd")];
  let previousDays;

  function updateCountdown() {
    const now = Date.now();
    const seconds = Math.max(0, Math.floor((eventTime - now) / 1000));
    const values = [
      Math.floor(seconds / 86400),
      Math.floor(seconds / 3600) % 24,
      Math.floor(seconds / 60) % 60,
      seconds % 60,
    ];
    parts.forEach((part, index) => {
      part.textContent = String(values[index]).padStart(2, "0");
    });

    const days = Math.floor((eventTime + koreaOffsetMs) / dayMs) - Math.floor((now + koreaOffsetMs) / dayMs);
    if (days === previousDays) return;
    previousDays = days;
    if (days > 0) {
      daysLabel.textContent = `${days}일`;
      statusTail.replaceChildren("결혼식이 ", daysLabel, " 남았습니다.");
    } else {
      statusTail.textContent = days === 0 ? "결혼식은 오늘입니다." : "결혼식이 열렸습니다.";
    }
    statusText.replaceChildren("의 ", statusTail);
  }

  if (Number.isFinite(eventTime)) {
    updateCountdown();
    countdown.hidden = false;
    status.hidden = false;
    window.setInterval(updateCountdown, 1000);
  }
}

const toast = document.querySelector(".toast");
let toastTimer;

// One shared message at the bottom of the screen. The live region is always rendered (only faded out),
// so its faded-out state is the fade-in's starting point; the text is cleared first so that screen
// readers announce it again even when the same message repeats.
function showToast(message) {
  if (!toast) return;
  window.clearTimeout(toastTimer);
  toast.textContent = "";
  window.requestAnimationFrame(() => {
    toast.textContent = message;
    toast.classList.add("is-visible");
  });
  toastTimer = window.setTimeout(() => {
    toast.classList.remove("is-visible");
    toastTimer = window.setTimeout(() => {
      toast.textContent = "";
    }, 200);
  }, 2000);
}

const copyAddress = document.querySelector(".address-copy");

function selectText(element) {
  const selection = window.getSelection();
  const range = document.createRange();
  range.selectNodeContents(element);
  selection.removeAllRanges();
  selection.addRange(range);
}

if (copyAddress) {
  const address = document.querySelector(".venue-address");
  const status = document.querySelector(".address-status");
  copyAddress.hidden = false;
  copyAddress.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(address.textContent.trim());
      status.textContent = "";
      showToast("예식장 주소를 복사했어요.");
    } catch {
      selectText(address);
      status.textContent = "선택된 주소를 복사해 주세요.";
    }
  });
}

for (const button of document.querySelectorAll(".account-copy")) {
  const card = button.closest(".contact-card");
  const number = card.querySelector(".account-number");
  const status = card.querySelector(".account-status");
  button.hidden = false;
  button.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(number.textContent.trim());
      status.textContent = "";
      showToast("계좌번호를 복사했어요.");
    } catch {
      selectText(number);
      status.textContent = "선택된 계좌번호를 복사해 주세요.";
    }
  });
}

// Panels keep native <details> behaviour; with motion allowed their height follows the toggle.
for (const panel of document.querySelectorAll(".transport-details, .contact-card")) {
  const summary = panel.querySelector(":scope > summary");
  let animation;

  summary?.addEventListener("click", (event) => {
    if (reduceMotion.matches || typeof panel.animate !== "function") return;
    event.preventDefault();
    const start = panel.getBoundingClientRect().height;
    const opening = !panel.open || panel.classList.contains("is-closing");
    animation?.cancel();
    panel.classList.toggle("is-closing", !opening);
    panel.open = true;
    const end = opening
      ? panel.getBoundingClientRect().height
      : summary.getBoundingClientRect().height + panel.offsetHeight - panel.clientHeight;
    panel.style.overflow = "hidden";
    const current = panel.animate(
      { height: [`${start}px`, `${end}px`] },
      { duration: 260, easing: EASE_OUT },
    );
    animation = current;
    current.addEventListener("finish", () => {
      if (!opening) panel.open = false;
      panel.classList.remove("is-closing");
      panel.style.overflow = "";
      animation = undefined;
    });
  });
}

const venueMap = document.querySelector(".venue-map-interactive");

if (venueMap && /^https?:$/.test(location.protocol)) {
  const { latitude, longitude, venue, naverClientId, leafletCss, leafletJs } = venueMap.dataset;
  const center = [Number(latitude), Number(longitude)];
  const figure = venueMap.closest(".venue-map");
  const preview = figure.querySelector(".venue-map-preview");

  function showVenueMap(provider) {
    figure.classList.add("is-interactive");
    figure.dataset.mapProvider = provider;
    preview.hidden = true;
    venueMap.removeAttribute("inert");
  }

  let leafletLoading;

  // Leaflet reads its marker image path from its stylesheet when the first marker is made, so the map
  // waits for both files; if either fails, the static map image stays.
  function loadLeaflet() {
    leafletLoading ??= window.L ? Promise.resolve(window.L) : new Promise((resolve) => {
      const loaded = (element) => new Promise((settle) => {
        element.addEventListener("load", () => settle(true), { once: true });
        element.addEventListener("error", () => settle(false), { once: true });
      });
      const stylesheet = document.createElement("link");
      stylesheet.rel = "stylesheet";
      stylesheet.href = leafletCss;
      const script = document.createElement("script");
      script.src = leafletJs;
      Promise.all([loaded(stylesheet), loaded(script)]).then(([styled, scripted]) => {
        resolve(styled && scripted ? window.L : undefined);
      });
      document.head.append(stylesheet, script);
    });
    return leafletLoading;
  }

  async function loadOpenStreetMap() {
    const leaflet = await loadLeaflet();
    if (!leaflet) return;
    const map = leaflet.map(venueMap, {
      attributionControl: false,
      zoomControl: false,
      scrollWheelZoom: false,
    }).setView(center, 16);

    leaflet.control.zoom({ zoomInTitle: "확대", zoomOutTitle: "축소" }).addTo(map);
    const pinLabel = document.createElement("span");
    pinLabel.textContent = venue;
    leaflet.marker(center, { alt: venue, title: venue }).addTo(map).bindPopup(pinLabel);

    const tiles = leaflet.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 19 });
    const fallback = window.setTimeout(() => map.remove(), 8000);
    let tileFailed = false;
    tiles.on("tileerror", () => { tileFailed = true; });
    tiles.once("load", () => {
      window.clearTimeout(fallback);
      if (tileFailed) {
        // Let Leaflet finish dispatching the tile load event before removing the layer.
        queueMicrotask(() => map.remove());
        return;
      }
      showVenueMap("openstreetmap");
    });
    tiles.addTo(map);
  }

  function loadNaverMap() {
    const container = document.createElement("div");
    container.className = "venue-map-naver";
    const script = document.createElement("script");
    const params = new URLSearchParams({ ncpKeyId: naverClientId });
    script.src = `https://oapi.map.naver.com/openapi/v3/maps.js?${params}`;
    let map;
    let failed = false;
    const resizeMap = () => map.autoResize();
    const timeout = window.setTimeout(useOpenStreetMap, 5000);

    function useOpenStreetMap() {
      if (failed) return;
      failed = true;
      window.clearTimeout(timeout);
      queueMicrotask(() => {
        window.removeEventListener("resize", resizeMap);
        figure.classList.remove("is-interactive");
        delete figure.dataset.mapProvider;
        preview.hidden = false;
        venueMap.setAttribute("inert", "");
        try {
          map?.destroy();
        } catch {
          // Naver's destroy() throws on a map whose authentication failed; keep falling back.
        }
        container.remove();
        script.remove();
        loadOpenStreetMap();
      });
    }

    window.navermap_authFailure = useOpenStreetMap;
    script.addEventListener("load", () => {
      if (failed) return;
      try {
        const maps = window.naver.maps;
        const position = new maps.LatLng(...center);
        map = new maps.Map(container, {
          center: position,
          zoom: 16,
          zoomControl: false,
          scrollWheel: false,
        });
        new maps.Marker({ map, position, title: venue });
        maps.Event.once(map, "tilesloaded", () => {
          if (failed) return;
          window.clearTimeout(timeout);
          showVenueMap("naver");
        });
        window.addEventListener("resize", resizeMap);
      } catch {
        useOpenStreetMap();
      }
    }, { once: true });

    script.addEventListener("error", useOpenStreetMap);
    container.addEventListener("error", useOpenStreetMap, true);
    venueMap.append(container);
    document.head.append(script);
  }

  const loadVenueMap = naverClientId ? loadNaverMap : loadOpenStreetMap;
  if ("IntersectionObserver" in window) {
    const observer = new IntersectionObserver(([entry]) => {
      if (!entry.isIntersecting) return;
      observer.disconnect();
      loadVenueMap();
    }, { rootMargin: "600px 0px" });
    observer.observe(venueMap);
  } else {
    loadVenueMap();
  }
}

const directions = document.querySelector(".directions-actions");

if (directions) {
  const agent = navigator.userAgent;
  const inApp = /KAKAOTALK|NAVER|Instagram|FBAN|FBAV|; wv\b/i.test(agent);
  const androidChrome = !inApp && /Android/.test(agent) && /Chrome\//.test(agent);
  const iosSafari = !inApp && /iPhone|iPad|iPod/.test(agent) && /Version\/.*Safari\//.test(agent);
  let webFallback;

  function cancelWebFallback() {
    window.clearTimeout(webFallback);
  }

  window.addEventListener("pagehide", cancelWebFallback);
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) cancelWebFallback();
  });

  directions.addEventListener("click", (event) => {
    const anchor = event.target.closest(".directions-link");
    if (!anchor || event.defaultPrevented || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    cancelWebFallback();

    if (anchor.dataset.naverQuery && (androidChrome || iosSafari)) {
      const parameters = new URLSearchParams(anchor.dataset.naverQuery);
      parameters.set("appname", location.origin + location.pathname);
      const route = `route/car?${parameters}`;
      event.preventDefault();

      if (androidChrome) {
        const fallback = encodeURIComponent(anchor.href);
        location.assign(
          `intent://${route}#Intent;scheme=nmap;action=android.intent.action.VIEW;` +
          `category=android.intent.category.BROWSABLE;package=com.nhn.android.nmap;S.browser_fallback_url=${fallback};end`,
        );
      } else {
        webFallback = window.setTimeout(() => {
          if (!document.hidden) location.assign(anchor.href);
        }, 1600);
        location.assign(`nmap://${route}`);
      }
    } else if (anchor.dataset.tmapRoute && (androidChrome || iosSafari)) {
      event.preventDefault();
      location.assign(anchor.dataset.tmapRoute);
    }
  });
}

const share = document.querySelector(".share");
const shareButton = share.querySelector(".share-button");
const status = share.querySelector(".share-status");
const link = share.querySelector(".share-link");
const address = link.querySelector("input");

if (location.protocol === "https:" || location.protocol === "http:") {
  share.hidden = false;
}

shareButton.addEventListener("click", async () => {
  const url = new URL(location.href);
  url.hash = "";
  status.textContent = "";
  link.hidden = true;

  if (navigator.share) {
    const title = document.querySelector('meta[property="og:title"]')?.content || document.title;
    try {
      await navigator.share({ title, url: url.href });
      return;
    } catch (error) {
      if (error.name === "AbortError") return;
    }
  }

  try {
    await navigator.clipboard.writeText(url.href);
    showToast("청첩장 주소를 복사했어요.");
  } catch {
    address.value = url.href;
    link.hidden = false;
    address.focus();
    address.select();
    status.textContent = "아래 주소를 복사해 주세요.";
  }
});
