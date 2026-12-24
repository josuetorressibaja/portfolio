/**
 * Portfolio Image Lightbox & Photo Carousel System
 * Controls responsive photography carousel with swipe support and high-fidelity modal viewer.
 */

(function () {
  'use strict';

  // Horizontal one-finger swipe. Pinching, panning a zoomed-in page and mostly vertical moves do not count.
  function onSwipe(el, handler) {
    var start = null;
    el.addEventListener('touchstart', function (e) {
      var zoomed = window.visualViewport && window.visualViewport.scale > 1.05;
      start = (e.touches.length === 1 && !zoomed)
        ? { x: e.touches[0].clientX, y: e.touches[0].clientY }
        : null;
    }, { passive: true });
    el.addEventListener('touchcancel', function () { start = null; }, { passive: true });
    el.addEventListener('touchend', function (e) {
      if (!start) return;
      var dx = e.changedTouches[0].clientX - start.x;
      var dy = e.changedTouches[0].clientY - start.y;
      start = null;
      if (Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(dy) * 1.5) handler(dx < 0 ? 1 : -1);
    }, { passive: true });
  }

  // Three photos at a time from 640px (a gallery of three then stays still, as a grid) and one on phones.
  function initPhotoCarousel(container) {
    var track = container.querySelector('[data-carousel-track]');
    var prevBtn = container.querySelector('#photo-prev-btn');
    var nextBtn = container.querySelector('#photo-next-btn');
    var dotsContainer = container.querySelector('[data-carousel-dots]');
    var activeDot = container.getAttribute('data-dot-class') || 'bg-cyan-400';
    if (!track) return;

    var totalItems = track.children.length;
    var currentIndex = 0;

    function getVisibleCards() {
      if (window.innerWidth >= 640) return 3;
      return 1;
    }

    function getMaxIndex() {
      return Math.max(0, totalItems - getVisibleCards());
    }

    function renderDots() {
      if (!dotsContainer) return;
      dotsContainer.innerHTML = '';
      var max = getMaxIndex();
      for (var i = 0; i <= max; i++) {
        (function (idx) {
          var dot = document.createElement('button');
          dot.type = 'button';
          dot.setAttribute('aria-label', 'Go to slide ' + (idx + 1));
          dot.className = 'h-2 rounded-full transition-all ' +
            (idx === currentIndex ? activeDot + ' w-5' : 'bg-slate-700 hover:bg-slate-500 w-2');
          dot.addEventListener('click', function () {
            goToSlide(idx);
          });
          dotsContainer.appendChild(dot);
        })(i);
      }
    }

    function updateCarousel() {
      var max = getMaxIndex();
      if (currentIndex > max) currentIndex = max;
      // Distance between slides, so any gap between them counts too.
      var step = track.children.length > 1
        ? track.children[1].getBoundingClientRect().left - track.children[0].getBoundingClientRect().left
        : 0;
      track.style.transform = currentIndex > 0 ? 'translateX(-' + (currentIndex * step) + 'px)' : 'none';

      if (dotsContainer) {
        var dots = dotsContainer.children;
        for (var i = 0; i < dots.length; i++) {
          if (i === currentIndex) {
            dots[i].className = 'w-5 h-2 rounded-full transition-all ' + activeDot;
          } else {
            dots[i].className = 'w-2 h-2 rounded-full bg-slate-700 hover:bg-slate-500 transition-all';
          }
        }
      }
    }

    function nextSlide() {
      var max = getMaxIndex();
      if (currentIndex >= max) {
        currentIndex = 0;
      } else {
        currentIndex++;
      }
      updateCarousel();
    }

    function prevSlide() {
      var max = getMaxIndex();
      if (currentIndex <= 0) {
        currentIndex = max;
      } else {
        currentIndex--;
      }
      updateCarousel();
    }

    function goToSlide(idx) {
      currentIndex = idx;
      updateCarousel();
    }

    if (nextBtn) nextBtn.addEventListener('click', nextSlide);
    if (prevBtn) prevBtn.addEventListener('click', prevSlide);

    onSwipe(container, function (step) {
      if (step > 0) nextSlide();
      else prevSlide();
    });

    var resizeTimeout;
    window.addEventListener('resize', function () {
      clearTimeout(resizeTimeout);
      resizeTimeout = setTimeout(function () {
        renderDots();
        updateCarousel();
      }, 100);
    });

    renderDots();
    updateCarousel();
  }

  function initImageLightbox() {
    var modal = document.getElementById('image-lightbox-modal');
    var lightboxImg = document.getElementById('lightbox-img');
    var lightboxCaption = document.getElementById('lightbox-caption');
    var closeBtn = document.getElementById('lightbox-close-btn');
    var contentBox = document.getElementById('lightbox-content-box');
    var headerBar = document.getElementById('lightbox-header-bar');
    var locContainer = document.getElementById('lightbox-location-container');
    var locLink = document.getElementById('lightbox-location-link');
    var locText = document.getElementById('lightbox-location-text');

    if (!modal || !lightboxImg || !lightboxCaption) return;

    var navPrev = document.getElementById('lightbox-prev');
    var navNext = document.getElementById('lightbox-next');
    var swipeHint = document.getElementById('lightbox-swipe-hint');
    var prevPhotoBtn = document.getElementById('lightbox-prev-btn');
    var nextPhotoBtn = document.getElementById('lightbox-next-btn');

    var openToken = 0;
    // Photos that belong together (one gallery or one project) and the one on screen.
    var group = [];
    var groupIndex = 0;

    function openModal(src, captionKey, captionEl, img, locUrl, locKey, locFallback) {
      var isMobile = window.innerWidth < 640;
      var currentLang = document.documentElement.lang || 'en';
      var dict = (typeof I18N !== 'undefined' && I18N[currentLang]) ? I18N[currentLang] : {};

      var finalCaptionKey = captionKey;
      if (isMobile && captionKey && dict[captionKey + '_mobile']) {
        finalCaptionKey = captionKey + '_mobile';
      }

      var caption = '';
      if (finalCaptionKey && dict[finalCaptionKey]) {
        caption = dict[finalCaptionKey];
        lightboxCaption.setAttribute('data-i18n', finalCaptionKey);
      } else if (captionEl) {
        caption = captionEl.textContent.trim();
        if (captionKey) lightboxCaption.setAttribute('data-i18n', captionKey);
        else lightboxCaption.removeAttribute('data-i18n');
      } else {
        caption = img ? (img.getAttribute('alt') || '') : '';
        lightboxCaption.removeAttribute('data-i18n');
      }

      lightboxImg.src = src;
      lightboxImg.alt = caption;
      lightboxCaption.textContent = caption;

      if (locUrl && locContainer && locLink && locText) {
        var finalLocKey = locKey;
        if (isMobile && locKey && dict[locKey + '_mobile']) {
          finalLocKey = locKey + '_mobile';
        }

        var locName = locFallback || '';
        if (finalLocKey && dict[finalLocKey]) {
          locName = dict[finalLocKey];
          locText.setAttribute('data-i18n', finalLocKey);
        } else {
          if (locKey) locText.setAttribute('data-i18n', locKey);
          else locText.removeAttribute('data-i18n');
        }

        locText.textContent = locName;
        locLink.href = locUrl;
        locContainer.classList.remove('hidden');
      } else if (locContainer) {
        locContainer.classList.add('hidden');
        if (locLink) locLink.href = '#';
        if (locText) {
          locText.removeAttribute('data-i18n');
          locText.textContent = '';
        }
      }

      // Show the viewer only once the photo has its real size, so the frame never opens as an empty sliver.
      var token = ++openToken;
      function reveal() {
        if (token !== openToken) return;
        lightboxImg.removeEventListener('load', reveal);
        lightboxImg.removeEventListener('error', reveal);
        clearTimeout(revealTimeout);
        document.documentElement.style.cursor = '';
        modal.classList.remove('hidden');
        document.body.style.overflow = 'hidden';
      }
      var revealTimeout;
      if (lightboxImg.complete && lightboxImg.naturalWidth > 0) {
        reveal();
      } else {
        document.documentElement.style.cursor = 'progress';
        lightboxImg.addEventListener('load', reveal);
        lightboxImg.addEventListener('error', reveal);
        revealTimeout = setTimeout(reveal, 6000);
      }
    }

    function closeModal() {
      var closeToken = ++openToken;
      document.documentElement.style.cursor = '';
      modal.classList.add('hidden');
      document.body.style.overflow = '';
      setTimeout(function () {
        if (modal.classList.contains('hidden') && closeToken === openToken) {
          lightboxImg.src = '';
          lightboxImg.alt = '';
          lightboxCaption.textContent = '';
          lightboxCaption.removeAttribute('data-i18n');
          if (locContainer) locContainer.classList.add('hidden');
          if (locLink) locLink.href = '#';
          if (locText) {
            locText.removeAttribute('data-i18n');
            locText.textContent = '';
          }
        }
      }, 250);
    }

    // Cards show a lighter copy; the viewer opens the full-resolution photo.
    function fullSrc(trigger) {
      var img = trigger.querySelector('img');
      return img ? (img.getAttribute('data-full-src') || img.getAttribute('src')) : '';
    }

    function showTrigger(trigger) {
      var captionEl = trigger.querySelector('span[data-i18n]');
      openModal(
        fullSrc(trigger),
        captionEl ? captionEl.getAttribute('data-i18n') : null,
        captionEl,
        trigger.querySelector('img'),
        trigger.getAttribute('data-location-url'),
        trigger.getAttribute('data-location-key'),
        trigger.getAttribute('data-location-name')
      );
    }

    function neighbor(step) {
      return (groupIndex + step + group.length) % group.length;
    }

    function preloadNeighbors() {
      if (group.length < 2) return;
      [neighbor(1), neighbor(-1)].forEach(function (i) {
        new Image().src = fullSrc(group[i]);
      });
    }

    // Moves inside the group, wrapping around at the ends like the carousel. The current photo and
    // its caption stay until the next photo has loaded, so they always change together.
    function stepPhoto(step) {
      if (group.length < 2 || modal.classList.contains('hidden')) return;
      groupIndex = neighbor(step);
      var target = group[groupIndex];
      var token = ++openToken;
      var loader = new Image();
      loader.onload = loader.onerror = function () {
        if (token !== openToken) return;
        document.documentElement.style.cursor = '';
        showTrigger(target);
        preloadNeighbors();
      };
      document.documentElement.style.cursor = 'progress';
      loader.src = fullSrc(target);
    }

    if (prevPhotoBtn) prevPhotoBtn.addEventListener('click', function () { stepPhoto(-1); });
    if (nextPhotoBtn) nextPhotoBtn.addEventListener('click', function () { stepPhoto(1); });

    onSwipe(modal, stepPhoto);

    var triggers = document.querySelectorAll('.lightbox-trigger');
    triggers.forEach(function (trigger) {
      function handleTrigger() {
        if (!trigger.querySelector('img')) return;
        var container = trigger.closest('[data-photo-group]');
        group = container ? Array.prototype.slice.call(container.querySelectorAll('.lightbox-trigger')) : [trigger];
        groupIndex = group.indexOf(trigger);
        [navPrev, navNext, swipeHint].forEach(function (nav) {
          if (nav) nav.classList.toggle('hidden', group.length < 2);
        });
        showTrigger(trigger);
        preloadNeighbors();
      }

      trigger.addEventListener('click', handleTrigger);
      trigger.addEventListener('keydown', function (e) {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          handleTrigger();
        }
      });
    });

    if (closeBtn) {
      closeBtn.addEventListener('click', function (e) {
        e.stopPropagation();
        closeModal();
      });
    }

    if (locLink) {
      locLink.addEventListener('click', function (e) {
        e.stopPropagation();
      });
    }

    // Modal only closes via the X button (or Escape key) to prevent accidental dismissal when clicking outside
    // Backdrop click-to-dismiss disabled per user request

    document.addEventListener('keydown', function (e) {
      if (modal.classList.contains('hidden')) return;
      if (e.key === 'Escape') {
        closeModal();
      } else if ((e.key === 'ArrowLeft' || e.key === 'ArrowRight') && group.length > 1 &&
                 !e.altKey && !e.ctrlKey && !e.metaKey && !e.shiftKey) {
        e.preventDefault();
        stepPhoto(e.key === 'ArrowLeft' ? -1 : 1);
      }
    });

    return {
      open: openModal,
      close: closeModal
    };
  }

  function initLightbox() {
    document.querySelectorAll('[data-carousel]').forEach(initPhotoCarousel);
    return initImageLightbox();
  }

  window.PortfolioLightbox = {
    init: initLightbox
  };
})();
