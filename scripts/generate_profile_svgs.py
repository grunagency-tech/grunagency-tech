#!/usr/bin/env python3
"""
Genera los SVGs animados (SMIL) y vectoriales para el perfil de GitHub de grunagency-tech:
  - assets/dark.svg & assets/light.svg (Doble terminal: ./logo.sh con animación ASCII + neofetch en cascada)
  - assets/footer-dark.svg & assets/footer-light.svg (Banner gigante GRÜN AGENCY con <rect> vectoriales puros)
  - assets/pills/{website,email,linkedin}.svg
"""

from pathlib import Path
import html
import xml.etree.ElementTree as ET
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
PILLS = ASSETS / "pills"
LOGO_SRC = ROOT / "scripts" / "logo-source.png"

# Rampa 100% ASCII estándar (sin bloques Unicode -> cero fallos de fuente)
ASCII_RAMP = " .,:;irsXA253hMHGS#9B&@"


def image_to_ascii_lines(img_path: Path, cols: int = 74, rows: int = 42) -> list[str]:
    """Convierte el isotipo cuadrado ün en ASCII de alta densidad con brillo suave estilo consola."""
    raw = Image.open(img_path).convert("RGBA")

    # Crear lienzo cuadrado con margen cómodo para que el isotipo respire en la terminal
    canvas_w, canvas_h = 420, 360
    base = Image.new("L", (canvas_w, canvas_h), 18)  # fondo sutil para textura terminal

    # Escalar logo manteniendo proporción
    max_w, max_h = 310, 260
    raw.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)
    ox = (canvas_w - raw.width) // 2
    oy = (canvas_h - raw.height) // 2

    # Extraer máscara alfa como brillo del trazo y engrosar ligeramente para que destaque en ASCII
    alpha = raw.getchannel("A")
    glow_layer = Image.new("L", (canvas_w, canvas_h), 0)
    glow_layer.paste(alpha, (ox, oy))

    # Halo suave + trazo reforzado para máximo contraste sobre la textura terminal
    soft_glow = glow_layer.filter(ImageFilter.GaussianBlur(radius=10))
    bold_stroke = glow_layer.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(radius=0.8))

    composed = Image.new("L", (canvas_w, canvas_h), 0)
    gp = soft_glow.load()
    cp = bold_stroke.load()
    out = composed.load()
    for y in range(canvas_h):
        for x in range(canvas_w):
            dx = (x - canvas_w / 2) / (canvas_w / 2)
            dy = (y - canvas_h / 2) / (canvas_h / 2)
            vignette = max(0, int(18 * (1 - 0.55 * (dx * dx + dy * dy))))
            val = min(255, vignette + int(gp[x, y] * 0.32) + int(cp[x, y] * 1.15))
            out[x, y] = val

    resized = composed.resize((cols, rows), Image.Resampling.BILINEAR)
    px = resized.load()

    lines = []
    n = len(ASCII_RAMP) - 1
    for y in range(rows):
        chars = []
        for x in range(cols):
            idx = int((px[x, y] / 255.0) * n)
            chars.append(ASCII_RAMP[idx])
        lines.append("".join(chars))
    return lines


def build_hero_svg(ascii_lines: list[str], mode: str) -> str:
    dark = mode == "dark"
    canvas_bg = "#0d1117" if dark else "#ffffff"
    bg_top = "#050b09" if dark else "#f4fdf8"
    bg_bot = "#0d1117" if dark else "#ffffff"
    border = "#10b981" if dark else "#059669"
    border_op = "0.75" if dark else "0.65"
    bar_bg = "#091512" if dark else "#ecfdf5"
    title_col = "#6ee7b7" if dark else "#065f46"
    ascii_col = "#10b981" if dark else "#007220"
    cursor_col = "#34d399" if dark else "#10b981"
    key_col = "#34d399" if dark else "#059669"
    val_col = "#e6edf3" if dark else "#1f2937"
    muted_col = "#8b949e" if dark else "#4b5563"
    accent_col = "#10b981" if dark else "#007220"
    link_col = "#6ee7b7" if dark else "#047857"
    div_col = "#065f46" if dark else "#a7f3d0"

    # Generar filas ASCII con animación SMIL línea por línea
    rows = len(ascii_lines)
    x0 = 18.0
    width = 324.0
    y_start = 46.0
    row_h = 6.2
    dur = 0.062  # ~2.6s escaneo total

    ascii_svg_parts = []
    for i, line in enumerate(ascii_lines):
        begin = i * dur
        end = begin + dur
        y_rect = y_start + i * row_h - 4.8
        y_text = y_start + i * row_h
        cid = f"scan-{mode}-{i}"
        esc = html.escape(line)
        ascii_svg_parts.append(
            f'<clipPath id="{cid}"><rect x="{x0}" y="{y_rect:.1f}" height="{row_h + 0.6:.1f}" width="0">'
            f'<animate attributeName="width" from="0" to="{width:.1f}" begin="{begin:.3f}s" dur="{dur:.3f}s" fill="freeze"/>'
            f"</rect></clipPath>"
            f'<g clip-path="url(#{cid})">'
            f'<text xml:space="preserve" x="{x0}" y="{y_text:.1f}" fill="{ascii_col}" '
            f'font-size="5.6" textLength="{width:.1f}" lengthAdjust="spacing">{esc}</text></g>'
            f'<rect y="{y_rect + 1.0:.1f}" width="5" height="3.8" fill="{cursor_col}" opacity="0">'
            f'<animate attributeName="x" from="{x0}" to="{x0 + width:.1f}" begin="{begin:.3f}s" dur="{dur:.3f}s" fill="freeze"/>'
            f'<set attributeName="opacity" to="0.9" begin="{begin:.3f}s"/>'
            f'<set attributeName="opacity" to="0" begin="{end:.3f}s"/></rect>'
        )

    prompt_begin = rows * dur + 0.1
    ascii_block = "\n    ".join(ascii_svg_parts)

    # Panel derecho: neofetch animado en cascada
    info_rows = [
        ("header", "grun", "agency-tech", 0.12),
        ("kv", "Now", "Applied AI & Software Engineering", 0.22),
        ("kv", "Role", "B2B Consultancy · Production Systems", 0.30),
        ("kv", "Loc", "México", 0.38),
        ("link", "Site", "www.grunagency.com", 0.46),
        ("sep", "Stack", "", 0.56),
        ("kv", "Agents", "n8n, Retell AI, LLMs, RAG", 0.64),
        ("kv", "Web", "Next.js, Astro, TypeScript, Python", 0.72),
        ("kv", "Infra", "Oracle Cloud, Supabase, Cloudflare", 0.80),
        ("quote", "", '"Vendemos el trabajo hecho, no la herramienta."', 0.90),
    ]

    info_parts = []
    y_cursor = 64.0
    for kind, k, v, delay in info_rows:
        anim = (
            f'<animate attributeName="opacity" from="0" to="1" begin="{delay:.2f}s" dur="0.38s" fill="freeze"/>'
            f'<animateTransform attributeName="transform" type="translate" from="0 6" to="0 0" '
            f'begin="{delay:.2f}s" dur="0.38s" fill="freeze" calcMode="spline" keySplines="0.2 0.8 0.2 1"/>'
        )
        if kind == "header":
            info_parts.append(
                f'<g opacity="0" transform="translate(0,6)">'
                f'<text x="22" y="{y_cursor:.1f}" font-size="14.5" font-weight="800">'
                f'<tspan fill="{accent_col}">{k}</tspan><tspan fill="{muted_col}">@</tspan>'
                f'<tspan fill="{link_col}">{v}</tspan></text>'
                f'<line x1="175" y1="{y_cursor - 4:.1f}" x2="442" y2="{y_cursor - 4:.1f}" stroke="{div_col}" stroke-width="1"/>'
                f"{anim}</g>"
            )
            y_cursor += 30
        elif kind == "sep":
            info_parts.append(
                f'<g opacity="0" transform="translate(0,6)">'
                f'<text x="22" y="{y_cursor:.1f}" fill="{link_col}" font-size="12.5" font-weight="700">&#8212; {k}</text>'
                f'<line x1="88" y1="{y_cursor - 4:.1f}" x2="442" y2="{y_cursor - 4:.1f}" stroke="{div_col}" stroke-width="1"/>'
                f"{anim}</g>"
            )
            y_cursor += 26
        elif kind == "kv":
            info_parts.append(
                f'<g opacity="0" transform="translate(0,6)">'
                f'<text x="22" y="{y_cursor:.1f}" fill="{key_col}" font-size="12.5" font-weight="700">{html.escape(k)}</text>'
                f'<text x="100" y="{y_cursor:.1f}" fill="{val_col}" font-size="12.5">{html.escape(v)}</text>'
                f"{anim}</g>"
            )
            y_cursor += 24
        elif kind == "link":
            info_parts.append(
                f'<g opacity="0" transform="translate(0,6)">'
                f'<text x="22" y="{y_cursor:.1f}" fill="{key_col}" font-size="12.5" font-weight="700">{html.escape(k)}</text>'
                f'<text x="100" y="{y_cursor:.1f}" fill="{link_col}" font-size="12.5" font-weight="600">{html.escape(v)}</text>'
                f"{anim}</g>"
            )
            y_cursor += 30
        elif kind == "quote":
            y_cursor += 6
            info_parts.append(
                f'<g opacity="0" transform="translate(0,6)">'
                f'<text x="22" y="{y_cursor:.1f}" fill="{muted_col}" font-size="11.5" font-style="italic">{html.escape(v)}</text>'
                f"{anim}</g>"
            )
            y_cursor += 22

    # Paleta de colores neofetch
    swatches = ["#064e3b", "#059669", "#10b981", "#34d399", "#6ee7b7", "#38bdf8", "#a7f3d0", "#e6edf3"]
    sw_rects = "".join(
        f'<rect x="{22 + idx * 28}" y="308" width="22" height="12" rx="2.5" fill="{c}"/>'
        for idx, c in enumerate(swatches)
    )
    info_parts.append(
        f'<g opacity="0">{sw_rects}'
        f'<animate attributeName="opacity" from="0" to="1" begin="1.05s" dur="0.4s" fill="freeze"/></g>'
    )
    info_block = "\n    ".join(info_parts)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="840" height="360" viewBox="0 0 840 360" fill="none">
  <rect width="840" height="360" rx="14" fill="{canvas_bg}"/>

  <!-- LEFT TERMINAL: ./logo.sh -->
  <svg x="10" y="10" width="360" height="340" viewBox="0 0 360 340" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace">
    <defs>
      <linearGradient id="lbg-{mode}" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="{bg_top}"/>
        <stop offset="100%" stop-color="{bg_bot}"/>
      </linearGradient>
    </defs>
    <rect x="0.75" y="0.75" width="358.5" height="338.5" rx="12" fill="url(#lbg-{mode})" stroke="{border}" stroke-opacity="{border_op}" stroke-width="1.5"/>
    <path d="M1 12.5C1 6.14873 6.14873 1 12.5 1H347.5C353.851 1 359 6.14873 359 12.5V32H1V12.5Z" fill="{bar_bg}"/>
    <line x1="1" y1="32" x2="359" y2="32" stroke="{border}" stroke-opacity="0.45"/>
    <circle cx="19" cy="16.5" r="5" fill="#ff5f56"/>
    <circle cx="35" cy="16.5" r="5" fill="#ffbd2e"/>
    <circle cx="51" cy="16.5" r="5" fill="#27c93f"/>
    <text x="192" y="20.5" fill="{title_col}" font-size="11.5" font-weight="600" text-anchor="middle">grun@agency: ~$ ./logo.sh</text>

    {ascii_block}

    <g opacity="0">
      <line x1="16" y1="308" x2="344" y2="308" stroke="{div_col}" stroke-width="0.8"/>
      <text x="18" y="326" font-size="11.5" fill="{title_col}">grun@agency:~$ <tspan fill="{muted_col}">whoami</tspan> <tspan fill="{accent_col}" font-weight="700">GRÜN</tspan></text>
      <animate attributeName="opacity" from="0" to="1" begin="{prompt_begin:.2f}s" dur="0.35s" fill="freeze"/>
    </g>
  </svg>

  <!-- RIGHT TERMINAL: neofetch -->
  <svg x="382" y="10" width="448" height="340" viewBox="0 0 448 340" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace">
    <defs>
      <linearGradient id="rbg-{mode}" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="{bg_top}"/>
        <stop offset="100%" stop-color="{bg_bot}"/>
      </linearGradient>
    </defs>
    <rect x="0.75" y="0.75" width="446.5" height="338.5" rx="12" fill="url(#rbg-{mode})" stroke="{border}" stroke-opacity="{border_op}" stroke-width="1.5"/>
    <path d="M1 12.5C1 6.14873 6.14873 1 12.5 1H435.5C441.851 1 447 6.14873 447 12.5V32H1V12.5Z" fill="{bar_bg}"/>
    <line x1="1" y1="32" x2="447" y2="32" stroke="{border}" stroke-opacity="0.45"/>
    <circle cx="19" cy="16.5" r="5" fill="#ff5f56"/>
    <circle cx="35" cy="16.5" r="5" fill="#ffbd2e"/>
    <circle cx="51" cy="16.5" r="5" fill="#27c93f"/>
    <text x="234" y="20.5" fill="{title_col}" font-size="11.5" font-weight="600" text-anchor="middle">grun@agency: ~$ neofetch</text>

    {info_block}
  </svg>
</svg>
'''


# Fuente bitmap 5x7 limpia (con diéresis para Ü) -> renderizada con <rect> vectoriales puros
FONT_5X7 = {
    "G": [
        " 1111",
        "11   ",
        "11   ",
        "11 11",
        "11  1",
        "11  1",
        " 1111",
    ],
    "R": [
        "1111 ",
        "11  1",
        "11  1",
        "1111 ",
        "11 1 ",
        "11  1",
        "11  1",
    ],
    "Ü": [
        " 1 1 ",
        "     ",
        "11 11",
        "11 11",
        "11 11",
        "11 11",
        " 111 ",
    ],
    "N": [
        "11  1",
        "111 1",
        "11111",
        "11 11",
        "11  1",
        "11  1",
        "11  1",
    ],
    "A": [
        " 111 ",
        "11 11",
        "11 11",
        "11111",
        "11 11",
        "11 11",
        "11 11",
    ],
    "E": [
        "11111",
        "11   ",
        "11   ",
        "1111 ",
        "11   ",
        "11   ",
        "11111",
    ],
    "C": [
        " 1111",
        "11   ",
        "11   ",
        "11   ",
        "11   ",
        "11   ",
        " 1111",
    ],
    "Y": [
        "11 11",
        "11 11",
        " 111 ",
        "  1  ",
        "  1  ",
        "  1  ",
        "  1  ",
    ],
    " ": [
        "   ",
        "   ",
        "   ",
        "   ",
        "   ",
        "   ",
        "   ",
    ],
}


def build_footer_svg(text: str, mode: str) -> str:
    """Construye el banner gigante con <rect> vectoriales puros: cero fuentes, cero encimado."""
    dark = mode == "dark"
    c1, c2, c3 = ("#059669", "#34D399", "#10B981") if dark else ("#007220", "#10B981", "#007220")

    cell = 11.0
    gap = 1.6
    letter_gap = 16.0

    # Calcular ancho total
    total_w = 0.0
    for ch in text:
        cols = len(FONT_5X7[ch][0])
        total_w += cols * cell + letter_gap
    total_w -= letter_gap

    svg_w = 840.0
    svg_h = 96.0
    ox = (svg_w - total_w) / 2.0
    oy = (svg_h - 7 * cell) / 2.0

    rects = []
    cx = ox
    for ch in text:
        grid = FONT_5X7[ch]
        for r, row in enumerate(grid):
            for c, bit in enumerate(row):
                if bit == "1":
                    rx = cx + c * cell
                    ry = oy + r * cell
                    rects.append(
                        f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{cell - gap:.1f}" height="{cell - gap:.1f}" rx="1.8" fill="url(#fg-{mode})"/>'
                    )
        cx += len(grid[0]) * cell + letter_gap

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="840" height="96" viewBox="0 0 840 96" fill="none">
  <defs>
    <linearGradient id="fg-{mode}" x1="0" y1="0" x2="840" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{c1}"/>
      <stop offset="50%" stop-color="{c2}"/>
      <stop offset="100%" stop-color="{c3}"/>
    </linearGradient>
  </defs>
  <g>
    {"".join(rects)}
  </g>
</svg>
'''


def build_pills() -> dict[str, str]:
    return {
        "website.svg": '''<svg xmlns="http://www.w3.org/2000/svg" width="154" height="42" viewBox="0 0 154 42" fill="none">
  <rect x="1" y="1" width="152" height="40" rx="20" fill="#091512" stroke="#10B981" stroke-width="1.4"/>
  <circle cx="26" cy="21" r="6.5" stroke="#34D399" stroke-width="1.5"/>
  <path d="M19.5 21H32.5M26 14.5C27.9 16.6 29 18.7 29 21C29 23.3 27.9 25.4 26 27.5C24.1 25.4 23 23.3 23 21C23 18.7 24.1 16.6 26 14.5Z" stroke="#34D399" stroke-width="1.3"/>
  <text x="90" y="25.5" text-anchor="middle" fill="#ECFDF5" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="13" font-weight="700">Website</text>
</svg>''',
        "email.svg": '''<svg xmlns="http://www.w3.org/2000/svg" width="144" height="42" viewBox="0 0 144 42" fill="none">
  <rect x="1" y="1" width="142" height="40" rx="20" fill="#091512" stroke="#10B981" stroke-width="1.4"/>
  <rect x="19" y="15" width="14" height="12" rx="2" stroke="#34D399" stroke-width="1.5"/>
  <path d="M19.5 16.2L26 21.5L32.5 16.2" stroke="#34D399" stroke-width="1.5" stroke-linecap="round"/>
  <text x="84" y="25.5" text-anchor="middle" fill="#ECFDF5" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="13" font-weight="700">Email</text>
</svg>''',
        "linkedin.svg": '''<svg xmlns="http://www.w3.org/2000/svg" width="158" height="42" viewBox="0 0 158 42" fill="none">
  <rect x="1" y="1" width="156" height="40" rx="20" fill="#091512" stroke="#10B981" stroke-width="1.4"/>
  <rect x="19" y="14" width="14" height="14" rx="2.5" stroke="#34D399" stroke-width="1.5"/>
  <circle cx="22.8" cy="18" r="1.1" fill="#34D399"/>
  <path d="M22.8 20.5V25M26.2 25V20.5M26.2 22C26.2 20.8 29.4 20.6 29.4 22.3V25" stroke="#34D399" stroke-width="1.4" stroke-linecap="round"/>
  <text x="93" y="25.5" text-anchor="middle" fill="#ECFDF5" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="13" font-weight="700">LinkedIn</text>
</svg>''',
    }


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    PILLS.mkdir(parents=True, exist_ok=True)

    ascii_lines = image_to_ascii_lines(LOGO_SRC, cols=74, rows=42)
    outputs = {
        ASSETS / "dark.svg": build_hero_svg(ascii_lines, "dark"),
        ASSETS / "light.svg": build_hero_svg(ascii_lines, "light"),
        ASSETS / "footer-dark.svg": build_footer_svg("GRÜN AGENCY", "dark"),
        ASSETS / "footer-light.svg": build_footer_svg("GRÜN AGENCY", "light"),
    }
    for name, content in build_pills().items():
        outputs[PILLS / name] = content

    for path, svg in outputs.items():
        path.write_text(svg, encoding="utf-8")
        # Validar que cada SVG sea XML bien formado
        ET.fromstring(svg)
        print(f"OK {path.relative_to(ROOT)} ({len(svg)} bytes)")


if __name__ == "__main__":
    main()
