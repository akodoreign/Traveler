# Traveler face sheets

Each SVG is a transparent, editable UV sheet for the corresponding C++ portrait. The groups hold cheek color, under-eye and expression lines, sun pigment and lip grain. The source atlas already includes scars and moles. The sheets use Visage::uv with the original unflipped vertical axis, so their detail stays attached to the same moving skin. They leave the eye and ear islands, normals, material maps and alpha alone.

Generate the default sheets with Python 3.11 or later using generate.py. Save custom edits separately before rerunning that authoring command. To render edited sheets, install Pillow and resvg-py 0.6.0 and run

    python bake.py ORIGINAL_TEXTURE_DIRECTORY NEW_OUTPUT_DIRECTORY trav_mitsue

Omit the final name to bake every listed sheet. Use the undecorated skin maps made with the matching portrait kit. atlas.json identifies the required source bytes and the published SVG and PNG digests. A mismatched base stops the bake, including a second pass on a finished skin. Natsuko's base is not a plain kit bake (see Installed heads in ../HANDOFF.md). Rasterization happens offline. Publish only the final color maps in the active game packs.

An imported face needs its own landmark and UV registration before using these marks. Never stamp the Traveler layout onto a different chart.

## Shared faces

Each key in roles.json names a human role and points to the person who owns its head mesh, expressions and decal. Clothing, voice and encounter identity stay with the original role. The script uses the same mapping for shared expression tracks. The 30 battle contracts have separate faces from their field roles.

Run python tools/test_cast_packs.py from the repository root to audit the active release. It reads actual compressed textures, checks each sheet against its source record and verifies the head vertex counts against all 19 expression channels. The shipping game needs no SVG renderer.
