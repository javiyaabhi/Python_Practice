# Render Manifest — Greek Queen

Engine: **Cycles CPU**, 32 samples, adaptive sampling (threshold 0.02),
OpenImageDenoise, AgX + "AgX – Medium High Contrast". The five face cameras use
−0.9 EV so the close-ups are not over-exposed relative to the body frames.
Lighting rig is fixed in world space, so all views share identical illumination.

## Cameras (all present in `blender/Greek_Queen_Final.blend`)

| Camera | Target | Lens | Azimuth | Elevation | Distance | Output |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `CAM_Face_Front_Closeup` | face (Z 1.612) | 100 mm | 0° | 2° | 0.62 m | `renders/face/` |
| `CAM_Face_45L` | face | 100 mm | −35° | 2° | 0.62 m | `renders/face/` |
| `CAM_Face_45R` | face | 100 mm | +35° | 2° | 0.62 m | `renders/face/` |
| `CAM_Face_Profile_L` | face | 100 mm | −90° | 2° | 0.62 m | `renders/profiles/` |
| `CAM_Face_Profile_R` | face | 100 mm | +90° | 2° | 0.62 m | `renders/profiles/` |
| `CAM_Body_Front` | body (Z 0.88) | 85 mm | 0° | 3° | 4.55 m | `renders/full_body/` |
| `CAM_Body_ThreeQuarter` | body | 85 mm | −35° | 3° | 4.55 m | `renders/three_quarter/` |
| `CAM_Body_Side` | body | 85 mm | −90° | 3° | 4.55 m | `renders/profiles/` |
| `CAM_Body_Back` | body | 85 mm | 180° | 3° | 4.55 m | `renders/full_body/` |
| `CAM_Presentation` | body, f/5.6 DOF | 70 mm | −28° | 7° | 4.3 m | `renders/final/` |

Consistent focal lengths per category (100 mm face / 85 mm body) are what make
frame-to-frame comparison between iterations meaningful.

## Lighting rig

| Light | Type | Energy | Size | Colour | Aim |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `LGT_Key` | Area | 420 W | 1.6 × 1.9 m | 1.00, 0.965, 0.915 | chin/chest |
| `LGT_Fill` | Area | 90 W | 2.2 m | 0.86, 0.92, 1.00 | chest |
| `LGT_Rim` | Area | 300 W | 1.2 × 2.4 m | 1.00, 0.94, 0.86 | head/shoulders (back) |
| `LGT_Kick` | Area | 70 W | 1.0 m | 0.95, 0.93, 1.00 | torso side |
| `LGT_Top` | Area | 130 W | 1.0 m | 1.00, 0.98, 0.95 | crown/hair |
| World | Background | 0.30 | – | 0.055, 0.058, 0.065 | ambient |

Studio set: a **360-degree revolved cyclorama** (`Studio_Cyclorama`) so every
azimuth shares one continuous background. There is no plinth: the character
stands on the studio floor.

## Deliverable images

| Folder | Files | Resolution |
| :--- | :--- | :--- |
| `renders/face/` | 3 | 760 × 760 |
| `renders/profiles/` | 3 | 760 × 760 (face), 700 × 1040 (body) |
| `renders/full_body/` | 2 | 700 × 1040 |
| `renders/three_quarter/` | 1 | 700 × 1040 |
| `renders/final/` | 1 | 780 × 1040 |
| `renders/contact/` | `contact_sheet.png` (all views), `dev_*.png` (iteration history) | grid |

Re-render with:

```bash
python scripts/render_pipeline.py --preset inspection
python scripts/render_pipeline.py --preset final   # higher samples / resolution
```
