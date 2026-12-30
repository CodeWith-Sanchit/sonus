(() => {
  const origFetch = window.fetch.bind(window);
  const KEY_STORAGE = 'sonus_api_key';

  function isSameOrigin(url) {
    if (typeof url !== 'string') return false;
    if (url.startsWith('/')) return true;
    try {
      return new URL(url, window.location.origin).origin === window.location.origin;
    } catch {
      return false;
    }
  }

  window.fetch = async (input, init = {}) => {
    const url = typeof input === 'string' ? input : (input && input.url) || '';
    if (!isSameOrigin(url)) return origFetch(input, init);

    const headers = new Headers(init.headers || {});
    const saved = localStorage.getItem(KEY_STORAGE);
    if (saved && !headers.has('Authorization')) {
      headers.set('Authorization', `Bearer ${saved}`);
    }
    const resp = await origFetch(input, { ...init, headers });
    if (resp.status === 401 && !window.__sonusPromptingKey) {
      window.__sonusPromptingKey = true;
      const entered = window.prompt('This Sonus server requires an API key (SONUS_API_KEY):');
      window.__sonusPromptingKey = false;
      if (entered) {
        localStorage.setItem(KEY_STORAGE, entered.trim());
        headers.set('Authorization', `Bearer ${entered.trim()}`);
        return origFetch(input, { ...init, headers });
      }
    }
    return resp;
  };
})();

const { createApp } = Vue;

const app = createApp({
  mounted() {
    this.loadFast();
    this.loadOutputs();
  },
  methods: {
    async loadFast() {
      try {
        const [modelData, voiceData, sttData, sfxData] = await Promise.all([
          fetch('/v1/models?extras=true').then(r => r.json()),
          fetch('/v1/voices').then(r => r.json()),
          fetch('/v1/stt/models').then(r => r.json()).catch(() => ({ data: [] })),
          fetch('/v1/sfx').then(r => r.json()).catch(() => ({ data: [] })),
        ]);
        this.$store.models = modelData.data || (Array.isArray(modelData) ? modelData : []);
        applyVoiceData(this.$store, voiceData.data || []);
        this.$store.e2eModels = sttData.data || [];
        this.$store.sfxDetails = sfxData.data || [];
        this.$store.sfx = (sfxData.data || []).map(s => s.name);
        const avail = (this.$store.e2eModels || []).filter(m => m.available);
        const mlxModel = avail.find(m => m.mlx_required);
        if (mlxModel) {
          this.$store.e2eModel = mlxModel.id;
        } else if (avail.length) {
          this.$store.e2eModel = avail[0].id;
        }
      } catch {
        console.warn('Sonus: failed to load models/voices');
      }
    },
    async loadOutputs() {
      this.$store.outputsLoading = true;
      try {
        const outData = await fetch('/outputs/detail').then(r => r.json());
        this.$store.outputs = outData;
      } catch {
        console.warn('Sonus: failed to load outputs');
      } finally {
        this.$store.outputsLoading = false;
      }
    },
  },
});

app.config.globalProperties.$store = store;

Object.entries(window.__comps || {}).forEach(([name, def]) => {
  app.component(name, def);
});

app.mount('#app');
