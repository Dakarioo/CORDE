"""C-01, version web : la monoplace d'`identite/`, découpée plus finement pour la décomposition au défilement.

Le script d'origine (`identite/assets/blender/c01.py`) reste la source de la forme. Il est lu, jamais modifié : ses
fonctions de construction sont reprises telles quelles, et seules les pièces nommées ci-dessous changent.

    blender -b --factory-startup --python-exit-code 1 -P web/blender/c01_web.py -- export

Repère : 1 unité = 1 m, avant vers -X, Z vertical. Représentation stylisée, sans valeur de plan technique.
"""

import json
import sys
from math import cos, pi, sin
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "identite" / "assets" / "blender" / "c01.py"
BLEND = ROOT / "web" / "blender" / "C01-web.blend"
RAW = ROOT / "web" / "blender" / "C01-web.raw.glb"
EXPORT = "export" in sys.argv

# --- Reprise du script d'origine, arrêté avant son exécution ------------------------------------------------------
text = SOURCE.read_text(encoding="utf-8")
body, marker, _ = text.rpartition("\nmain()\n")
if not marker:
    raise SystemExit("c01.py a changé de structure : l'appel à main() est introuvable")
sys.argv = [*sys.argv, "--"] if "--" not in sys.argv else sys.argv
c = {"__name__": "c01", "__file__": str(SOURCE)}
exec(compile(body, str(SOURCE), "exec"), c)

groups = c["groups"]
loft, rod, box, rings, badge = (c[name] for name in ("loft", "rod", "box", "rings", "badge"))
ang, group = c["ang"], c["group"]
paint, trim, ink, coal, dark, alloy, rim = (c[n] for n in ("body", "trim", "ink", "coal", "dark", "alloy", "rim"))


def into(name, origin=None):
    """Range les pièces suivantes dans ce groupe, créé au besoin."""
    if name in groups:
        c["g"] = groups[name]
    else:
        group(name, origin)


# --- Pièces redirigées ou remplacées pendant la construction d'origine ----------------------------------------------
FLOOR = {"Plancher", "Diffuseur", "Sabot", "Liseré", "Déflecteur"}
DROPPED = {"Baquet", "Appui", "Lèvre", "Carter", "Culasse"}  # refaites plus bas


def redirect(function):
    def call(name, *args, **options):
        if name in DROPPED:
            return None
        if name == "Monocoque":
            return cell(function, *args, **options)
        if name not in FLOOR:
            return function(name, *args, **options)
        previous = c["g"]
        into("Plancher", (0.35, 0, 0.1))
        made = function(name, *args, **options)
        c["g"] = previous
        return made

    return call


def cell(function, sections, material):
    """La coque d'origine courait jusqu'au diffuseur. Ici elle s'arrête à la cloison : le moteur et la boîte suivent."""
    made = function("Monocoque", [*[row for row in sections if row[0] < 0.3], (0.5, 0.29, 0.1, 0.57), (0.565, 0.27, 0.11, 0.555)],
                    material)
    box("Cloison", 0.572, 0, 0.325, 0.012, 0.4, 0.34, coal, 0.004)
    for y in (-0.15, 0.15):
        for z in (0.21, 0.44):
            rod((0.57, y, z), (0.6, y, z), 0.014, alloy, 8, "Goujon")
    function("Baie", [(-0.64, 0.06, 0.6, 0.652), (-0.5, 0.17, 0.58, 0.668), (-0.25, 0.215, 0.57, 0.668),
                      (0.0, 0.2, 0.57, 0.655), (0.08, 0.12, 0.57, 0.635)], dark, 0.62)
    c["tail"] = [(0.5, 0.262, 0.13, 0.5), *[row for row in sections if row[0] > 0.6]]
    return made


def current():
    return next(name for name, item in groups.items() if item == c["g"])


def arms(a, d, r, m, k=10, name="Tirant", flat=1):
    """Les bras de suspension s'arrêtaient à la surface de la coque : ils y entrent désormais."""
    here = current()
    if here == "Moteur":
        return None  # échappement et cylindres refaits
    if here.startswith("Train") and abs(abs(a[1]) - 0.125) < 1e-6:
        a = (a[0], a[1] * 0.55, a[2] - (0.05 if a[2] > 0.4 else 0))
    return rod(a, d, r, m, k, name, flat)


def lettering(text, x, y, z, rot, size, m):
    here = current()
    if here == "AileAV":
        return None  # masqué par le museau : reporté sur les dérives
    if here == "Nez":
        return drape(badge(text, -2.2, y, 0.7, (0, 0, -pi / 2), 0.135, m), "Museau")
    if here == "AileAR" and text != "01":  # lisible de face, comme la voiture est montrée
        return drape(badge(text, 2.372, y, 1.2, (0, 0, -pi / 2), 0.15, m), "DRS")
    return badge(text, x, y, z, rot, size, m)


def drape(_, target, lift=0.0012):
    """Pose un marquage sur une surface : chaque sommet descend jusqu'à elle."""
    mark = bpy.context.view_layer.objects.active
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    ground = next(item for item in bpy.data.objects if item.name.split(".")[0] == target).evaluated_get(graph)
    mesh = bmesh.new()
    mesh.from_mesh(mark.data)
    bmesh.ops.subdivide_edges(mesh, edges=[e for e in mesh.edges if e.calc_length() > 0.012], cuts=3)
    for vertex in mesh.verts:
        origin = ground.matrix_world.inverted() @ (mark.matrix_world @ vertex.co)
        hit, place, _, _ = ground.ray_cast(origin, Vector((0, 0, -1)))
        if hit:
            vertex.co = mark.matrix_world.inverted() @ (ground.matrix_world @ place + Vector((0, 0, lift)))
    mesh.to_mesh(mark.data)
    mesh.free()


c["loft"], c["box"], c["rod"], c["badge"] = redirect(loft), redirect(box), arms, lettering
c["main"]()
c["loft"], c["box"], c["rod"], c["badge"] = loft, box, rod, badge


# --- Outils ---------------------------------------------------------------------------------------------------------
def tube(name, path, radius, material, closed=False, k=10, sub=1):
    rows = []
    for j, point in enumerate(path):
        after, before = path[(j + 1) % len(path)], path[j - 1]
        if not closed:
            after, before = path[min(j + 1, len(path) - 1)], path[max(j - 1, 0)]
        way = (Vector(after) - Vector(before)).normalized()
        side = way.cross(Vector((0.02, 0.013, 1))).normalized()
        up = way.cross(side)
        rows.append([Vector(point) + radius * (cos(t) * side + sin(t) * up) for t in ang(k)])
    return rings(name, rows, material, closed, sub=sub)


def even(points, n):
    """Mêmes contours, points répartis à distance égale."""
    points = [Vector(p) for p in points]
    steps = [0.0]
    for a, b in zip(points, [*points[1:], points[0]]):
        steps.append(steps[-1] + (b - a).length)
    found = []
    for i in range(n):
        wanted = steps[-1] * i / n
        j = max(k for k in range(len(points)) if steps[k] <= wanted)
        a, b = points[j], points[(j + 1) % len(points)]
        found.append(tuple(a.lerp(b, (wanted - steps[j]) / max(1e-9, steps[j + 1] - steps[j]))))
    return found


def lathe(name, x, y, z, profile, material, k=48):
    """Révolution autour d'un axe Y : roues et freins."""
    return rings(name, [[(x + r * cos(a), y + d, z + r * sin(a)) for a in ang(k)] for r, d in profile], material, True)


# --- Dérives, admissions ----------------------------------------------------------------------------------------------
into("AileAV")
for s in (-1, 1):
    badge("CORDE", -2.37, s * 0.9875, 0.165, (pi / 2, -0.045 * -s, 0 if s < 0 else pi), 0.088, ink)

for s in (-1, 1):
    into("Ponton" + ("G" if s < 0 else "D"))
    outline = [
        (-0.446, s * 0.484 + 0.139 * c["powr"](cos(t), 0.62), 0.467 + 0.084 * c["powr"](sin(t), 0.62)) for t in ang(160)
    ]
    tube("Entourage", even(outline, 44), 0.0115, trim, closed=True, k=8, sub=0)

# --- Radiateurs : visibles quand les pontons s'écartent ---------------------------------------------------------------
for s in (-1, 1):
    into("Radiateur" + ("G" if s < 0 else "D"), (0.05, s * 0.5, 0.36))
    box("Faisceau", 0.05, s * 0.5, 0.36, 0.5, 0.2, 0.05, alloy, 0.008, 0.42)
    for j in range(13):
        u = -0.225 + 0.0375 * j
        box("Ailette", 0.05 + u * cos(0.42), s * 0.5, 0.36 + u * sin(0.42), 0.006, 0.206, 0.062, coal, 0.001, 0.42)
    for end in (-1, 1):
        rod((0.05 + end * 0.255 * cos(0.42), s * 0.39, 0.36 + end * 0.255 * sin(0.42)),
            (0.05 + end * 0.255 * cos(0.42), s * 0.61, 0.36 + end * 0.255 * sin(0.42)), 0.032, coal, 14, "Collecteur")
    tube("Durite", [(0.28, s * 0.42, 0.462), (0.4, s * 0.37, 0.47), (0.52, s * 0.27, 0.42), (0.62, s * 0.2, 0.36)],
         0.02, coal, k=10)

# --- Cockpit : ouverture, siège et volant ------------------------------------------------------------------------------
into("Cockpit")
loft("Fond", [(-0.66, 0.07, 0.585, 0.63), (-0.56, 0.185, 0.56, 0.668), (-0.3, 0.232, 0.55, 0.672),
              (-0.02, 0.222, 0.55, 0.692), (0.075, 0.15, 0.56, 0.72)], dark, 0.62)
opening = [(-0.305 + 0.402 * c["powr"](cos(t), 0.82), 0.262 * c["powr"](sin(t), 0.72),
            0.672 + 0.036 * (cos(t) + 1) / 2) for t in ang(40)]
tube("Bourrelet", opening, 0.027, coal, closed=True, k=10, sub=1)
for s in (-1, 1):
    loft("Appui latéral", [(-0.17, 0.02, 0.69, 0.735, s * 0.2), (-0.06, 0.034, 0.688, 0.782, s * 0.198),
                           (0.07, 0.034, 0.7, 0.8, s * 0.17)], coal, 0.7, 12, 1)
box("Appui", 0.088, 0, 0.752, 0.07, 0.3, 0.115, coal, 0.026)
rod((-0.47, 0, 0.62), (-0.405, 0, 0.7), 0.016, alloy, 12, "Colonne")
box("Volant", -0.4, 0, 0.712, 0.026, 0.205, 0.092, coal, 0.011, 0.6)
for s in (-1, 1):
    rod((-0.392, s * 0.112, 0.668), (-0.416, s * 0.112, 0.755), 0.0165, dark, 12, "Poignée")
box("Écran", -0.386, 0, 0.722, 0.006, 0.094, 0.044, alloy, 0.002, 0.6)

# --- Pilote -----------------------------------------------------------------------------------------------------------
into("Casque", (-0.09, 0, 0.8))


def shell(name, material, grow, top, bottom, front=1.0):
    """Calotte entre deux hauteurs, exprimées en radians depuis le sommet."""
    rows = []
    for i in range(13):
        a = top + (bottom - top) * i / 12
        rows.append([
            (-0.095 + (0.138 + grow) * sin(a) * cos(t) * (1.04 if cos(t) < 0 else 0.97) * front,
             (0.112 + grow) * sin(a) * sin(t), 0.815 + (0.124 + grow) * cos(a)) for t in ang(36)
        ])
    return rings(name, rows, material)


shell("Coque", paint, 0, 0.04, 2.25)
rows = []
for i in range(7):  # visière : bande sombre, à l'avant seulement
    a = 1.2 + 0.52 * i / 6
    rows.append([(-0.095 - 0.1475 * sin(a) * cos(t), 0.1145 * sin(a) * sin(t), 0.815 + 0.1265 * cos(a))
                 for t in [-1.25 + 2.5 * j / 22 for j in range(23)]])
faces = [(i * 23 + j, i * 23 + j + 1, (i + 1) * 23 + j + 1, (i + 1) * 23 + j) for i in range(6) for j in range(22)]
c["obj"]("Visière", sum(rows, []), faces, dark)
for s in (-1, 1):  # deux filets, du front à la nuque
    path = [(-0.095 - 0.141 * cos(t), s * 0.034, 0.815 + 0.1235 * sin(t)) for t in [0.52 + 2.3 * j / 20 for j in range(21)]]
    tube("Filet du casque", path, 0.0065, trim, k=8, sub=0)
loft("Épaules", [(-0.23, 0.1, 0.64, 0.69), (-0.13, 0.17, 0.63, 0.715), (0.0, 0.178, 0.63, 0.722), (0.06, 0.13, 0.64, 0.7)],
     rim, 0.75, 16, 1)

# --- Capot : caméra et prise d'air ouverte ------------------------------------------------------------------------------
into("Capot")
box("Caméra", 0.2, 0, 1.052, 0.12, 0.05, 0.034, trim, 0.012)
rod((0.215, 0, 1.0), (0.215, 0, 1.045), 0.012, coal, 8)
loft("Carénage", c["tail"], paint)
mouth = [(0.026 + 0.012 * sin(t), 0.123 * cos(t), 0.876 + 0.086 * sin(t)) for t in ang(36)]
tube("Bord d'admission", mouth, 0.0125, paint, closed=True, k=10, sub=0)

# --- Groupe propulseur : V6, turbo, boîte de vitesses ---------------------------------------------------------------------
into("Moteur")
loft("Bloc", [(0.56, 0.12, 0.17, 0.39), (0.6, 0.145, 0.155, 0.405), (1.12, 0.145, 0.155, 0.4), (1.17, 0.12, 0.17, 0.38)],
     rim, 0.34, 16, 1)
for s in (-1, 1):
    # Bancs inclinés de 45°, trois cylindres chacun
    rows = [[(x, s * (0.1 + du * 0.707 + dv * 0.707), 0.395 + du * 0.707 - dv * 0.707) for du, dv in
             [(-0.055, -0.048), (0.06, -0.048), (0.06, 0.048), (-0.055, 0.048)]] for x in (0.595, 1.135)]
    rings("Culasse", rows, alloy, smooth=False, bev=0.012)
    rows = [[(x, s * (0.144 + du * 0.707 + dv * 0.707), 0.439 + du * 0.707 - dv * 0.707) for du, dv in
             [(-0.012, -0.042), (0.014, -0.034), (0.014, 0.034), (-0.012, 0.042)]] for x in (0.61, 1.12)]
    rings("Couvre-culasse", rows, trim, smooth=False, bev=0.006)
    for j in range(3):
        x = 0.69 + j * 0.175
        tube("Échappement", [(x, s * 0.15, 0.375), (x + 0.035, s * 0.198, 0.335), (x + 0.13, s * 0.2, 0.3),
                             (1.19, s * 0.176, 0.32), (1.29, s * 0.09, 0.4)], 0.0165, alloy, k=10)
        rod((x, s * 0.03, 0.49), (x, s * 0.09, 0.43), 0.019, coal, 12, "Admission")
loft("Plénum", [(0.6, 0.03, 0.475, 0.53), (0.65, 0.055, 0.465, 0.555), (1.08, 0.055, 0.465, 0.55), (1.13, 0.03, 0.475, 0.525)],
     coal, 0.6, 16, 1)
rod((1.27, 0, 0.42), (1.41, 0, 0.42), 0.088, alloy, 28, "Turbine")
rod((1.3, 0, 0.42), (1.33, 0, 0.42), 0.102, coal, 28, "Collier")
tube("Sortie", [(1.4 + 0.87 * j / 8, 0, 0.42 + 0.05 * min(1, j / 4)) for j in range(9)], 0.047, alloy, k=24, sub=0)
rod((2.268, 0, 0.47), (2.273, 0, 0.47), 0.04, dark, 20, "Bouche")

into("Boite", (1.55, 0, 0.27))
loft("Carter de boîte", [(1.19, 0.12, 0.165, 0.365), (1.24, 0.135, 0.155, 0.375), (1.5, 0.118, 0.165, 0.37),
                         (1.86, 0.094, 0.185, 0.36), (2.06, 0.062, 0.21, 0.335), (2.24, 0.044, 0.235, 0.315)],
     coal, 0.42, 16, 1)
for x in (1.3, 1.44, 1.58, 1.72):
    rod((x, 0, 0.268), (x + 0.016, 0, 0.268), 0.142 - (x - 1.3) * 0.075, rim, 24, "Nervure")
box("Feu arrière", 2.262, 0, 0.275, 0.02, 0.05, 0.07, trim, 0.006)

# --- Freins ---------------------------------------------------------------------------------------------------------------
for s in (-1, 1):
    for x, name in ((-1.59, "FreinAV"), (1.82, "FreinAR")):
        y = s * 0.752
        into(name + ("G" if s < 0 else "D"), (x, y, 0.36))
        radius = 0.166 if x < 0 else 0.152
        for d in (-0.0135, 0.0135):  # disque ventilé : deux pistes et leurs ailettes
            lathe("Piste", x, y + d, 0.36, [(0.092, -0.0045), (radius, -0.0045), (radius, 0.0045), (0.092, 0.0045)], rim)
        for j in range(30):
            a = j * pi / 15
            rod((x + 0.098 * cos(a), y, 0.36 + 0.098 * sin(a)),
                (x + (radius - 0.004) * cos(a + 0.12), y, 0.36 + (radius - 0.004) * sin(a + 0.12)), 0.0068, coal, 5, "Ailette")
        lathe("Bol", x, y, 0.36, [(0.052, -0.018), (0.098, -0.01), (0.098, 0.01), (0.052, 0.024)], alloy)
        span = [0.35 + 0.95 * j / 10 for j in range(11)]
        rows = [[(x + r * cos(a), y + d, 0.36 + r * sin(a)) for r, d in
                 [(radius - 0.052, -0.034), (radius + 0.022, -0.038), (radius + 0.022, 0.038), (radius - 0.052, 0.034)]]
                for a in span]
        rings("Étrier", rows, trim, smooth=False, bev=0.007)

c["assemble"]()


# --- Contrôle et sortie ------------------------------------------------------------------------------------------------------
def audit():
    meshes = [item for item in bpy.context.scene.objects if item.type == "MESH"]
    points = [item.matrix_world @ v.co for item in meshes for v in item.data.vertices]
    return {
        "dimensions_m": [round(max(p[i] for p in points) - min(p[i] for p in points), 4) for i in range(3)],
        "triangles": sum(len(p.vertices) - 2 for item in meshes for p in item.data.polygons),
        "pieces": sorted(item.name for item in bpy.context.scene.objects if item.type == "EMPTY"),
    }


print("C01_WEB", json.dumps(audit(), ensure_ascii=False))
if EXPORT:
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND), compress=True)
    bpy.ops.export_scene.gltf(
        filepath=str(RAW), export_format="GLB", export_animations=False, export_texcoords=False, export_apply=True
    )
