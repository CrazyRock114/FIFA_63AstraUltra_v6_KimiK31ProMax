(() => {
  const data = JSON.parse(document.getElementById("striker-voice-lab-data").textContent);
  let ticket = 0;
  let context = null;
  let current = [];
  let cancelCurrent = null;
  let activeButton = null;
  const byId = id => data.samples.find(sample => sample.id === id);
  function audioContext() {
    if (!context) context = new (window.AudioContext || window.webkitAudioContext)();
    return context;
  }
  async function decode(clip) {
    const bytes = Uint8Array.from(atob(clip), char => char.charCodeAt(0));
    return audioContext().decodeAudioData(bytes.buffer);
  }
  function stop() {
    ticket++;
    const cancel = cancelCurrent;
    cancelCurrent = null;
    cancel?.(new Error("interrupted"));
    for (const source of current) {
      try { source.stop(); } catch {}
    }
    current = [];
    activeButton?.classList.remove("audible");
    activeButton?.setAttribute("aria-pressed", "false");
    activeButton = null;
    globalThis.StrikerCommentary?.stop();
  }
  function sample() {
    return byId(document.getElementById("voiceLabSelect")?.value) || data.samples[0];
  }
  function describe(item, variant) {
    const text = document.getElementById("voiceLabText");
    const meta = document.getElementById("voiceLabMeta");
    if (text) text.textContent = variant.text;
    if (meta) meta.textContent = `${variant.label} · ${(variant.durationMs / 1000).toFixed(2)} 秒 · ${Math.round(variant.bitRate / 1000)} kbps · ${variant.voice}`;
  }
  function mount() {
    const select = document.getElementById("voiceLabSelect");
    if (!select || select.dataset.ready) return;
    select.dataset.ready = "1";
    for (const item of data.samples) {
      const option = document.createElement("option");
      option.value = item.id;
      option.textContent = item.title;
      select.append(option);
    }
    const versions = data.samples[0].variants;
    const actions = document.querySelector(".voice-lab-actions");
    const chain = document.querySelector(".voice-lab-chain");
    for (const [index, variant] of versions.entries()) {
      const button = document.createElement("button");
      button.dataset.voiceVariant = String(index);
      button.textContent = variant.label;
      button.setAttribute("aria-pressed", "false");
      actions.append(button);
      const chainButton = document.createElement("button");
      chainButton.dataset.voiceChain = String(index);
      chainButton.textContent = variant.label;
      chainButton.setAttribute("aria-pressed", "false");
      chain.append(chainButton);
    }
    select.addEventListener("change", () => {
      stop();
      describe(sample(), sample().variants[1]);
    });
    describe(data.samples[0], data.samples[0].variants[1]);
  }
  async function playUnits(units, label, button, sampleId = "goal-chain") {
    stop();
    const mine = ++ticket;
    activeButton = button;
    button?.classList.add("audible");
    button?.setAttribute("aria-pressed", "true");
    const state = globalThis.StrikerVoiceLabState = {
      label,
      sampleId,
      decision: "loading",
      segments: units.length,
      completed: 0,
      requestedAt: performance.now(),
    };
    const meta = document.getElementById("voiceLabMeta");
    if (meta) meta.textContent = `${label} · 正在准备音频`;
    try {
      const ctx = audioContext();
      await ctx.resume();
      const buffers = await Promise.all(units.map(unit => decode(unit.audio)));
      if (mine !== ticket) return;
      await new Promise((resolve, reject) => {
        cancelCurrent = reject;
        current = [];
        let start = ctx.currentTime + 0.025;
        state.startedAt = performance.now();
        state.decision = "playing";
        state.audioStart = start;
        for (const [index, buffer] of buffers.entries()) {
          const source = ctx.createBufferSource();
          source.buffer = buffer;
          source.connect(ctx.destination);
          source.onended = () => {
            if (mine !== ticket) return;
            state.completed = Math.max(state.completed, index + 1);
            if (index === units.length - 1) {
              cancelCurrent = null;
              current = [];
              state.decision = "ended";
              state.endedAt = performance.now();
              state.audioEnd = ctx.currentTime;
              if (meta) meta.textContent = `${label} · 播放完成 · ${units.length} 个语义片段`;
              activeButton?.classList.remove("audible");
              activeButton?.setAttribute("aria-pressed", "false");
              activeButton = null;
              resolve();
            } else if (meta) {
              meta.textContent = `${label} · ${index + 2}/${units.length} · ${units[index + 1].text}`;
            }
          };
          current.push(source);
          source.start(start);
          start += buffer.duration + (units[index].gapAfter || 0) / 1000;
        }
        if (meta) meta.textContent = `${label} · 1/${units.length} · ${units[0].text}`;
      });
    } catch (error) {
      if (mine !== ticket) return;
      if (error.message !== "interrupted") {
        console.warn("[Striker] Voice lab playback failed", error);
        state.decision = "error";
        if (meta) meta.textContent = "播放失败，请检查浏览器音频设置";
      }
      activeButton?.classList.remove("audible");
      activeButton?.setAttribute("aria-pressed", "false");
      activeButton = null;
    }
  }
  function variantUnits(item, index, gapAfter = 70) {
    const variant = item.variants[index];
    const clips = variant.audioSegments || [variant.audio];
    return clips.map((audio, clipIndex) => ({
      audio,
      text: variant.text,
      gapAfter: clipIndex === clips.length - 1 ? gapAfter : 70,
    }));
  }
  function playChain(index, button) {
    const units = [140, 180, 0].flatMap((gap, unitIndex) => {
      const item = byId(["goal-result", "goal-scorer", "goal-analysis"][unitIndex]);
      return variantUnits(item, index, unitIndex === 2 ? 0 : gap);
    });
    const label = byId("goal-result").variants[index].label + " · 进球连播";
    return playUnits(units, label, button);
  }
  document.addEventListener("click", event => {
    const variant = event.target.closest?.("[data-voice-variant]");
    const chain = event.target.closest?.("[data-voice-chain]");
    if (variant) {
      const item = sample();
      const index = Number(variant.dataset.voiceVariant);
      const version = item.variants[index];
      describe(item, version);
      playUnits(variantUnits(item, index, 0), version.label, variant, item.id);
    } else if (chain) {
      playChain(Number(chain.dataset.voiceChain), chain);
    } else if (event.target.closest?.(".samples button,#close,#apply")) {
      stop();
    }
  }, true);
  new MutationObserver(mount).observe(document.getElementById("content"), { childList: true, subtree: true });
  document.addEventListener("visibilitychange", () => document.hidden && stop());
  globalThis.StrikerVoiceLab = {
    stop,
    play: (id, index = 1) => {
      const item = byId(id);
      if (!item || !item.variants[index]) throw new Error("Unknown sample or voice");
      return playUnits(variantUnits(item, index, 0), item.variants[index].label, null, id);
    },
    playChain: (index = 1) => playChain(index, null),
    samples: data.samples.map(({ id, title, variants }) => ({
      id,
      title,
      versions: variants.map(({ id, label, voice, durationMs, bitRate }) => ({ id, label, voice, durationMs, bitRate })),
    })),
  };
  mount();
})();
