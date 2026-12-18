# Winter Post 04 · Roofs and interiors

Open whitebox/index.html over HTTP. Street opens in an orthographic view. Adjust elevation from 32° to 90°. The overhead button interpolates to plan unless reduced motion is enabled. Drag to pan, pinch or scroll to zoom. Front cut hides the facing elevation. Full cut hides the upper shells of all shops. Reset restores framing.

## Asset register

- [Kenney Furniture Kit](https://kenney.nl/assets/furniture-kit), [CC0](https://creativecommons.org/publicdomain/zero/1.0/). [GLB source mirror](https://github.com/RetroDECK/RetroQUEST/tree/main/assets/kenney_furniture-kit/Models/GLTF%20format). chair, tableRound, loungeChair, lampRoundFloor, bookcaseOpen and tableCoffee. Only vertex positions and triangle indices retained in furniture.js, quantized to millimetres. Recomputed normals, normalized height and shared clay materials at runtime.
- [Quaternius modular characters](https://quaternius.com/packs/ultimatemodularcharacters.html) informed accessory variation only. Existing carrier hierarchy and gait retained.
- [Historic Environment Scotland](https://www.historicenvironment.scot/protect-and-care/protected-historic-places/world-heritage-sites/old-and-new-towns-of-edinburgh/) and [Edinburgh aerial](https://commons.wikimedia.org/wiki/File:Edinburgh_Aerial.webm) are supplementary roofscape references. [Historic England](https://historicengland.org.uk/listing/the-list/list-entry/1265195) and the London atlas remain the primary architectural references. No heritage imagery is embedded. Roof depths and shop plans are invented for the model.
- Street lamps, benches, rear elevations, rooflights, shop partitions and counters are procedural. TreeGen spruce provenance is in the parent README.

The shop cut is a diagrammatic section. It hides the facade and upper floors together. Some bay layouts repeat. The full scene is not measured survey data. Physical phone performance and continuous touch gestures remain unverified.