(function () {
  const revealConfig = {
    hash: true,
    slideNumber: true,
    transition: "slide",
    controls: true,
    progress: true,
    center: false,
    width: 1280,
    height: 720,
    margin: 0.04,
    minScale: 0.2,
    maxScale: 1.7
  };

  function initFallback() {
    document.body.classList.add("fallback-mode");

    const topLevel = Array.from(document.querySelectorAll(".slides > section"));
    const slides = topLevel.flatMap((slide) => {
      const nested = Array.from(slide.children).filter((child) => child.tagName === "SECTION");
      return nested.length ? nested : [slide];
    });

    let index = 0;

    function show(nextIndex) {
      index = Math.max(0, Math.min(slides.length - 1, nextIndex));
      slides.forEach((slide, i) => slide.classList.toggle("fallback-active", i === index));
      history.replaceState(null, "", "#/" + index);
    }

    document.addEventListener("keydown", (event) => {
      if (["ArrowRight", "ArrowDown", "PageDown", " "].includes(event.key)) {
        event.preventDefault();
        show(index + 1);
      }
      if (["ArrowLeft", "ArrowUp", "PageUp"].includes(event.key)) {
        event.preventDefault();
        show(index - 1);
      }
    });

    const hashIndex = Number((location.hash || "").replace(/[^0-9]/g, ""));
    show(Number.isFinite(hashIndex) ? hashIndex : 0);
  }

  const mobileReaderQuery = "(max-width: 900px), (pointer: coarse) and (max-width: 1100px)";

  function initMobileReader() {
    document.documentElement.classList.add("mobile-reader");
    document.body.classList.add("mobile-reader");
    window.__deckInitState = "mobile-reader";

    const topLevel = Array.from(document.querySelectorAll(".slides > section"));
    const slides = topLevel.flatMap((slide) => {
      const nested = Array.from(slide.children).filter((child) => child.tagName === "SECTION");
      return nested.length ? nested : [slide];
    });

    let startX = 0;
    let startY = 0;
    let pointerStartX = 0;
    let pointerStartY = 0;
    let activeIndex = 0;
    let lastGestureTime = 0;

    function isInteractiveTarget(target) {
      return target instanceof Element && Boolean(target.closest("a, button, video, audio"));
    }

    function currentIndex() {
      const viewportTop = window.scrollY + window.innerHeight * 0.35;
      let bestIndex = 0;
      let bestDistance = Infinity;

      slides.forEach((slide, index) => {
        const top = slide.getBoundingClientRect().top + window.scrollY;
        const distance = Math.abs(top - viewportTop);
        if (distance < bestDistance) {
          bestDistance = distance;
          bestIndex = index;
        }
      });

      return bestIndex;
    }

    function goTo(index) {
      activeIndex = Math.max(0, Math.min(slides.length - 1, index));
      slides[activeIndex].scrollIntoView({ behavior: "smooth", block: "start" });
      history.replaceState(null, "", "#/" + activeIndex);
    }

    function navigateFromGesture(endX, endY, beginX, beginY) {
      const now = Date.now();
      if (now - lastGestureTime < 300) {
        return;
      }
      lastGestureTime = now;

      const dx = endX - beginX;
      const dy = endY - beginY;
      const isSwipe = Math.max(Math.abs(dx), Math.abs(dy)) > 44;

      if (!isSwipe) {
        goTo(activeIndex + (endX > window.innerWidth / 2 ? 1 : -1));
        return;
      }

      if (Math.abs(dy) >= Math.abs(dx)) {
        goTo(activeIndex + (dy < 0 ? 1 : -1));
      } else {
        goTo(activeIndex + (dx < 0 ? 1 : -1));
      }
    }

    document.addEventListener("touchstart", (event) => {
      const touch = event.changedTouches[0];
      if (!touch) {
        return;
      }
      startX = touch.clientX;
      startY = touch.clientY;
      activeIndex = currentIndex();
    }, { passive: true });

    document.addEventListener("touchend", (event) => {
      if (isInteractiveTarget(event.target)) {
        return;
      }

      const touch = event.changedTouches[0];
      if (!touch) {
        return;
      }

      navigateFromGesture(touch.clientX, touch.clientY, startX, startY);
    }, { passive: true });

    document.addEventListener("pointerdown", (event) => {
      if (isInteractiveTarget(event.target)) {
        return;
      }
      pointerStartX = event.clientX;
      pointerStartY = event.clientY;
      activeIndex = currentIndex();
    });

    document.addEventListener("pointerup", (event) => {
      if (isInteractiveTarget(event.target)) {
        return;
      }
      navigateFromGesture(event.clientX, event.clientY, pointerStartX, pointerStartY);
    });

    document.addEventListener("click", (event) => {
      if (isInteractiveTarget(event.target) || Date.now() - lastGestureTime < 300) {
        return;
      }
      activeIndex = currentIndex();
      navigateFromGesture(event.clientX, event.clientY, event.clientX, event.clientY);
    });

    const hashIndex = Number((location.hash || "").replace(/[^0-9]/g, ""));
    if (Number.isFinite(hashIndex) && hashIndex > 0) {
      setTimeout(() => goTo(hashIndex), 0);
    }

    document.addEventListener("keydown", (event) => {
      if (["ArrowRight", "ArrowDown", "PageDown", " "].includes(event.key)) {
        event.preventDefault();
        goTo(currentIndex() + 1);
      }
      if (["ArrowLeft", "ArrowUp", "PageUp"].includes(event.key)) {
        event.preventDefault();
        goTo(currentIndex() - 1);
      }
    });
  }

  let initialized = false;

  function init() {
    if (initialized) {
      return;
    }

    initialized = true;
    try {
      if (window.matchMedia(mobileReaderQuery).matches) {
        initMobileReader();
        return;
      }

      if (window.Reveal && typeof window.Reveal.initialize === "function") {
        window.Reveal.initialize(revealConfig);
        window.__deckInitState = "reveal";
      } else {
        window.__deckInitState = "fallback";
        initFallback();
      }
    } catch (error) {
      window.__deckInitState = "fallback-after-error";
      window.__deckInitError = String(error && error.message ? error.message : error);
      initFallback();
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }

  setTimeout(init, 0);
  window.addEventListener("load", init, { once: true });
})();
