/**
 * Portfolio 8-Bit Adventure System & Scrollytelling Companion
 * Implements interactive pixel rail map, character animations, dialogue box,
 * photo portal transitions, and real-time level progress tracking.
 */

(function () {
  'use strict';

  var isAdventureActive = false;
  var isDialogueDismissed = false;
  var isRailReady = false;
  var isAfkActive = false;
  var currentAdvLevel = 0;
  var previousAdvLevel = 0;
  var advDialogueTimer = null;
  var walkerAnimInterval = null;
  var walkerIdleTimeout = null;
  var isProgrammaticScroll = false;
  var programmaticScrollTimeout = null;
  var isWalkerJumping = false;
  var isAvatarJumping = false;
  var avatarJumpTimer = null;
  var afkTimer = null;
  var adventureSession = 0;
  var introIntervals = [];

  // Runs fn after ms only if the same adventure session is still active,
  // so closing the mode during the intro never revives the rail or dialogue.
  function later(fn, ms) {
    var session = adventureSession;
    return setTimeout(function () {
      if (session === adventureSession && isAdventureActive) fn();
    }, ms);
  }

  function every(fn, ms) {
    var id = setInterval(fn, ms);
    introIntervals.push(id);
    return id;
  }

  function clearIntroIntervals() {
    introIntervals.forEach(function (id) { clearInterval(id); });
    introIntervals = [];
  }

  // Walker and indicator glide with transform (compositor) instead of top (layout).
  function setRailOffset(el, y) {
    el.style.transform = 'translate3d(0, ' + y + 'px, 0)';
  }

  // Large screens enlarge the rail with CSS zoom. Screen measurements come back zoomed, while the
  // offsets set inside the rail are in its own unzoomed pixels, so divide by the current scale.
  function getRailScale(wrapper, wrapperRect) {
    var h = wrapper ? wrapper.offsetHeight : 0;
    var scale = h > 0 ? wrapperRect.height / h : 1;
    return scale > 0.1 ? scale : 1;
  }

  // The map needs a screen that is wide and tall enough; phones, upright or on their side, only get
  // the dialogue box. styles.css uses the same limits to put the companion on its level tile.
  function hasMap() {
    return window.innerWidth >= 640 && window.innerHeight >= 600;
  }

  function showRail() {
    var rail = document.getElementById('adventure-rail');
    if (!rail) return;
    rail.classList.remove('hidden', 'pointer-events-none');
    rail.classList.add('flex');
    requestAnimationFrame(function () {
      if (!isAdventureActive) return;
      rail.classList.remove('opacity-0', 'translate-x-48');
      rail.classList.add('opacity-100', 'translate-x-0');
    });
  }

  // Puts the walker and the indicator beside the current level. Needs the map on screen to measure it.
  function placeRailMarkers() {
    var targetNode = document.querySelectorAll('.rail-node')[currentAdvLevel];
    var railWrapper = document.getElementById('adventure-rail-wrapper');
    if (!targetNode || !railWrapper || !railWrapper.offsetHeight) return;
    var targetRect = targetNode.getBoundingClientRect();
    var wrapperRect = railWrapper.getBoundingClientRect();
    var nodeCenterY = ((targetRect.top - wrapperRect.top) + (targetRect.height / 2)) / getRailScale(railWrapper, wrapperRect);
    var walker = document.getElementById('rail-character-walker');
    var indicator = document.getElementById('rail-active-indicator');
    if (walker) setRailOffset(walker, Math.round(nodeCenterY - (walker.offsetHeight || 80) / 2));
    if (indicator) setRailOffset(indicator, Math.round(nodeCenterY - (indicator.offsetHeight || 10) / 2));
  }

  // The window can gain or lose the room for the map (a resize or a rotation) with the guide open: the
  // map comes in at the current level, and without a map the dialogue box always shows.
  function syncRailWithViewport() {
    // Until the intro reaches the map, the intro itself decides what to show.
    if (!isAdventureActive || !isRailReady) return;
    var rail = document.getElementById('adventure-rail');
    if (!rail) return;
    updateAdventureContentShift(true);
    var wasHidden = rail.classList.contains('hidden');
    if (!hasMap()) {
      if (wasHidden) return;
      rail.classList.add('hidden', 'opacity-0', 'translate-x-48', 'pointer-events-none');
      rail.classList.remove('flex', 'opacity-100', 'translate-x-0');
      if (isDialogueDismissed) updateAdventureUI(true);
    } else if (wasHidden) {
      showRail();
      var markers = [document.getElementById('rail-character-walker'), document.getElementById('rail-active-indicator')].filter(Boolean);
      markers.forEach(function (el) { el.style.transition = 'none'; });
      placeRailMarkers();
      markers.forEach(function (el) {
        void el.offsetHeight;
        el.style.transition = '';
      });
    }
  }

  function hopSprite(sprite) {
    if (!sprite) return;
    sprite.classList.remove('animate-sprite-hop');
    void sprite.offsetWidth;
    sprite.classList.add('animate-sprite-hop');
    setTimeout(function () {
      sprite.classList.remove('animate-sprite-hop');
    }, 420);
  }

  // The companion in the dialogue box jumps in place. A new jump restarts the one in progress.
  function jumpAvatar() {
    var sprite = document.getElementById('dialogue-avatar-sprite');
    if (!sprite) return;
    if (avatarJumpTimer) clearTimeout(avatarJumpTimer);
    isAvatarJumping = true;
    sprite.classList.remove('animate-pixel-jump');
    void sprite.offsetWidth;
    sprite.classList.add('animate-pixel-jump');
    sprite.src = '/img/character-sprites/jump.png';
    avatarJumpTimer = setTimeout(function () {
      avatarJumpTimer = null;
      isAvatarJumping = false;
      sprite.classList.remove('animate-pixel-jump');
      sprite.src = '/img/character-sprites/front.png';
    }, 500);
  }

  function playSound(type) {
    if (window.PortfolioAudio && typeof window.PortfolioAudio.play === 'function') {
      window.PortfolioAudio.play(type);
    }
  }

  // Lays the whole line out once (words kept together, every character hidden)
  // so each typing tick only flips one character's visibility: no innerHTML
  // rebuild and no relayout while the companion is walking.
  function buildDialogueTypewriter(el, text) {
    var chars = [];
    var frag = document.createDocumentFragment();
    var tokens = (text || '').match(/\s+|\S+/g) || [];
    tokens.forEach(function (token) {
      if (/^\s+$/.test(token)) {
        frag.appendChild(document.createTextNode(token));
        return;
      }
      var word = document.createElement('span');
      word.className = 'inline-block whitespace-nowrap';
      Array.from(token).forEach(function (ch) {
        var charEl = document.createElement('span');
        charEl.textContent = ch;
        charEl.style.visibility = 'hidden';
        word.appendChild(charEl);
        chars.push(charEl);
      });
      frag.appendChild(word);
    });
    el.textContent = '';
    el.appendChild(frag);
    return chars;
  }

  function typeAdventureDialogue(text, onComplete) {
    if (!isAdventureActive) return;
    var dialogueTextEl = document.getElementById('dialogue-text');
    var avatarSprite = document.getElementById('dialogue-avatar-sprite');
    if (!dialogueTextEl) return;
    if (advDialogueTimer) {
      clearTimeout(advDialogueTimer);
      advDialogueTimer = null;
    }
    if (avatarSprite) {
      avatarSprite.src = '/img/character-sprites/front.png';
    }
    var chars = buildDialogueTypewriter(dialogueTextEl, text);
    var idx = 0;
    function tick() {
      if (idx < chars.length) {
        chars[idx].style.visibility = '';
        idx++;
        if (idx % 3 === 0) {
          playSound('blip');
        }
        advDialogueTimer = setTimeout(tick, 22);
      } else {
        advDialogueTimer = null;
        if (onComplete) onComplete();
      }
    }
    tick();
  }

  function updateAdventureContentShift(enable) {
    var stageWrapper = document.getElementById('adventure-stage-wrapper');
    if (!stageWrapper) return;

    if (!enable || !hasMap()) {
      document.body.classList.remove('adventure-stage-shifted');
      return;
    }

    var container = document.querySelector('#hero .max-w-6xl') || document.querySelector('section .max-w-6xl');
    var freeLeft = 0;
    if (container) {
      // Measured against the wrapper itself, so a shift that is still animating does not skew it.
      freeLeft = container.getBoundingClientRect().left - stageWrapper.getBoundingClientRect().left;
    } else {
      freeLeft = Math.max(0, (window.innerWidth - 1152) / 2);
    }

    var shift = 50;
    if (freeLeft > 140) {
      shift = Math.min(Math.max(85, Math.floor(freeLeft * 0.65)), 140);
    } else if (freeLeft > 70) {
      shift = Math.min(Math.max(50, Math.floor(freeLeft * 0.65)), 85);
    } else if (freeLeft > 35) {
      shift = Math.max(24, Math.floor(freeLeft * 0.55));
    } else {
      shift = 0;
    }

    document.documentElement.style.setProperty('--adv-content-shift', shift + 'px');
    document.body.classList.add('adventure-stage-shifted');
  }

  function showDialogueBox() {
    var dialogueBox = document.getElementById('adventure-dialogue-box');
    if (!dialogueBox) return;
    isDialogueDismissed = false;
    dialogueBox.classList.remove('hidden', 'pointer-events-none');
    dialogueBox.classList.add('flex');
    dialogueBox.classList.add('opacity-0', 'translate-x-full');
    dialogueBox.classList.remove('opacity-100', 'translate-x-0');

    void dialogueBox.offsetHeight;

    requestAnimationFrame(function () {
      dialogueBox.classList.remove('opacity-0', 'translate-x-full');
      dialogueBox.classList.add('opacity-100', 'translate-x-0');
    });
  }

  function hideDialogueBox() {
    var dialogueBox = document.getElementById('adventure-dialogue-box');
    if (!dialogueBox) return;
    isDialogueDismissed = true;
    dialogueBox.classList.remove('opacity-100', 'translate-x-0');
    dialogueBox.classList.add('opacity-0', 'translate-x-full', 'pointer-events-none');
    if (advDialogueTimer) {
      clearTimeout(advDialogueTimer);
      advDialogueTimer = null;
    }
    setTimeout(function () {
      if (isDialogueDismissed) {
        dialogueBox.classList.add('hidden');
        dialogueBox.classList.remove('flex');
      }
    }, 450);
  }

  function resetAfkTimer() {
    if (afkTimer) clearTimeout(afkTimer);
    isAfkActive = false;
    if (!isAdventureActive) return;
    afkTimer = setTimeout(function () {
      if (!isAdventureActive) return;
      isAfkActive = true;
      if (isDialogueDismissed) {
        showDialogueBox();
      }
      var activeLang = document.documentElement.lang === 'es' ? 'es' : 'en';
      var dict = (typeof I18N !== 'undefined' && I18N[activeLang]) ? I18N[activeLang] : {};
      var afkText = dict.adv_afk || '';
      var avatarSprite = document.getElementById('dialogue-avatar-sprite');
      if (avatarSprite) {
        avatarSprite.src = '/img/character-sprites/front.png';
        hopSprite(avatarSprite);
      }
      playSound('blip');
      typeAdventureDialogue(afkText);
    }, 90000);
  }

  function updateAdventureUI(skipWalkerAnim) {
    if (!isAdventureActive) return;
    if (isDialogueDismissed) {
      showDialogueBox();
    }
    var activeLang = document.documentElement.lang === 'es' ? 'es' : 'en';
    var dict = (typeof I18N !== 'undefined' && I18N[activeLang]) ? I18N[activeLang] : {};
    var stageLabels = dict.adv_stage_labels || [];
    var stageLabelEl = document.getElementById('dialogue-stage-label');
    if (stageLabelEl && stageLabels[currentAdvLevel]) {
      stageLabelEl.textContent = stageLabels[currentAdvLevel];
    }

    if (isAfkActive) {
      typeAdventureDialogue(dict.adv_afk || '');
    } else {
      var textKey = 'adv_lvl_' + currentAdvLevel;
      var text = dict[textKey] || '';
      typeAdventureDialogue(text);
    }

    var railNodes = document.querySelectorAll('.rail-node');
    railNodes.forEach(function (node, idx) {
      var isCurrent = idx === currentAdvLevel;
      if (isCurrent) {
        node.className = 'rail-node group relative z-10 w-8 h-8 sm:w-9 sm:h-9 pixel-corners-sm flex items-center justify-center text-xs sm:text-sm font-mono font-bold transition-all bg-brand-600 text-white border-2 border-brand-400 shadow-lg shadow-brand-500/40 scale-110';
      } else {
        node.className = 'rail-node group relative z-10 w-8 h-8 sm:w-9 sm:h-9 pixel-corners-sm flex items-center justify-center text-xs sm:text-sm font-mono font-bold transition-all bg-slate-900 border border-slate-700/80 text-slate-400 hover:text-white hover:border-brand-500 active:scale-95';
      }
    });

    var targetNode = railNodes[currentAdvLevel];

    // Without a map (phones), the companion stands on a copy of the current level's icon.
    var levelTile = document.getElementById('dialogue-level-tile');
    if (levelTile && targetNode) {
      levelTile.textContent = '';
      targetNode.querySelectorAll('img').forEach(function (img) {
        var icon = img.cloneNode();
        icon.alt = '';
        icon.classList.remove('w-4', 'h-4', 'sm:w-5', 'sm:h-5');
        icon.classList.add('w-5', 'h-5');
        levelTile.appendChild(icon);
      });
    }

    // Without a map it also jumps onto each new tile, while the text changes.
    if (currentAdvLevel !== previousAdvLevel && !hasMap()) {
      jumpAvatar();
    }

    var walkerSprite = document.getElementById('rail-character-sprite');
    placeRailMarkers();

    if (targetNode) {
      if (walkerSprite && !skipWalkerAnim && !isWalkerJumping) {
        if (walkerAnimInterval) {
          clearInterval(walkerAnimInterval);
          walkerAnimInterval = null;
        }
        if (walkerIdleTimeout) {
          clearTimeout(walkerIdleTimeout);
          walkerIdleTimeout = null;
        }

        var isMovingUp = currentAdvLevel < previousAdvLevel;
        var walkFrame1 = isMovingUp ? '/img/character-sprites/back-walk-1.png' : '/img/character-sprites/walk-1.png';
        var walkFrame2 = isMovingUp ? '/img/character-sprites/back-walk-2.png' : '/img/character-sprites/walk-2.png';
        var idleFrame = isMovingUp ? '/img/character-sprites/back.png' : '/img/character-sprites/idle.png';

        // First step lands on the same frame the glide starts, so the sprite never slides while standing still.
        var step = 1;
        walkerSprite.src = walkFrame1;
        walkerAnimInterval = setInterval(function () {
          step++;
          walkerSprite.src = (step % 2 === 1) ? walkFrame1 : walkFrame2;
        }, 110);

        walkerIdleTimeout = setTimeout(function () {
          if (walkerAnimInterval) {
            clearInterval(walkerAnimInterval);
            walkerAnimInterval = null;
          }
          if (walkerSprite) {
            walkerSprite.src = idleFrame;
            if (isMovingUp) {
              walkerIdleTimeout = setTimeout(function () {
                if (!walkerAnimInterval && walkerSprite) {
                  walkerSprite.src = '/img/character-sprites/idle.png';
                }
              }, 220);
            }
          }
        }, 460);
      }
    }
    previousAdvLevel = currentAdvLevel;
  }

  function startAdventure(e) {
    if (e) {
      e.preventDefault();
      e.stopPropagation();
    }

    var photoTarget = document.getElementById('hero-photo-wrapper') || document.getElementById('hero-photo-card') || document.querySelector('#hero');
    if (photoTarget) {
      var rect = photoTarget.getBoundingClientRect();
      var targetY = Math.max(0, Math.round(window.scrollY + rect.top - (window.innerHeight / 2) + (rect.height / 2)));
      isProgrammaticScroll = true;
      if (programmaticScrollTimeout) clearTimeout(programmaticScrollTimeout);
      programmaticScrollTimeout = setTimeout(function () {
        isProgrammaticScroll = false;
      }, 1000);
      window.scrollTo({
        top: targetY,
        behavior: 'smooth'
      });
    }

    if (isAdventureActive) {
      playSound('coin');
      return;
    }

    isAdventureActive = true;
    isDialogueDismissed = false;
    isRailReady = false;
    isAfkActive = false;
    currentAdvLevel = 0;
    previousAdvLevel = 0;

    var walker = document.getElementById('rail-character-walker');
    var indicator = document.getElementById('rail-active-indicator');
    var walkerSprite = document.getElementById('rail-character-sprite');
    var heroImg = document.getElementById('hero-profile-img');
    var portalOverlay = document.getElementById('hero-portal-overlay');
    var portalSpriteWrap = document.getElementById('hero-portal-sprite-wrap');
    var portalSprite = document.getElementById('hero-portal-sprite');
    var avatarSprite = document.getElementById('dialogue-avatar-sprite');

    adventureSession++;

    if (walker) walker.classList.add('opacity-0');
    if (indicator) {
      setRailOffset(indicator, 0);
      indicator.classList.add('opacity-0');
    }
    if (walkerSprite) walkerSprite.src = '/img/character-sprites/walk-1.png';

    if (heroImg) {
      heroImg.classList.remove('blur-0', 'scale-100', 'opacity-100');
      heroImg.classList.add('blur-md', 'scale-95', 'opacity-25');
    }
    if (portalOverlay) {
      portalOverlay.classList.remove('hidden');
      portalOverlay.classList.add('opacity-0');
      void portalOverlay.offsetHeight;
      requestAnimationFrame(function () {
        portalOverlay.classList.remove('opacity-0');
        portalOverlay.classList.add('opacity-100');
      });
    }

    if (portalSpriteWrap && portalSprite) {
      portalSprite.src = '/img/character-sprites/front.png';
      portalSprite.style.transition = 'none';
      portalSprite.style.transform = 'translateY(0px) scale(1, 1)';
      portalSpriteWrap.classList.remove('opacity-0', 'hidden');
      portalSpriteWrap.classList.add('opacity-100');

      later(function () {
        playSound('jump');
        portalSprite.src = '/img/character-sprites/jump.png';
        portalSprite.style.transition = 'transform 0.45s cubic-bezier(0.2, 0.9, 0.3, 1.2)';
        portalSprite.style.transform = 'translateY(-48px)';

        later(function () {
          portalSprite.style.transition = 'transform 0.35s ease-in';
          portalSprite.style.transform = 'translateY(0px)';

          later(function () {
            portalSprite.src = '/img/character-sprites/front.png';
            playSound('coin');
            portalSprite.style.transition = 'transform 0.18s ease-out';
            portalSprite.style.transform = 'scale(1.08, 0.92)';

            later(function () {
              portalSprite.style.transform = 'scale(1, 1)';
            }, 180);

            later(function () {
              portalSprite.style.transition = 'transform 1.25s linear';
              portalSprite.style.transform = 'translateY(280px)';

              // Start on a walk frame right away so the sprite never slides while standing.
              var portalStep = 1;
              portalSprite.src = '/img/character-sprites/walk-1.png';
              var portalWalkInterval = every(function () {
                portalStep++;
                portalSprite.src = (portalStep % 2 === 1) ? '/img/character-sprites/walk-1.png' : '/img/character-sprites/walk-2.png';
              }, 120);

              later(function () {
                clearInterval(portalWalkInterval);
                portalSpriteWrap.classList.remove('opacity-100');
                portalSpriteWrap.classList.add('opacity-0');
                if (portalOverlay) {
                  portalOverlay.classList.remove('opacity-100');
                  portalOverlay.classList.add('opacity-0');
                }

                if (heroImg) {
                  heroImg.classList.remove('blur-md', 'blur-sm', 'scale-95', 'opacity-25', 'opacity-35');
                  heroImg.classList.add('blur-0', 'scale-100', 'opacity-100');
                }

                later(function () {
                  portalSpriteWrap.classList.add('hidden');
                  if (portalOverlay) portalOverlay.classList.add('hidden');
                  portalSprite.style.transition = '';
                  portalSprite.style.transform = 'translateY(0px)';
                }, 300);

                updateAdventureContentShift(true);
                isRailReady = true;
                if (hasMap()) showRail();

                if (walker && walkerSprite) {
                  var startTop = -180;
                  var targetLevel0Top = 12;
                  var wrapperEl = document.getElementById('adventure-rail-wrapper');
                  var node0 = document.querySelector('.rail-node[data-level="0"]');
                  var walkerH = walker.offsetHeight || 80;

                  if (wrapperEl) {
                    var wrapperRect = wrapperEl.getBoundingClientRect();
                    var railScale = getRailScale(wrapperEl, wrapperRect);
                    // Drop in from above the top edge of the window (over the header), so the entrance
                    // is visible at every size and even if the page is scrolled meanwhile.
                    startTop = Math.min(-180, Math.round(-wrapperRect.top / railScale - walkerH));
                    if (node0) {
                      var node0Rect = node0.getBoundingClientRect();
                      var nodeCenterY = ((node0Rect.top - wrapperRect.top) + (node0Rect.height / 2)) / railScale;
                      targetLevel0Top = Math.round(nodeCenterY - walkerH / 2);
                    }
                  }

                  walker.style.transition = 'none';
                  setRailOffset(walker, startTop);
                  walkerSprite.src = '/img/character-sprites/walk-1.png';
                  walker.classList.remove('opacity-0');

                  void walker.offsetHeight;

                  var walkDurationMs = 850;
                  walker.style.transition = 'transform ' + walkDurationMs + 'ms cubic-bezier(0.25, 0.1, 0.25, 1)';
                  setRailOffset(walker, targetLevel0Top);

                  var railStep = 1;
                  var railWalkInterval = every(function () {
                    railStep++;
                    walkerSprite.src = (railStep % 2 === 1) ? '/img/character-sprites/walk-1.png' : '/img/character-sprites/walk-2.png';
                  }, 110);

                  later(function () {
                    clearInterval(railWalkInterval);
                    walker.style.transition = '';
                    walkerSprite.src = '/img/character-sprites/jump.png';
                    hopSprite(walkerSprite);
                    playSound('coin');

                    later(function () {
                      walkerSprite.src = '/img/character-sprites/idle.png';
                    }, 250);

                    if (indicator) indicator.classList.remove('opacity-0');

                    showDialogueBox();
                    if (avatarSprite) {
                      avatarSprite.src = '/img/character-sprites/jump.png';
                      hopSprite(avatarSprite);
                      later(function () {
                        avatarSprite.src = '/img/character-sprites/front.png';
                      }, 450);
                    }

                    currentAdvLevel = 0;
                    previousAdvLevel = 0;
                    updateAdventureUI(true);
                    resetAfkTimer();
                  }, walkDurationMs);
                }
              }, 1250);
            }, 450);
          }, 350);
        }, 450);
      }, 350);
    } else {
      updateAdventureContentShift(true);
      isRailReady = true;
      if (hasMap()) showRail();
      if (walker) walker.classList.remove('opacity-0');
      if (indicator) indicator.classList.remove('opacity-0');
      showDialogueBox();
      currentAdvLevel = 0;
      updateAdventureUI();
      resetAfkTimer();
    }
  }

  function closeAdventure(e) {
    if (e) {
      e.preventDefault();
      e.stopPropagation();
    }
    if (!isAdventureActive) return;
    isAdventureActive = false;
    isDialogueDismissed = false;
    isRailReady = false;
    isAfkActive = false;
    adventureSession++;
    clearIntroIntervals();
    if (walkerAnimInterval) {
      clearInterval(walkerAnimInterval);
      walkerAnimInterval = null;
    }
    if (walkerIdleTimeout) {
      clearTimeout(walkerIdleTimeout);
      walkerIdleTimeout = null;
    }
    playSound('exit');

    currentAdvLevel = 0;
    previousAdvLevel = 0;

    var heroImg = document.getElementById('hero-profile-img');
    var portalOverlay = document.getElementById('hero-portal-overlay');
    var portalSpriteWrap = document.getElementById('hero-portal-sprite-wrap');
    var portalSprite = document.getElementById('hero-portal-sprite');
    if (heroImg) {
      heroImg.classList.remove('blur-md', 'blur-sm', 'scale-95', 'opacity-25', 'opacity-35');
      heroImg.classList.add('blur-0', 'scale-100', 'opacity-100');
    }
    if (portalOverlay) {
      portalOverlay.classList.remove('opacity-100');
      portalOverlay.classList.add('opacity-0', 'hidden');
    }
    if (portalSpriteWrap) {
      portalSpriteWrap.classList.remove('opacity-100');
      portalSpriteWrap.classList.add('opacity-0', 'hidden');
    }
    if (portalSprite) {
      portalSprite.style.transition = '';
      portalSprite.style.transform = 'translateY(0px)';
    }

    updateAdventureContentShift(false);

    if (afkTimer) {
      clearTimeout(afkTimer);
      afkTimer = null;
    }

    var rail = document.getElementById('adventure-rail');
    if (rail) {
      rail.classList.remove('opacity-100', 'translate-x-0');
      rail.classList.add('opacity-0', 'translate-x-48', 'pointer-events-none');
    }
    hideDialogueBox();

    var walker = document.getElementById('rail-character-walker');
    var indicator = document.getElementById('rail-active-indicator');
    var walkerSprite = document.getElementById('rail-character-sprite');
    var avatarSprite = document.getElementById('dialogue-avatar-sprite');
    var avatarBtn = document.getElementById('dialogue-avatar-btn');

    if (walker) {
      walker.style.transition = '';
      setRailOffset(walker, 0);
      walker.classList.add('opacity-0');
      walker.classList.remove('is-jumping');
      walker.style.pointerEvents = '';
    }
    if (indicator) {
      setRailOffset(indicator, 0);
    }
    isWalkerJumping = false;
    isAvatarJumping = false;
    if (avatarJumpTimer) {
      clearTimeout(avatarJumpTimer);
      avatarJumpTimer = null;
    }
    if (avatarBtn) {
      avatarBtn.style.pointerEvents = '';
    }
    if (walkerSprite) {
      walkerSprite.classList.remove('animate-pixel-jump');
      walkerSprite.src = '/img/character-sprites/idle.png';
    }
    if (avatarSprite) {
      avatarSprite.classList.remove('animate-pixel-jump');
      avatarSprite.src = '/img/character-sprites/front.png';
    }

    var railNodes = document.querySelectorAll('.rail-node');
    railNodes.forEach(function (node, idx) {
      if (idx === 0) {
        node.className = 'rail-node group relative z-10 w-8 h-8 sm:w-9 sm:h-9 pixel-corners-sm flex items-center justify-center text-xs sm:text-sm font-mono font-bold transition-all bg-brand-600 text-white border-2 border-brand-400 shadow-lg shadow-brand-500/40 scale-110';
      } else {
        node.className = 'rail-node group relative z-10 w-8 h-8 sm:w-9 sm:h-9 pixel-corners-sm flex items-center justify-center text-xs sm:text-sm font-mono font-bold transition-all bg-slate-900 border border-slate-700/80 text-slate-400 hover:text-white hover:border-brand-500 active:scale-95';
      }
    });

    setTimeout(function () {
      if (rail) {
        rail.classList.add('hidden');
        rail.classList.remove('flex');
      }
      if (advDialogueTimer) {
        clearTimeout(advDialogueTimer);
        advDialogueTimer = null;
      }
    }, 450);
  }

  function initAdventureMode() {
    var startBtn = document.getElementById('start-adventure-btn');
    var rail = document.getElementById('adventure-rail');
    var dialogueBox = document.getElementById('adventure-dialogue-box');
    var photoCard = document.getElementById('hero-photo-card');
    var avatarBtn = document.getElementById('dialogue-avatar-btn');
    var muteBtns = [document.getElementById('dialogue-mute-btn')].filter(Boolean);
    var railExitBtn = document.getElementById('rail-exit-btn');
    var dialogueCloseBtn = document.getElementById('dialogue-close-btn');
    var railNodes = document.querySelectorAll('.rail-node');
    var sectionIds = ['#hero', '#about', '#experience', '#projects', '#education', '#skills', '#mindset', '#interests', '#contact'];

    if (!startBtn || !rail || !dialogueBox || !photoCard) return;

    startBtn.addEventListener('click', startAdventure);
    startBtn.addEventListener('touchend', startAdventure);

    function dismissDialogue(e) {
      if (e) {
        e.preventDefault();
        e.stopPropagation();
      }
      if (!hasMap()) {
        closeAdventure(e);
        return;
      }
      playSound('exit');
      hideDialogueBox();
    }

    if (railExitBtn) {
      railExitBtn.addEventListener('click', closeAdventure);
      railExitBtn.addEventListener('touchend', closeAdventure);
    }

    if (dialogueCloseBtn) {
      dialogueCloseBtn.addEventListener('click', dismissDialogue);
      dialogueCloseBtn.addEventListener('touchend', dismissDialogue);
    }

    muteBtns.forEach(function (btn) {
      if (btn) {
        btn.addEventListener('click', function (e) {
          if (window.PortfolioAudio && typeof window.PortfolioAudio.toggle === 'function') {
            window.PortfolioAudio.toggle(e);
          }
        });
        btn.addEventListener('touchend', function (e) {
          if (window.PortfolioAudio && typeof window.PortfolioAudio.toggle === 'function') {
            window.PortfolioAudio.toggle(e);
          }
        });
      }
    });

    if (avatarBtn) {
      avatarBtn.addEventListener('click', function (e) {
        if (e) e.stopPropagation();
        if (isAvatarJumping) return;
        resetAfkTimer();
        playSound('jump');
        jumpAvatar();
      });
    }

    railNodes.forEach(function (node, idx) {
      node.addEventListener('click', function () {
        resetAfkTimer();
        if (isDialogueDismissed) {
          showDialogueBox();
        }
        var targetId = sectionIds[idx];
        var targetEl = targetId ? document.querySelector(targetId) : null;

        if (currentAdvLevel !== idx) {
          isProgrammaticScroll = true;
          if (programmaticScrollTimeout) clearTimeout(programmaticScrollTimeout);
          programmaticScrollTimeout = setTimeout(function () {
            isProgrammaticScroll = false;
          }, 600);
          currentAdvLevel = idx;
          playSound('level');
          updateAdventureUI();
        }

        if (targetEl) {
          targetEl.scrollIntoView({ behavior: 'smooth' });
        }
      });
    });

    var releaseProgrammaticScroll = function () {
      if (isProgrammaticScroll) {
        isProgrammaticScroll = false;
        if (programmaticScrollTimeout) {
          clearTimeout(programmaticScrollTimeout);
          programmaticScrollTimeout = null;
        }
      }
    };
    window.addEventListener('wheel', releaseProgrammaticScroll, { passive: true });
    window.addEventListener('touchmove', releaseProgrammaticScroll, { passive: true });

    var isScrollingThrottle = false;
    window.addEventListener('scroll', function () {
      if (!isAdventureActive) return;
      resetAfkTimer();

      if (isProgrammaticScroll) {
        if (programmaticScrollTimeout) clearTimeout(programmaticScrollTimeout);
        programmaticScrollTimeout = setTimeout(function () {
          isProgrammaticScroll = false;
        }, 200);
        return;
      }

      if (isScrollingThrottle) return;
      isScrollingThrottle = true;

      requestAnimationFrame(function () {
        var sections = sectionIds.map(function (id) {
          return document.querySelector(id);
        });
        var viewportCheck = window.innerHeight * 0.38;
        var bestIdx = 0;
        var minDiff = Infinity;

        var isAtBottom = (window.innerHeight + window.scrollY) >= (document.documentElement.scrollHeight - 60);
        if (isAtBottom) {
          bestIdx = sections.length - 1;
        } else if (window.scrollY <= 80) {
          bestIdx = 0;
        } else {
          sections.forEach(function (sec, idx) {
            if (!sec) return;
            var rect = sec.getBoundingClientRect();
            var diff = Math.abs(rect.top - viewportCheck);
            if (rect.top <= viewportCheck + 80 && diff < minDiff) {
              minDiff = diff;
              bestIdx = idx;
            }
          });
        }

        if (bestIdx !== currentAdvLevel) {
          currentAdvLevel = bestIdx;
          playSound('level');
          if (isDialogueDismissed) {
            showDialogueBox();
          }
          updateAdventureUI();
        }

        isScrollingThrottle = false;
      });
    }, { passive: true });

    window.addEventListener('scrollend', function () {
      if (programmaticScrollTimeout) {
        clearTimeout(programmaticScrollTimeout);
        programmaticScrollTimeout = null;
      }
      isProgrammaticScroll = false;
    });

    var railWalker = document.getElementById('rail-character-walker');
    if (railWalker) {
      railWalker.addEventListener('click', function (e) {
        if (e) e.stopPropagation();
        if (isWalkerJumping) return;
        isWalkerJumping = true;
        railWalker.classList.add('is-jumping');
        resetAfkTimer();
        playSound('jump');
        if (isDialogueDismissed) {
          showDialogueBox();
          updateAdventureUI();
        }
        var walkerSprite = document.getElementById('rail-character-sprite');
        if (walkerSprite) {
          walkerSprite.classList.add('animate-pixel-jump');
          walkerSprite.src = '/img/character-sprites/jump.png';
          setTimeout(function () {
            walkerSprite.classList.remove('animate-pixel-jump');
            walkerSprite.src = '/img/character-sprites/idle.png';
            isWalkerJumping = false;
            railWalker.classList.remove('is-jumping');
          }, 500);
        } else {
          isWalkerJumping = false;
          railWalker.classList.remove('is-jumping');
        }
      });
    }

    window.addEventListener('resize', syncRailWithViewport);
  }

  window.PortfolioAdventure = {
    init: initAdventureMode,
    start: startAdventure,
    close: closeAdventure,
    updateUI: updateAdventureUI,
    isActive: function () {
      return isAdventureActive;
    }
  };
})();
