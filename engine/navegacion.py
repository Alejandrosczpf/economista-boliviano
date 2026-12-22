"""Barra de navegación de la aplicación (sesión 17). Una sola definición para todas las páginas: el Pulso
(index.html, secciones con #/...) y las páginas generadas (metodologia.html, fuentes.html, archivo.html).

En computadora es una barra a la izquierda, como en YouTube (con modo compacto de solo íconos); en el celular,
una barra inferior.
"""
from __future__ import annotations

import html

# Íconos de 24x24 (trazos), sin dependencias externas.
ICONOS = {
    "hoy": '<path d="M3 12h4l3-8 4 16 3-8h4"/>',
    "linea": '<path d="M3 12h18"/><circle cx="6" cy="12" r="2"/><circle cx="12" cy="12" r="2"/><circle cx="18" cy="12" r="2"/><path d="M6 5v3M12 16v3M18 5v3"/>',
    "episodios": '<rect x="3" y="4" width="8" height="7" rx="1.5"/><rect x="13" y="4" width="8" height="7" rx="1.5"/><rect x="3" y="13" width="8" height="7" rx="1.5"/><rect x="13" y="13" width="8" height="7" rx="1.5"/>',
    "repaso": '<path d="M20 12a8 8 0 1 1-2.3-5.6"/><path d="M20 4v5h-5"/><path d="M9 12l2 2 4-4"/>',
    "hilos": '<path d="M4 18c4-8 12-4 16-12"/><circle cx="4" cy="18" r="2"/><circle cx="20" cy="6" r="2"/><path d="M9 13l2 2M13 9l2 2"/>',
    "video": '<rect x="3" y="5" width="14" height="14" rx="2"/><path d="M17 10l4-2.5v9L17 14"/><path d="M8 9.5v5l4-2.5z"/>',
    "ajustes": '<circle cx="12" cy="12" r="3"/><path d="M12 3v2.5M12 18.5V21M3 12h2.5M18.5 12H21M5.6 5.6l1.8 1.8M16.6 16.6l1.8 1.8M5.6 18.4l1.8-1.8M16.6 7.4l1.8-1.8"/>',
    "mundo": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3.5 3 14.5 0 18M12 3c-3 3.5-3 14.5 0 18"/>',
    "juicio": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.5"/>',
    "laboratorio": '<path d="M9 3h6M10 3v6l-5 9a2 2 0 0 0 1.8 3h10.4a2 2 0 0 0 1.8-3l-5-9V3"/><path d="M7.5 14h9"/>',
    "metodologia": '<path d="M5 4h10a4 4 0 0 1 4 4v12H9a4 4 0 0 1-4-4z"/><path d="M9 8h6M9 12h6"/>',
    "fuentes": '<path d="M4 5h5v15H4zM10 5h4v15h-4z"/><path d="M15.5 6.2l3.8-1 3.2 13.6-3.8 1z"/>',
    "archivo": '<rect x="3" y="4" width="18" height="5" rx="1"/><path d="M5 9v10h14V9M10 13h4"/>',
    "rss": '<path d="M5 19a1 1 0 1 0 0-.01M5 11a8 8 0 0 1 8 8M5 4a15 15 0 0 1 15 15"/>',
    "menu": '<path d="M4 7h16M4 12h16M4 17h16"/>',
    "instalar": '<rect x="6" y="2.5" width="12" height="19" rx="2.5"/><path d="M12 7v7M9 11l3 3 3-3M10 18.5h4"/>',
}

# Aplicación instalable: la misma cabecera en todas las páginas (archivo de instalación, color e ícono de iPhone).
CABEZA_APP = ('<link rel="manifest" href="manifest.webmanifest">'
              '<meta name="theme-color" content="#2a78d6">'
              '<link rel="apple-touch-icon" href="iconos/apple-touch-icon.png">'
              '<meta name="mobile-web-app-capable" content="yes">'
              '<meta name="apple-mobile-web-app-capable" content="yes">'
              '<meta name="apple-mobile-web-app-title" content="Economista">')

# (clave, etiqueta, destino en index.html, grupo). Las secciones con "sesion" muestran qué traerán y cuándo.
PRINCIPALES = [
    ("hoy", "Hoy", "#/hoy", None),
    ("linea", "Línea de tiempo", "#/linea", 20),
    ("episodios", "Episodios", "#/episodios", None),
    ("repaso", "Repasar", "#/repaso", None),
    ("hilos", "Lo que arrastramos", "#/hilos", None),
    ("video", "Para video", "#/video", None),
    ("mundo", "Bolivia y el mundo", "#/mundo", None),
    ("juicio", "Ficha de juicio", "#/juicio", None),
    ("laboratorio", "Laboratorio", "#/laboratorio", None),
]
SECUNDARIAS = [
    ("metodologia", "Cómo se calcula", "metodologia.html"),
    ("fuentes", "Biblioteca de fuentes", "fuentes.html"),
    ("archivo", "Archivo", "archivo.html"),
    ("ajustes", "Ajustes", "#/ajustes"),
    ("rss", "Informes por RSS", "informes.xml"),
]


def _icono(clave: str) -> str:
    return (f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONOS[clave]}</svg>')


def barra(activo: str = "hoy", en_index: bool = True) -> str:
    """HTML de la barra. 'en_index': los enlaces a secciones son '#/...'; en otras páginas, 'index.html#/...'."""
    pre = "" if en_index else "index.html"
    enlaces = []
    for clave, etiqueta, destino, _ in PRINCIPALES:
        actual = ' aria-current="page"' if clave == activo else ""
        enlaces.append(f'<a href="{pre}{destino}" data-vista="{clave}"{actual}>{_icono(clave)}<span>{html.escape(etiqueta)}</span></a>')
    secundarios = []
    for clave, etiqueta, destino in SECUNDARIAS:
        actual = ' aria-current="page"' if clave == activo else ""
        # las secciones de la aplicación (#/...) llevan data-vista, como las principales, para marcarse al navegar
        vista = f' data-vista="{clave}"' if destino.startswith("#") else ""
        href = (pre + destino) if destino.startswith("#") else destino
        secundarios.append(f'<a href="{href}" class="secundario"{vista}{actual}>{_icono(clave)}<span>{html.escape(etiqueta)}</span></a>')
    return f"""<nav class="lateral" aria-label="Secciones">
  <div class="marca"><button type="button" class="compactar" aria-label="Mostrar u ocultar los nombres de las secciones" title="Compactar la barra">{_icono('menu')}</button><span>Economista<br>Boliviano</span></div>
  {''.join(enlaces)}
  <button type="button" class="instalar" id="instalar-app" hidden>{_icono('instalar')}<span>Instalar app</span></button>
  <hr>
  {''.join(secundarios)}
</nav>"""


ESTILOS = """
.app{display:grid;grid-template-columns:236px minmax(0,1fr);min-height:100vh}
main:focus{outline:none}
.app.compacta{grid-template-columns:76px minmax(0,1fr)}
.lateral{position:sticky;top:0;height:100vh;overflow-y:auto;border-right:1px solid var(--line);background:var(--surface-1);padding:12px 10px;display:flex;flex-direction:column;gap:2px}
.lateral .marca{display:flex;align-items:center;gap:10px;padding:4px 6px 12px;font-weight:650;font-size:13px;line-height:1.15;letter-spacing:.02em}
.lateral .compactar{background:none;border:0;color:var(--text-primary);cursor:pointer;padding:8px;border-radius:50%;display:flex}
.lateral .compactar:hover{background:var(--surface-2)}
.lateral a{display:flex;align-items:center;gap:16px;padding:9px 12px;border-radius:10px;color:var(--text-primary);text-decoration:none;font-size:14px}
.lateral a:hover,.lateral .instalar:hover{background:var(--surface-2)}
.lateral .instalar{display:flex;align-items:center;gap:16px;padding:9px 12px;border-radius:10px;border:1px dashed var(--accent);background:none;color:var(--accent);font:inherit;font-size:14px;font-weight:600;cursor:pointer;margin-top:6px;text-align:left}
.lateral .instalar[hidden]{display:none}
.instalar-ayuda{position:fixed;z-index:80;left:50%;bottom:84px;transform:translateX(-50%);width:min(380px,calc(100vw - 24px));background:var(--surface-1);border:1px solid var(--line);border-radius:12px;padding:14px 16px;box-shadow:0 10px 28px rgba(0,0,0,.2);font-size:14px;line-height:1.5;color:var(--text-primary)}
.instalar-ayuda b{display:block;font-size:15px;margin-bottom:4px}
.instalar-ayuda button{margin-top:8px;font:inherit;font-weight:600;border:1px solid var(--line);background:var(--surface-2);color:var(--text-primary);border-radius:999px;padding:5px 14px;cursor:pointer}
.lateral a[aria-current="page"]{background:var(--surface-2);font-weight:650}
.lateral a:focus-visible,.lateral button:focus-visible{outline:2px solid var(--accent);outline-offset:1px}
.lateral svg{width:22px;height:22px;flex:none}
.lateral hr{border:0;border-top:1px solid var(--line);margin:10px 4px;width:calc(100% - 8px)}
.lateral .secundario{color:var(--text-secondary);font-size:13px}
.app.compacta .lateral a,.app.compacta .lateral .instalar{flex-direction:column;gap:4px;font-size:10px;padding:10px 4px;text-align:center}
.app.compacta .lateral .marca span,.app.compacta .lateral hr{display:none}
.app.compacta .lateral .secundario span{display:none}
@media (max-width:820px){
  .app,.app.compacta{grid-template-columns:minmax(0,1fr)}
  .lateral{position:fixed;top:auto;bottom:0;left:0;right:0;height:auto;z-index:40;border-right:0;border-top:1px solid var(--line);flex-direction:row;overflow-x:auto;padding:4px 6px;gap:0}
  .lateral .marca,.lateral hr,.lateral .secundario{display:none}
  .lateral a,.app.compacta .lateral a,.lateral .instalar{flex-direction:column;gap:2px;font-size:10.5px;padding:6px 6px;min-width:70px;text-align:center;flex:1;margin-top:0}
  body{padding-bottom:66px}
}
"""

SCRIPT_COMPACTAR = """<script>
(function(){
  const app = document.querySelector('.app'), b = document.querySelector('.lateral .compactar');
  if (!app || !b) return;
  if (localStorage.getItem('barraCompacta') === '1') app.classList.add('compacta');
  b.addEventListener('click', () => {
    app.classList.toggle('compacta');
    localStorage.setItem('barraCompacta', app.classList.contains('compacta') ? '1' : '0');
  });
})();
// Aplicación instalable: modo sin internet (sw.js) y botón "Instalar app".
// Chrome y Edge (Android y computadora) avisan que se puede instalar; en iPhone se explica cómo hacerlo desde Safari.
(function(){
  if ('serviceWorker' in navigator && (location.protocol === 'https:' || ['localhost', '127.0.0.1'].includes(location.hostname)))
    addEventListener('load', () => navigator.serviceWorker.register('sw.js').catch(() => {}));
  const btn = document.getElementById('instalar-app');
  if (!btn) return;
  const instalada = () => matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;
  const ios = /iphone|ipad|ipod/i.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
  let aviso = null;
  window.ebInstalar = {estado: () => instalada() ? 'instalada' : aviso ? 'lista' : ios ? 'ios' : 'manual',
                       abrir: () => btn.click()};
  addEventListener('beforeinstallprompt', ev => { ev.preventDefault(); aviso = ev; if (!instalada()) btn.hidden = false; });
  addEventListener('appinstalled', () => { aviso = null; btn.hidden = true; });
  if (ios && !instalada()) btn.hidden = false;
  function ayuda(){
    let a = document.getElementById('instalar-ayuda');
    if (!a) {
      a = document.createElement('div'); a.id = 'instalar-ayuda'; a.className = 'instalar-ayuda'; a.setAttribute('role', 'dialog');
      a.innerHTML = ios
        ? '<b>Instalar en el iPhone o iPad</b>1. Abra esta página en <b style="display:inline;font-size:inherit">Safari</b>.<br>2. Toque el botón Compartir (el cuadrado con la flecha hacia arriba).<br>3. Elija «Agregar a inicio».<br><button type="button">Entendido</button>'
        : '<b>Instalar la aplicación</b>En Chrome o Edge, abra el menú (⋮ o …) y elija «Instalar aplicación» o «Agregar a la pantalla de inicio».<br><button type="button">Entendido</button>';
      a.querySelector('button').addEventListener('click', () => { a.hidden = true; });
      document.body.appendChild(a);
    }
    a.hidden = false; a.querySelector('button').focus();
  }
  btn.addEventListener('click', async () => {
    if (aviso) { aviso.prompt(); try { await aviso.userChoice; } catch (e) {} aviso = null; btn.hidden = true; }
    else ayuda();
  });
  window.ebInstalar.ayuda = ayuda;
})();
</script>"""
