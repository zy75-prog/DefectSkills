"""Compare host-stage KPOINTS with the corresponding upstream VASP meshes."""

from __future__ import annotations

from bisect import bisect_left, bisect_right
import math
from _vasp_io import parse_kpoints
from manage_recovery import list_continuations

# Fractional reciprocal coordinates are often written to six decimal places.
COORD_TOL = 1e-6


def same_point(left, right):
    return all(abs(math.remainder(x - y, 1)) <= COORD_TOL for x, y in zip(left, right))


def fractional_points(mesh, poscar_path):
    if mesh["kind"] != "explicit":
        raise ValueError("Expected an explicit list of weighted k points")
    if not mesh["mode"].startswith(("c", "k")):
        return mesh["points"]
    # VASP Cartesian k coordinates are in units of 2π / POSCAR scale. Dot
    # them with the three *unscaled* POSCAR vectors to get reciprocal fractions.
    lines = poscar_path.read_text().splitlines()
    if len(lines) < 5 or len(lines[1].split("!")[0].split()) != 1:
        raise ValueError(f"Cartesian k points require three lattice vectors and a scalar scale in {poscar_path}")
    basis = [list(map(float, line.split()[:3])) for line in lines[2:5]]
    if any(len(row) != 3 or not all(map(math.isfinite, row)) for row in basis):
        raise ValueError(f"Invalid POSCAR basis for Cartesian k points in {poscar_path}")
    return [(tuple(sum(x * a for x, a in zip(point, row)) for row in basis), weight)
            for point, weight in mesh["points"]]


def grid_shift(mesh):
    # Express the effective shift in grid spacings. For even divisions the
    # Monkhorst-Pack grid is displaced by half a spacing relative to Gamma.
    return tuple(s + (0.5 if mesh["mode"].startswith("m") and n % 2 == 0 else 0)
                 for n, s in zip(mesh["mesh"], mesh["shift"]))


def lattice_index(point, mesh, shift):
    index = []
    for x, n, s in zip(point, mesh["mesh"], shift):
        grid_x = x * n - s
        nearest = round(grid_x)
        if abs(grid_x - nearest) > COORD_TOL * n:
            return None
        index.append(nearest % n)
    return tuple(index)


def matches_full_grid(points, mesh):
    if len(points) != math.prod(mesh["mesh"]):
        return False
    weight = points[0][1]
    if any(w <= 0 or not math.isclose(w, weight, rel_tol=1e-6) for _, w in points):
        return False
    shift = grid_shift(mesh)
    indices = {lattice_index(point, mesh, shift) for point, _ in points}
    return None not in indices and len(indices) == len(points)


def relaxation_grid(directory):
    filename = directory / "KPOINTS"
    mesh = parse_kpoints(filename)
    if mesh["kind"] == "automatic":
        return mesh
    # An explicitly enumerated full Gamma mesh also determines its divisions.
    points = fractional_points(mesh, directory / "POSCAR")
    dimensions = []
    for axis in range(3):
        coords = sorted(p[axis] % 1 for p, _ in points)
        count = 1 + sum(b - a > COORD_TOL for a, b in zip(coords, coords[1:]))
        if count > 1 and 1 + coords[0] - coords[-1] <= COORD_TOL:
            count -= 1
        dimensions.append(count)
    regular = {"kind": "automatic", "mode": "gamma", "mesh": dimensions, "shift": (0., 0., 0.)}
    if not matches_full_grid(points, regular):
        raise ValueError(f"Cannot establish full relaxation mesh dimensions from {filename}")
    return regular


def same_weighted_points(actual, expected):
    if not expected or len(actual) != len(expected):
        return False
    # Point order, reciprocal-lattice translations, and a common weight
    # normalization do not affect the mesh. One reference row can match once.
    expected = sorted(expected, key=lambda row: row[0][0] % 1)
    xs = [point[0] % 1 for point, _ in expected]
    weight_scale = sum(w for _, w in actual) / sum(w for _, w in expected)
    used = set()
    for point, weight in actual:
        x = point[0] % 1
        for center in (x, x - 1, x + 1):
            start, end = bisect_left(xs, center - COORD_TOL), bisect_right(xs, center + COORD_TOL)
            match = next((i for i in range(start, end) if i not in used and same_point(point, expected[i][0])
                          and math.isclose(weight, expected[i][1] * weight_scale, rel_tol=1e-5)), None)
            if match is not None:
                used.add(match)
                break
        else:
            return False
    return True


def matches_dos_mesh(mesh, points, dos_dir):
    source = parse_kpoints(dos_dir / "KPOINTS")
    if source["kind"] == "automatic":
        if mesh["kind"] == "automatic":
            return mesh["mesh"] == source["mesh"] and same_point(grid_shift(mesh), grid_shift(source))
        if matches_full_grid(points, source):
            return True
        ibz = dos_dir / "IBZKPT"
        if not ibz.is_file():
            raise ValueError(f"Weighted points differ from the full DOS mesh. A reduced mesh needs {ibz}")
        reduced = fractional_points(parse_kpoints(ibz), dos_dir / "POSCAR")
        # VASP's IBZKPT weights for an automatic mesh count grid points.
        shift = grid_shift(source)
        if (not math.isclose(sum(w for _, w in reduced), math.prod(source["mesh"]))
                or any(lattice_index(p, source, shift) is None for p, _ in reduced)):
            raise ValueError(f"{ibz} is inconsistent with the DOS KPOINTS mesh")
        reference = reduced
    else:
        reference = fractional_points(source, dos_dir / "POSCAR")
        if mesh["kind"] == "automatic":
            return matches_full_grid(reference, mesh)
    return same_weighted_points(points, [(p, w) for p, w in reference if w > 0])


def check_host_mesh(stage, calc_dir, mesh, band_path=None):
    """Raise on an invalid mesh and return any remaining path-identity check."""
    if stage == "dos":
        relaxation = calc_dir.parent / "unitcell" / "relax_2"
        continuations = list_continuations(relaxation)
        last = continuations[-1][1] if continuations else relaxation
        source = relaxation_grid(last)
        expected = {**source, "mesh": [2 * n for n in source["mesh"]]}
        if mesh["kind"] == "automatic":
            ok = mesh["mesh"] == expected["mesh"] and same_point(grid_shift(mesh), grid_shift(expected))
        else:
            ok = matches_full_grid(fractional_points(mesh, calc_dir / "POSCAR"), expected)
        if not ok:
            raise ValueError(f"DOS KPOINTS must double each relaxation mesh dimension to {expected['mesh']}")
        return []

    if stage not in {"band", "dielectric_pbe", "dielectric_ionic", "dielectric_electronic"}:
        return []
    root = calc_dir.parent.parent if stage in {"dielectric_ionic", "dielectric_electronic"} else calc_dir.parent
    if stage == "band" and mesh["kind"] != "explicit":
        raise ValueError("Band KPOINTS must combine the weighted DOS mesh with a zero-weight path")
    rows = fractional_points(mesh, calc_dir / "POSCAR") if mesh["kind"] == "explicit" else []
    weighted = [(p, w) for p, w in rows if w > 0]
    path = [p for p, w in rows if w == 0]
    if stage == "band" and (not path or not any(not same_point(path[0], p) for p in path[1:])):
        raise ValueError("Band KPOINTS needs a zero-weight path with at least two distinct points")
    if mesh["kind"] == "explicit" and not weighted:
        raise ValueError(f"{stage} KPOINTS is missing the weighted DOS integration points")
    if stage != "band" and path:
        raise ValueError("Dielectric KPOINTS must contain only the DOS integration mesh")
    if not matches_dos_mesh(mesh, weighted, root / "dos"):
        raise ValueError(f"{stage} KPOINTS does not reproduce the DOS mesh and relative weights")
    if stage == "band":
        if band_path is None:
            return ["Check the zero-weight path against the sumo SeeK-path in the POSCAR reciprocal basis, "
                    "or pass --band-path-reference for an ordered comparison"]
        reference = fractional_points(parse_kpoints(band_path), calc_dir / "POSCAR")
        path_reference = [p for p, w in reference if w == 0] or [p for p, _ in reference]
        if len(path) != len(path_reference) or not all(same_point(p, q) for p, q in zip(path, path_reference)):
            raise ValueError("Band zero-weight path does not match the supplied reference in order")
    return []
