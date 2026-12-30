(() => {
  const REPO_DOCS = "https://github.com/CodeWith-Sanchit/sonus/blob/main/docs/engines/";

  // ---------------------------------------------------------------------------
  // Theme Toggle (synced with Visus: dark / paper)
  // ---------------------------------------------------------------------------
  const rootEl = document.documentElement;
  const themeToggle = document.getElementById("theme-toggle");
  const savedTheme = (() => {
    try { return localStorage.getItem("sonus-theme"); } catch { return null; }
  })();
  if (savedTheme === "paper" || savedTheme === "dark") {
    rootEl.setAttribute("data-theme", savedTheme);
  }

  function syncThemeLabel() {
    if (!themeToggle) return;
    const isDark = rootEl.getAttribute("data-theme") !== "paper";
    const label = isDark ? "Switch to light theme" : "Switch to dark theme";
    themeToggle.setAttribute("aria-label", label);
    themeToggle.setAttribute("title", label);
  }
  syncThemeLabel();

  if (themeToggle) {
    themeToggle.addEventListener("click", () => {
      const next = rootEl.getAttribute("data-theme") === "paper" ? "dark" : "paper";
      rootEl.setAttribute("data-theme", next);
      try { localStorage.setItem("sonus-theme", next); } catch {}
      syncThemeLabel();
    });
  }

  // ---------------------------------------------------------------------------
  // Mobile Navigation Menu
  // ---------------------------------------------------------------------------
  const navToggle = document.getElementById("nav-toggle");
  const primaryNav = document.getElementById("primary-nav");
  if (navToggle && primaryNav) {
    const closeNav = () => {
      primaryNav.classList.remove("is-open");
      navToggle.setAttribute("aria-expanded", "false");
    };
    navToggle.addEventListener("click", () => {
      const open = primaryNav.classList.toggle("is-open");
      navToggle.setAttribute("aria-expanded", String(open));
    });
    primaryNav.querySelectorAll("a").forEach((link) => {
      link.addEventListener("click", closeNav);
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") closeNav();
    });
  }

  // ---------------------------------------------------------------------------
  // Engine Registry (mirrors src/engines/ and src/stt/)
  // ---------------------------------------------------------------------------
  const ENGINES = [
    { name: "Qwen3", category: "tts", platform: "mlx", runtime: "MLX", platformLabel: "Apple Silicon", desc: "Premium quality TTS with voice design, custom voice, and voice cloning.", doc: "qwen.md" },
    { name: "Kokoro", category: "tts", platform: "cross", runtime: "ONNX", platformLabel: "Cross-platform", desc: "Fast multilingual workhorse with 54 built-in voices across 9 languages.", doc: "kokoro.md" },
    { name: "Piper", category: "tts", platform: "cross", runtime: "ONNX", platformLabel: "Cross-platform", desc: "Ultra-fast local synthesis covering 100+ languages with tiny models.", doc: "piper.md" },
    { name: "Chatterbox Turbo", category: "tts", platform: "mlx", runtime: "MLX", platformLabel: "Apple Silicon", desc: "High-fidelity zero-shot voice cloning — feed a WAV, get a twin.", doc: "chatterbox.md" },
    { name: "CosyVoice2", category: "tts", platform: "cross", runtime: "PyTorch", platformLabel: "Cross-platform", desc: "Zero-shot multilingual TTS with emotion and prosody control.", doc: "cosyvoice.md" },
    { name: "Fish Speech", category: "tts", platform: "cross", runtime: "PyTorch / MLX", platformLabel: "Cross-platform", desc: "Multilingual V1.5 and S2 Pro speech synthesis with voice cloning.", doc: "fish_speech.md" },
    { name: "MusicGen / AudioGen", category: "gen", platform: "mlx", runtime: "MLX", platformLabel: "Apple Silicon", desc: "Local text-to-music and text-to-SFX generation on Metal GPU.", doc: "musicgen.md" },
    { name: "Riffusion", category: "gen", platform: "cross", runtime: "Diffusers", platformLabel: "Cross-platform", desc: "Fast text-to-music via spectrogram diffusion.", doc: "riffusion.md" },
    { name: "Stable Audio Open", category: "gen", platform: "cross", runtime: "Diffusers", platformLabel: "Cross-platform", desc: "High-quality stereo music and sound effects up to 47 seconds.", doc: "stable_audio.md" },
    { name: "AudioLDM", category: "gen", platform: "cross", runtime: "Diffusers", platformLabel: "Cross-platform", desc: "Latent diffusion audio generator for ambient textures and SFX.", doc: "audioldm.md" },
    { name: "TangoFlux", category: "gen", platform: "cross", runtime: "Diffusers", platformLabel: "Cross-platform", desc: "Fast text-to-audio flow matching for crisp sound effects.", doc: "tangoflux.md" },
    { name: "Whisper MLX", category: "stt", platform: "mlx", runtime: "MLX", platformLabel: "Apple Silicon", desc: "Local speech-to-text transcription across 5 model sizes.", doc: "whisper.md" },
    { name: "Faster-Whisper", category: "stt", platform: "cross", runtime: "CTranslate2", platformLabel: "Cross-platform", desc: "Cross-platform speech-to-text engine for CPU and CUDA.", doc: "faster_whisper.md" }
  ];

  // ---------------------------------------------------------------------------
  // Static Sample Clips (drop MP3s into site/assets/samples/ to enable playback)
  // ---------------------------------------------------------------------------
  const SAMPLES = [
    {
      id: "tts-kokoro",
      modality: "TTS",
      title: "Natural narration",
      engine: "Kokoro · af_heart (ONNX)",
      prompt: "“Every word you’re hearing right now was generated offline — no cloud, no API key, no one listening.”",
      file: "assets/samples/tts-kokoro.mp3"
    },
    {
      id: "tts-qwen",
      modality: "TTS",
      title: "Zero-shot voice cloning",
      engine: "Qwen3 1.7B Base 8-bit (MLX)",
      prompt: "“Late night in the studio. Just the hum of local silicon, a blank timeline, and a voice that never leaves your desk.”",
      file: "assets/samples/tts-qwen.mp3"
    },
    {
      id: "tts-piper",
      modality: "TTS",
      title: "Instant low-latency readout",
      engine: "Piper · en_GB-cori-high (ONNX)",
      prompt: "“Build complete. Twelve tests passed in 0.4 seconds. Deploying local preview now.”",
      file: "assets/samples/tts-piper.mp3"
    },
    {
      id: "music-musicgen",
      modality: "Music",
      title: "Lo-fi ambient bed",
      engine: "MusicGen Small (MLX)",
      prompt: "Prompt: “Warm analog synth pad with subtle vinyl crackle and gentle lo-fi beat, 85 BPM”",
      file: "assets/samples/music-musicgen.mp3"
    },
    {
      id: "sfx-tangoflux",
      modality: "SFX",
      title: "Foley & sound design",
      engine: "TangoFlux (Flow Matching)",
      prompt: "Prompt: “Steady rain tapping on a window pane with distant rolling thunder”",
      file: "assets/samples/sfx-rain.mp3"
    }
  ];

  // ---------------------------------------------------------------------------
  // API Console Snippets
  // ---------------------------------------------------------------------------
  const SNIPPETS = {
    openai: `curl -X POST http://localhost:8000/v1/audio/speech \\
  -H "Content-Type: application/json" \\
  -d '{
    "model": "kokoro",
    "input": "Hello from your local audio hub.",
    "voice": "af_bella"
  }' \\
  --output hello.mp3`,
    ssml: `curl -X POST http://localhost:8000/v1/audio/speech \\
  -H "Content-Type: application/json" \\
  -d '{
    "model": "kokoro",
    "input": "<speak><voice name=\\"af_bella\\">Welcome to Sonus.</voice><break time=\\"500ms\\"/><voice name=\\"am_adam\\"><prosody rate=\\"1.05\\">All generated locally.</prosody></voice></speak>"
  }' \\
  --output dialogue.mp3`,
    native: `curl -X POST http://localhost:8000/tts \\
  -H "Content-Type: application/json" \\
  -d '{
    "text": "Speak freely, entirely offline.",
    "model": "kokoro-v1.0",
    "speaker_name": "af_heart"
  }' \\
  --output speech.mp3`,
    stt: `curl -X POST http://localhost:8000/v1/audio/transcriptions \\
  -F "file=@speech.mp3" \\
  -F "model=whisper-base" \\
  -F "language=en" \\
  -F "temperature=0.0"`,
    mcp: `{
  "mcpServers": {
    "sonus": {
      "command": "uvx",
      "args": ["mcp", "run", "http://localhost:8000/mcp"]
    }
  }
}`
  };

  // ---------------------------------------------------------------------------
  // Render Engine Ledger & Filter
  // ---------------------------------------------------------------------------
  const ledgerEl = document.getElementById("engine-ledger");
  function renderEngines(filter = "all") {
    if (!ledgerEl) return;
    const filtered = ENGINES.filter((e) => {
      if (filter === "all") return true;
      if (filter === "cross" || filter === "mlx") return e.platform === filter;
      return e.category === filter;
    });

    ledgerEl.innerHTML = filtered
      .map((e) => {
        const badgeClass = e.platform === "cross" ? "badge badge-sage" : "badge badge-amber";
        const docLink = e.doc
          ? `<a class="engine-doc mono" href="${REPO_DOCS}${e.doc}" target="_blank" rel="noopener">docs ↗</a>`
          : `<span class="engine-doc mono">src/stt</span>`;
        return `
          <div class="engine-row" role="listitem">
            <span class="engine-name">${e.name}</span>
            <span class="engine-runtime mono">${e.runtime}</span>
            <span><span class="${badgeClass}">${e.platformLabel}</span></span>
            <span class="engine-desc">${e.desc}</span>
            ${docLink}
          </div>
        `;
      })
      .join("");
  }

  document.querySelectorAll(".filter-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".filter-btn").forEach((b) => {
        b.classList.remove("active");
        b.setAttribute("aria-selected", "false");
      });
      btn.classList.add("active");
      btn.setAttribute("aria-selected", "true");
      renderEngines(btn.dataset.filter);
    });
  });

  renderEngines("all");

  // ---------------------------------------------------------------------------
  // Audio Sample Rack (with graceful detection for local MP3 files)
  // ---------------------------------------------------------------------------
  const sampleRackEl = document.getElementById("sample-rack");
  const deckStatusEl = document.getElementById("deck-active-label");
  let activeAudio = null;
  let activeRow = null;
  let isPlayingWave = false;

  const PLAY_ICON = `<svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M8 5v14l11-7z"/></svg>`;
  const PAUSE_ICON = `<svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M6 5h4v14H6zm8 0h4v14h-4z"/></svg>`;

  function stopActiveAudio() {
    if (activeAudio) {
      activeAudio.pause();
      activeAudio.currentTime = 0;
    }
    if (activeRow) {
      activeRow.classList.remove("is-playing");
      const btn = activeRow.querySelector(".play-btn");
      if (btn) btn.innerHTML = PLAY_ICON;
    }
    activeAudio = null;
    activeRow = null;
    isPlayingWave = false;
    if (deckStatusEl) deckStatusEl.textContent = "IDLE · READY";
  }

  if (sampleRackEl) {
    sampleRackEl.innerHTML = SAMPLES.map(
      (s) => `
      <div class="sample-row" data-id="${s.id}" data-file="${s.file}">
        <button class="play-btn" type="button" aria-label="Play ${s.title}">${PLAY_ICON}</button>
        <div>
          <div class="sample-meta-title">
            <span class="badge ${s.modality === "TTS" ? "badge-amber" : "badge-sage"}">${s.modality}</span>
            <span>${s.title}</span>
          </div>
          <div class="sample-engine mono">${s.engine}</div>
        </div>
        <div class="sample-prompt">${s.prompt}</div>
        <div class="sample-status mono" data-status-for="${s.id}">READY TO PLAY</div>
      </div>`
    ).join("");

    sampleRackEl.querySelectorAll(".sample-row").forEach((row) => {
      const btn = row.querySelector(".play-btn");
      const statusEl = row.querySelector(".sample-status");
      const file = row.dataset.file;

      btn.addEventListener("click", () => {
        if (activeRow === row && activeAudio && !activeAudio.paused) {
          stopActiveAudio();
          return;
        }
        stopActiveAudio();

        const audio = new Audio(file);
        audio.addEventListener("ended", stopActiveAudio);
        audio.addEventListener("error", () => {
          statusEl.textContent = "CLIP PENDING";
          statusEl.classList.add("missing");
          statusEl.classList.remove("ready");
          stopActiveAudio();
        });

        activeAudio = audio;
        activeRow = row;
        audio
          .play()
          .then(() => {
            row.classList.add("is-playing");
            btn.innerHTML = PAUSE_ICON;
            statusEl.textContent = "PLAYING";
            statusEl.classList.add("ready");
            statusEl.classList.remove("missing");
            isPlayingWave = true;
            if (deckStatusEl) deckStatusEl.textContent = "SIGNAL · PLAYING";
          })
          .catch(() => {
            statusEl.textContent = "CLIP PENDING";
            statusEl.classList.add("missing");
            stopActiveAudio();
          });
      });
    });
  }

  // ---------------------------------------------------------------------------
  // Studio Screenshot Gallery
  // ---------------------------------------------------------------------------
  const GALLERY_SLIDES = [
    {
      label: "TTS Studio",
      title: "Text-to-Speech Studio",
      url: "http://localhost:8000",
      src: "assets/webui-tts.png",
      alt: "Sonus TTS Studio with custom voices, SFX library, presets, SSML controls, and output history",
      desc: "Single and batch synthesis with voice cloning, SFX library, presets, and inline output playback."
    },
    {
      label: "SSML",
      title: "SSML Scripting & Multi-Voice Dialogue",
      url: "http://localhost:8000 · SSML Mode",
      src: "assets/webui-ssml.png",
      alt: "Sonus SSML editor showing speak, voice, break, and prosody tags with built-in templates",
      desc: "Mix multiple voices, pauses (<break>), speed (<prosody>), spell-out, and inline SFX tags in a single script — plus Auto-SSML chunking for long text."
    },
    {
      label: "Music / SFX",
      title: "Music & Sound Effects Generation",
      url: "http://localhost:8000 · Music / SFX",
      src: "assets/webui-music.png",
      alt: "Sonus Music and SFX generation tab with prompt editor, duration, and model selector",
      desc: "Text-to-music and text-to-SFX powered by MusicGen, AudioGen, Riffusion, Stable Audio Open, AudioLDM, and TangoFlux."
    },
    {
      label: "Transcribe (STT)",
      title: "Local Speech-to-Text Transcription",
      url: "http://localhost:8000 · Transcribe",
      src: "assets/webui-stt.png",
      alt: "Sonus Transcribe tab for local audio file upload and Whisper transcription",
      desc: "Upload audio files directly in the studio for offline transcription via Whisper MLX or cross-platform Faster-Whisper."
    },
    {
      label: "Manage Models",
      title: "Model Management",
      url: "http://localhost:8000 · Manage Models",
      src: "assets/webui-models.png",
      alt: "Sonus Manage Models modal showing installed and available TTS, music, SFX, and STT models",
      desc: "Inspect installed weights, disk usage, and available engines across MLX, ONNX, and PyTorch from one modal."
    },
    {
      label: "MCP Discovery",
      title: "Model Context Protocol (MCP)",
      url: "http://localhost:8000 · MCP",
      src: "assets/webui-mcp.png",
      alt: "Sonus MCP discovery modal showing resources and client configuration snippets",
      desc: "Expose Sonus capabilities to AI assistants over Streamable HTTP so they can browse models, voices, SFX, and presets."
    }
  ];

  const galleryImg = document.getElementById("gallery-img");
  const galleryTitle = document.getElementById("gallery-title");
  const galleryDesc = document.getElementById("gallery-desc");
  const galleryUrl = document.getElementById("gallery-url");
  const galleryCounter = document.getElementById("gallery-counter");
  const galleryThumbs = document.getElementById("gallery-thumbs");
  const galleryTabs = document.querySelectorAll(".gallery-tab");
  let currentSlide = 0;

  if (galleryThumbs) {
    galleryThumbs.innerHTML = GALLERY_SLIDES.map(
      (s, i) => `
      <button class="gallery-thumb${i === 0 ? " active" : ""}" data-slide="${i}" type="button" aria-label="View ${s.title}">
        <img src="${s.src}" alt="" loading="lazy" />
        <span>${s.label}</span>
      </button>`
    ).join("");
  }

  function showSlide(index) {
    currentSlide = (index + GALLERY_SLIDES.length) % GALLERY_SLIDES.length;
    const s = GALLERY_SLIDES[currentSlide];
    if (galleryImg) {
      galleryImg.src = s.src;
      galleryImg.alt = s.alt;
    }
    if (galleryTitle) galleryTitle.textContent = s.title;
    if (galleryDesc) galleryDesc.textContent = s.desc;
    if (galleryUrl) galleryUrl.textContent = s.url;
    if (galleryCounter) galleryCounter.textContent = `${currentSlide + 1} / ${GALLERY_SLIDES.length}`;

    galleryTabs.forEach((t, i) => {
      t.classList.toggle("active", i === currentSlide);
      t.setAttribute("aria-selected", i === currentSlide ? "true" : "false");
    });
    document.querySelectorAll(".gallery-thumb").forEach((th, i) => {
      th.classList.toggle("active", i === currentSlide);
    });
  }

  galleryTabs.forEach((t) => {
    t.addEventListener("click", () => showSlide(Number(t.dataset.slide)));
  });
  document.querySelectorAll(".gallery-thumb").forEach((th) => {
    th.addEventListener("click", () => showSlide(Number(th.dataset.slide)));
  });
  const prevBtn = document.getElementById("gallery-prev");
  const nextBtn = document.getElementById("gallery-next");
  if (prevBtn) prevBtn.addEventListener("click", () => showSlide(currentSlide - 1));
  if (nextBtn) nextBtn.addEventListener("click", () => showSlide(currentSlide + 1));

  // ---------------------------------------------------------------------------
  // API Console Tabs & Copy Buttons
  // ---------------------------------------------------------------------------
  const consoleCodeEl = document.getElementById("console-code");
  function setSnippet(key) {
    if (consoleCodeEl && SNIPPETS[key]) {
      consoleCodeEl.textContent = SNIPPETS[key];
    }
  }
  setSnippet("openai");

  document.querySelectorAll(".console-tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      document.querySelectorAll(".console-tab").forEach((t) => {
        t.classList.remove("active");
        t.setAttribute("aria-selected", "false");
      });
      tab.classList.add("active");
      tab.setAttribute("aria-selected", "true");
      setSnippet(tab.dataset.tab);
    });
  });

  function copyWithFeedback(text, btn) {
    if (!navigator.clipboard) return;
    navigator.clipboard.writeText(text).then(() => {
      const orig = btn.textContent;
      btn.textContent = "Copied";
      setTimeout(() => (btn.textContent = orig), 1400);
    });
  }

  const copyConsoleBtn = document.getElementById("copy-code-btn");
  if (copyConsoleBtn && consoleCodeEl) {
    copyConsoleBtn.addEventListener("click", () => copyWithFeedback(consoleCodeEl.textContent, copyConsoleBtn));
  }

  document.querySelectorAll("[data-copy-target]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = document.getElementById(btn.dataset.copyTarget);
      if (target) copyWithFeedback(target.textContent, btn);
    });
  });

  // ---------------------------------------------------------------------------
  // Hero Waveform Canvas (subtle idle breath; livelier when playing a sample)
  // ---------------------------------------------------------------------------
  const canvas = document.getElementById("hero-waveform");
  if (canvas && canvas.getContext) {
    const ctx = canvas.getContext("2d");
    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let t = 0;

    function draw() {
      const styles = getComputedStyle(rootEl);
      const accent = styles.getPropertyValue("--cyan").trim() || "#58a6ff";
      const okColor = styles.getPropertyValue("--ok").trim() || "#3fb950";
      const isPaper = rootEl.getAttribute("data-theme") === "paper";
      const secondary = isPaper ? "#d29922" : okColor;

      const w = canvas.width;
      const h = canvas.height;
      const mid = h / 2;
      ctx.clearRect(0, 0, w, h);

      // Subtle center guide line
      ctx.strokeStyle = isPaper ? "rgba(244, 240, 232, 0.16)" : "#30363d";
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(0, mid);
      ctx.lineTo(w, mid);
      ctx.stroke();

      // Secondary harmonic
      ctx.strokeStyle = secondary;
      ctx.globalAlpha = 0.42;
      ctx.lineWidth = 1.25;
      ctx.beginPath();
      for (let x = 0; x <= w; x += 2) {
        const norm = x / w;
        const env = Math.sin(norm * Math.PI);
        const amp = (isPlayingWave ? 26 : 11) * env;
        const y = mid + Math.sin(norm * 14 - t * 1.4) * amp * Math.cos(norm * 5 + t * 0.5);
        if (x === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
      ctx.stroke();
      ctx.globalAlpha = 1;

      // Primary accent wave
      ctx.strokeStyle = accent;
      ctx.lineWidth = 1.75;
      ctx.beginPath();
      for (let x = 0; x <= w; x += 2) {
        const norm = x / w;
        const env = Math.sin(norm * Math.PI);
        const amp = (isPlayingWave ? 42 : 20) * env;
        const y = mid + Math.sin(norm * 18 + t * 2.1) * amp * (0.65 + 0.35 * Math.sin(norm * 7 - t));
        if (x === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
      ctx.stroke();

      if (!reducedMotion) {
        t += isPlayingWave ? 0.055 : 0.022;
        requestAnimationFrame(draw);
      }
    }

    draw();
  }
})();
