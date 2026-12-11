# Source metadata questions — draft only, not sent

Dataset: GSI release 2025-008-C, Kobayashi et al. (2019), tracks 018, 116 and 122.

The official download page confirms displacement units are centimetres. Our inspection finds no CRS tags in the three downloaded TIFFs. The raster nodata metadata is NaN, while many pixels have exact zero values. We preserve the original files and disclose these observations in `radar_metadata_audit.json`.

Questions for the dataset provider, if correspondence is later authorized:

1. What geographic datum/CRS applies to these TIFF coordinate grids? Is EPSG:4326 appropriate, or is another datum intended?
2. Do exact zero pixel values designate masked/invalid data, valid zero displacement, or a mixture? Is a companion valid-data/coherence mask available?
3. What is the signed LOS convention: increasing satellite range or motion toward the satellite?
4. Were masks defined solely from SAR processing, or informed by independently mapped landslides? Which coherence, unwrapping and filtering thresholds were applied?
5. Are pixel uncertainty, layover/shadow or geocoding-quality layers available for research reuse?

No message has been sent. Numerical patterns alone cannot resolve these semantics. Until documentation establishes them, the original benchmark's CRS and zero-value assumptions remain limitations.
