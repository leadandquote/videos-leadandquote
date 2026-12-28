// Logo y colores de Lead & Quote. Uso: elemento.innerHTML = MARCA.logo(230)
window.MARCA = {
  marino: '#0E2745', noche: '#0B1F3B', azulFondo: '#1D4A85', petroleo: '#1A4250',
  azul: '#3A8BE0', verde: '#5FCBA6', blanco: '#FFFFFF',
  usuario: '@_leadandquote_',
  logo: (lado) => `<svg width="${lado}" height="${lado}" viewBox="0 0 398 398" style="display:block">
    <rect x="2" y="2" width="394" height="394" rx="90" fill="#0E2745" stroke="#3E5F92" stroke-width="4"/>
    <path d="M103 96V276H195" fill="none" stroke="#3A8BE0" stroke-width="40" stroke-linecap="round" stroke-linejoin="round"/>
    <path d="M325 126A76 76 0 1 0 325 234" fill="none" stroke="#5FCBA6" stroke-width="40" stroke-linecap="round"/>
    <circle cx="325" cy="280" r="14" fill="#fff"/></svg>`,
};
