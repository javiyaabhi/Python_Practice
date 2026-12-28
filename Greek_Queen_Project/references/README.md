# References

**No reference material was supplied or available.**

The brief refers to "the supplied screenshots" (character sheets, Greek Queen
turnarounds, marble goddess references, previous renders). None of these were
attached to this session and none existed in the repository — the pre-flight
inventory found 0 image files.

Rather than invent or download unlicensed third-party art, the character's
proportions are driven by an explicit anthropometric specification:

`scripts/gq_lib/anatomy_body.py` → `PROPORTIONS`

| Landmark | Value |
| :--- | :--- |
| Total height | 1.720 m |
| Head height | 0.216 m (7.96 heads) |
| Chin | 1.504 m |
| Eye line | 1.619 m |
| Shoulder (biacromial) | 0.358 m |
| Bust | 1.250 m |
| Waist | 1.075 m / 0.244 m wide |
| Hip | 0.910 m / 0.344 m wide |
| Knee | 0.470 m |
| Ankle | 0.085 m |

These are re-measured from the finished geometry by `scripts/quality_check.py`
and reported in `documentation/QUALITY_ASSURANCE_REPORT.md`.

## If real references become available

Drop them in this folder and, using them, adjust in this order:

1. `PROPORTIONS` (skeleton of the whole figure)
2. the facial falloff blobs in `anatomy_head.build_head`
3. `TORSO_SECTIONS` in `anatomy_body`
4. garment radii in `garments.py` (they derive from the body sections)
