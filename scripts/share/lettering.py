"""Hand-drawn headline lettering, modeled on the owner's own "Chicken" lettering.

Every letter below is drawn by hand as marker strokes, the same way the site's doodles are drawn:
fat crayon stems with blunt round ends, plus short stubby "twigs" sprouting off at angles
(fishbone ticks across stems, little forks at tops and feet), and letters leaning at slightly
different angles on a bouncy baseline. Nothing here is generated: the coordinates are drawn
by hand on a 100-unit cap height. This file only places the letters and writes the SVG.

    python3 scripts/share/lettering.py   ->  docs/img/headline.svg
"""
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / 'docs' / 'img' / 'headline.svg'

# Each letter: (width, main strokes, twigs). Strokes are SVG path data in letter units (cap height 100).
L = {
 'N': (64, ['M8 100 L11 2', 'M12 6 L57 96', 'M60 100 L62 0'],
            ['M10 8 L-5 -6', 'M34 48 L49 36', 'M62 30 L78 24', 'M60 98 L73 106', 'M11 70 L-4 74']),
 'I': (36, ['M20 0 L22 100'],
            ['M5 16 L36 12', 'M7 50 L35 56', 'M4 86 L39 80', 'M20 0 L27 -13']),
 'K': (62, ['M10 0 L8 100', 'M10 58 L55 4', 'M23 46 L60 100'],
            ['M55 4 L68 -7', 'M35 31 L28 15', 'M9 27 L-8 21', 'M45 77 L61 69', 'M8 100 L-5 107']),
 'A': (64, ['M1 100 L30 1 L62 100', 'M3 64 L63 58'],
            ['M30 1 L25 -14', 'M30 1 L43 -10', 'M1 100 L-12 105', 'M62 100 L75 106', 'M47 46 L62 40']),
 'M': (68, ['M0 100 L4 0 L34 58 L64 0 L66 100'],
            ['M4 0 L-10 -9', 'M64 0 L78 -11', 'M34 58 L34 75', 'M66 70 L82 65', 'M2 66 L-13 64']),
 'U': (64, ['M0 0 L2 64 Q4 100 32 100 Q61 100 62 64 L62 0'],
            ['M0 30 L-14 24', 'M62 40 L78 35', 'M30 100 L27 115', 'M0 0 L-8 -12', 'M62 0 L72 -11']),
 'H': (62, ['M0 0 L4 100', 'M58 0 L56 100', 'M-6 53 L66 46'],
            ['M0 0 L-9 -12', 'M58 0 L70 -10', 'M4 100 L-9 107', 'M56 100 L70 105', 'M30 50 L33 33']),
 'L': (58, ['M6 0 L2 100 L56 96'],
            ['M6 0 L-6 -11', 'M56 96 L66 83', 'M4 40 L-12 35', 'M30 98 L32 113', 'M4 72 L-11 75']),
 'P': (60, ['M4 100 L6 0', 'M6 4 Q60 -6 58 28 Q56 56 8 53'],
            ['M6 0 L-8 -8', 'M58 28 L74 23', 'M4 100 L-8 108', 'M32 54 L37 70', 'M5 78 L-10 80']),
 'R': (62, ['M4 100 L6 0', 'M6 4 Q60 -6 58 27 Q56 54 8 52', 'M26 52 L60 100'],
            ['M6 0 L-8 -8', 'M58 27 L74 22', 'M60 100 L74 104', 'M4 100 L-8 108', 'M44 76 L58 66']),
 'E': (60, ['M6 0 L4 100', 'M6 2 L56 0', 'M4 50 L46 48', 'M4 98 L58 100'],
            ['M-12 26 L6 28', 'M-10 74 L5 72', 'M56 0 L66 -11', 'M58 100 L70 108', 'M46 48 L55 37']),
 '-': (38, ['M0 54 L36 49'],
            ['M8 40 L12 64', 'M26 37 L29 61']),
 'Y': (74, ['M0 0 L32 52', 'M64 0 L32 52', 'M32 52 L30 100'],
            ['M0 0 L-12 -6', 'M64 0 L76 -8', 'M30 82 L14 88', 'M31 67 L47 62', 'M30 100 L22 112']),
 'O': (78, ['M38 0 C80 0 80 100 38 100 C-4 100 -4 0 38 0'],
            ['M2 32 L-14 26', 'M76 62 L91 59', 'M40 0 L44 -14', 'M32 100 L28 115', 'M70 18 L82 8']),
 'F': (58, ['M6 0 L2 100', 'M6 2 L58 -2', 'M4 48 L44 46'],
            ['M58 -2 L66 -14', 'M44 46 L52 35', 'M2 100 L-10 108', 'M4 74 L-12 72', 'M-10 22 L6 24']),
 'W': (78, ['M0 0 L18 100 L38 40 L58 100 L76 0'],
            ['M0 0 L-10 -12', 'M76 0 L88 -10', 'M38 40 L38 22', 'M18 100 L8 112', 'M58 100 L70 110']),
 'D': (68, ['M6 0 L4 100', 'M6 2 Q70 0 66 50 Q64 100 4 98'],
            ['M6 0 L-8 -8', 'M66 50 L82 47', 'M4 100 L-8 108', 'M40 4 L46 -10', 'M-11 50 L5 52']),
 '.': (26, ['M6 90 L12 95'], []),
 'C': (62, ['M58 14 Q40 -4 18 8 Q-6 26 2 60 Q10 100 40 98 Q56 96 62 84'],
            ['M-14 30 L4 32', 'M-12 66 L4 63', 'M44 2 L52 -10', 'M62 84 L72 73', 'M30 99 L28 113']),
 'G': (66, ['M58 14 Q40 -4 18 8 Q-6 26 2 60 Q10 100 40 98 Q60 96 64 80 L64 56 L40 56'],
            ['M-14 30 L4 32', 'M-12 66 L4 63', 'M44 2 L52 -10', 'M64 80 L78 78', 'M40 56 L36 42']),
 'S': (60, ['M56 12 Q36 -4 14 8 Q-2 24 22 46 Q60 62 54 84 Q44 104 6 92'],
            ['M56 12 L66 2', 'M6 92 L-6 100', 'M30 50 L36 36', 'M-8 22 L8 24', 'M58 72 L72 70']),
 'T': (64, ['M-4 4 L64 -2', 'M30 0 L28 100'],
            ['M30 0 L32 -14', 'M64 -2 L72 -12', 'M29 46 L45 42', 'M29 76 L44 72', 'M28 100 L18 110']),
}
DOTS_U = ['M10 -34 L16 -28', 'M44 -34 L50 -28']   # umlaut, drawn as two fat blobs
LEAN = [-4, 3, -2, 5, -3, 2, -5, 4, -1, 3, -4, 2, 5, -3, 1, -2]   # hand-picked tilt per letter (degrees)
BOB = [0, -5, 3, -2, 4, -4, 1, 3, -3, 2, -1, 4, -4, 2, 0, -2]      # hand-picked baseline bounce
STEM, TWIG, GAP, SPACE = 28, 18, 36, 46
TWIG_REACH = 1.45   # twigs reach farther out than drawn, like the branchy strokes in the art


def reach(d):
    out = []
    for seg in d:
        a, b = seg[1:].split(' L')
        x0, y0 = map(float, a.split()); x1, y1 = map(float, b.split())
        out.append(f'M{x0:g} {y0:g} L{x0 + (x1 - x0) * TWIG_REACH:.0f} {y0 + (y1 - y0) * TWIG_REACH:.0f}')
    return out


def row(text, y0):
    parts, x, i = [], 0.0, 0
    for ch in text:
        if ch == ' ':
            x += SPACE; continue
        key = 'U' if ch == 'Ü' else ch
        w, stems, twigs = L[key]
        if ch == 'Ü':
            stems = stems + DOTS_U
        ang, dy = LEAN[i % len(LEAN)], BOB[i % len(BOB)]
        d_stem = ' '.join(stems)
        d_twig = ' '.join(reach(twigs))
        dot = ch == '.'
        parts.append(
            f'<g transform="translate({x:.0f} {y0 + dy}) rotate({ang} {w/2:.0f} 50)">'
            f'<path d="{d_stem}" stroke-width="{30 if dot else STEM}"/>'
            + (f'<path d="{d_twig}" stroke-width="{TWIG}"/>' if d_twig else '') + '</g>')
        x += w + GAP
        i += 1
    return ''.join(parts), x - GAP


def smear_path(w):
    """A hand-drawn paint smear behind a line, with two drips, sized to the line width."""
    return (f'M-18 18 C{w*.08:.0f} -14 {w*.2:.0f} 4 {w*.32:.0f} -8 C{w*.46:.0f} -18 {w*.6:.0f} 8 {w*.75:.0f} -6 C{w*.86:.0f} -14 {w+10:.0f} 0 {w+26:.0f} 22 '
            f'C{w+40:.0f} 60 {w+8:.0f} 96 {w+30:.0f} 126 C{w-20:.0f} 140 {w-60:.0f} 118 {w-110:.0f} 132 L{w-118:.0f} 168 C{w-126:.0f} 178 {w-140:.0f} 176 {w-142:.0f} 160 '
            f'L{w-150:.0f} 130 C{w*.75:.0f} 140 {w*.56:.0f} 118 {w*.4:.0f} 134 L{w*.4-8:.0f} 172 C{w*.4-12:.0f} 184 {w*.4-26:.0f} 184 {w*.4-28:.0f} 170 L{w*.4-34:.0f} 132 '
            f'C{w*.24:.0f} 140 {w*.1:.0f} 122 -10 134 C-30 100 -8 60 -18 18Z')


FILTER = ('<filter id="crayon" x="-4%" y="-6%" width="108%" height="112%">'
          '<feTurbulence type="fractalNoise" baseFrequency="0.55" numOctaves="2" seed="8" result="fuzz"/>'
          '<feDisplacementMap in="SourceGraphic" in2="fuzz" scale="7" xChannelSelector="R" yChannelSelector="G" result="f1"/>'
          '<feTurbulence type="fractalNoise" baseFrequency="0.025" numOctaves="2" seed="4" result="warp"/>'
          '<feDisplacementMap in="f1" in2="warp" scale="5" xChannelSelector="R" yChannelSelector="G" result="wob"/>'
          '<feTurbulence type="fractalNoise" baseFrequency="1.1" numOctaves="1" seed="2" result="grain"/>'
          '<feColorMatrix in="grain" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  -0.55 0 0 0 1.12" result="mask"/>'
          '<feComposite in="wob" in2="mask" operator="in" result="speckled"/>'
          '<feMerge><feMergeNode in="wob"/><feMergeNode in="speckled"/></feMerge></filter>')


def make(name, lines, title, ink='#0a0807'):
    """lines: list of (text, smear_color or None). Writes docs/img/<name>.svg."""
    rows = [(row(spec[0], 0), spec[1]) for spec in lines]
    inks = [spec[2] if len(spec) > 2 else ink for spec in lines]
    pad, gapy = 46, 178
    W = int(max(w for (_, w), _ in rows) + pad * 2)
    body = ''
    for k, ((svg, w), smear) in enumerate(rows):
        y = pad + 14 + gapy * k
        sm = f'<path fill="{smear}" stroke="none" d="{smear_path(w)}"/>' if smear else ''
        tilt = f' rotate(-2 {w/2:.0f} 50)' if smear else ''
        body += f'<g stroke="{inks[k]}" transform="translate({pad} {y}){tilt}">{sm}{svg}</g>'
    H = int(pad * 2 + 14 + gapy * (len(rows) - 1) + 120)
    out = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">'
           f'<title>{title}</title><defs>{FILTER}</defs>'
           f'<g filter="url(#crayon)" fill="none" stroke="{ink}" stroke-linecap="round" stroke-linejoin="round">{body}</g></svg>')
    path = OUT.parent / f'{name}.svg'
    path.write_text(out)
    print(f'Wrote {path.name} ({W}x{H})')


def build():
    make('headline', [('NIKA MÜHL', None), ('PRE-PLAYOFF', '#e8231a'), ('WRAPPED.', None)], 'Nika Mühl Pre-Playoff Wrapped')
    make('h-receipts', [('THE REGULAR SEASON', None), ('RECEIPTS.', None)], 'The Regular Season Receipts')
    make('h-game', [('SMACK THE', None), ('GROUP CHAT.', None)], 'Smack the group chat')
    make('h-damage', [('CHECK YOUR', None, '#fbf3dc'), ('OWN DAMAGE.', None, '#e8231a')], 'Check your own damage.')
    make('h-closing', [('TRASH TALK.', None), ('FACT CHECKED.', None)], 'Trash talk. Fact checked.')


if __name__ == '__main__':
    build()
