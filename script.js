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
