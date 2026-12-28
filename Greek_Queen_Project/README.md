# Greek Queen Project

A fully scripted, editable 3D Greek Goddess / Queen built with the Blender Python
API. Every mesh is generated procedurally — no downloaded or licensed assets, no
image planes standing in for geometry.

![contact sheet](renders/contact/contact_sheet.png)

## Start here

| I want to… | Go to |
| :--- | :--- |
| Open the character | `blender/Greek_Queen_Final.blend` (8 MB, compressed) |
| See the result without Blender | `renders/` (10 inspection views + contact sheet) |
| Read what was actually verified | `documentation/QUALITY_ASSURANCE_REPORT.md` |
| Know the honest state of quality | `documentation/FINAL_CHARACTER_REPORT.md` |
| Rebuild from scratch | `bash scripts/bootstrap_blender.sh` then the commands below |
| Understand a decision | `documentation/PRODUCTION_NOTES.md` |

## What is in the scene

* **Body:** continuous torso→trapezius→neck loft, arms, legs, hands with curled
  fingers, feet with arches and toes.
* **Head:** sculpted skull with brow ridges, orbital sockets, zygomatic arches,
  nasal dorsum/tip/alae/nostrils, lips with cupid's bow, chin and jawline;
  eyeballs with separate iris/pupil caps; eyelids wrapped on the eyeball;
  anatomical ears.
* **Hair:** offset hair mass with comb grooves, 1 100 fine strands, layered fall, temple
  locks, low chignon, hair fall; brows and lashes.
* **Regalia:** gold diadem (band, arched plaque, 15.5 mm sapphire, two emeralds,
  prong setting, bead row), gold waist belt with sapphire, 1.35 m sceptre with
  collars, cup, sapphire orb and finial.
* **Clothing:** white chiton (scooped neckline, gathered bodice, 15-lobe pleated
  skirt), apoptygma overfold, shoulder straps, crimson cape with gold clasps.
* **Studio:** cyclorama, marble plinth, 5-light rig, 10 named cameras.

## Commands

```bash
bash scripts/bootstrap_blender.sh      # install bpy + headless render shims
python scripts/character_creation.py   # build character + studio, save .blend
python scripts/render_pipeline.py --preset inspection   # 10 views + contact sheet
python scripts/quality_check.py        # 22 automated checks -> QA report
python scripts/export_assets.py        # glTF / OBJ exports + optimised .blend
```

Scripts run inside Blender as well (`blender -b -P scripts/character_creation.py`);
with the `bpy` Python module, run them with `python` directly after setting
`LD_LIBRARY_PATH` to the shim directory created by the bootstrap script.

## Structure

```
backup/          pre-flight backup manifest (nothing pre-existed)
blender/         Greek_Queen_Final.blend  ← the deliverable
documentation/   inspection, modelling, material, QA, final and production reports
models/          glTF/OBJ exports (regenerable, not committed)
optimized/       decimated variant for real-time use
references/      reference statement (none were supplied)
renders/         face, profiles, full_body, three_quarter, final, contact, quality
scripts/         build pipeline + gq_lib modules
textures/        procedurally generated maps (skin, hair, clothing, metals, gems)
```

## Determinism

Modelling is deterministic; grooming uses a fixed seed (`seed=7`) and texture
synthesis uses fixed per-map seeds, so a rebuild reproduces the same character.
