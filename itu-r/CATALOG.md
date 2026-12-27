# Annual Earth–space attenuation

Start with [P.618-14](pdf/P.618-14-202308-I.pdf) for annual exceedance
statistics and the combination of rain, gas, cloud, and scintillation losses. The
local inputs target the approximate P.676 Annex 2 gas method for elevation
angles of at least 5°. Check each component’s frequency and probability limits
separately.

## Local inputs

Use the [data directory](data/) and the interpolation rules in each
recommendation and P.1144. Keep extracted archives in separate directories. Site
coordinates, link geometry, frequency, polarization, antenna characteristics, and
target exceedance probability come from the link design.

Component | Files and use
---|---
Rain | [P.837-8](data/P.837-8-R001.mat) gives the annual one-minute rainfall rate exceeded for 0.01% of the year. The MATLAB v5 file contains 1,441 × 2,881 arrays named `latitude`, `longitude`, and `R001`. Use the precomputed map option in Annex 1. [P.839-4](data/P.839-4-201309-I.zip) supplies the freezing level. P.838-3 gives the specific attenuation equations and coefficients.
Terrain | Use [P.1511-3](data/P.1511-3-TOPO.zip) when site height above mean sea level is unknown.
Scintillation | Use `NWET_Annual_50.TXT` from [P.453-14](data/P.453-14-NWET-Annual.zip) for median wet refractivity.
Clouds | [P.840-9 part 01](data/P.840Part01-0-202308-I.zip) contains annual integrated liquid water statistics.
Gases | Use the [oxygen](data/P.676-13-table1.txt) and [water vapour](data/P.676-13-table2.txt) coefficients with their own frequency columns. P.2145 annual maps provide [pressure](data/P.2145-0-P_Annual.zip), [temperature](data/P.2145-0-T_Annual.zip), [vapour density](data/P.2145-0-RHO_Annual.zip), and [integrated water vapour](data/P.2145-0-V_Annual.zip). See the [map attribution](data/P.2145-0-Attribution-disclaimer.txt).

## Verification and optional downloads

The [ITU validation workbook](validation/CG-3M3J-13-ValEx-Rev8.3.1.xlsx)
includes 11 P.618-14 worksheets. Its rainfall examples use P.837-7. Differences
can propagate into rain and total attenuation results. To isolate the P.618
calculation, use the workbook’s rainfall input. Reproducing older rainfall or
P.836 examples requires additional maps.

[SOURCES.tsv](SOURCES.tsv) gives the ITU source for every local file. A vertical
bar separates nested ZIP members in extraction order. Run
`sha256sum -c SHA256SUMS` in this directory to verify file integrity.

[OPTIONAL.tsv](OPTIONAL.tsv) lists original ITU packages with byte counts and
direct download links. Choose individual files as needed. For P.835-7 vertical
profiles, parts 01–12 are January–December and part 13 is annual. For P.840-9
and P.2145-0, parts 02–13 are January–December and part 14 provides annual
distribution parameters. The full P.837-8 supplement and P.1510-1 temperature
maps support rainfall calculations beyond the precomputed rate.

## Recommendations

Each revision links to its local PDF. Dates link to ITU. ITU retains rights to
its materials.

Revision | Approval | Title
---|---|---
[P.453-14](pdf/P.453-14-201908-I.pdf) | [2019-08](https://www.itu.int/rec/R-REC-P.453-14-201908-I/en) | The radio refractive index: its formula and refractivity data
[P.618-14](pdf/P.618-14-202308-I.pdf) | [2023-08](https://www.itu.int/rec/R-REC-P.618-14-202308-I/en) | Propagation data and prediction methods required for the design of Earth-space telecommunication systems
[P.676-13](pdf/P.676-13-202208-I.pdf) | [2022-08](https://www.itu.int/rec/R-REC-P.676-13-202208-I/en) | Attenuation by atmospheric gases and related effects
[P.837-8](pdf/P.837-8-202509-I.pdf) | [2025-09](https://www.itu.int/rec/R-REC-P.837-8-202509-I/en) | Characteristics of precipitation for propagation modelling
[P.838-3](pdf/P.838-3-200503-I.pdf) | [2005-03](https://www.itu.int/rec/R-REC-P.838-3-200503-I/en) | Specific attenuation model for rain for use in prediction methods
[P.839-4](pdf/P.839-4-201309-I.pdf) | [2013-09](https://www.itu.int/rec/R-REC-P.839-4-201309-I/en) | Rain height model for prediction methods
[P.840-9](pdf/P.840-9-202308-I.pdf) | [2023-08](https://www.itu.int/rec/R-REC-P.840-9-202308-I/en) | Attenuation due to clouds and fog
[P.1144-13](pdf/P.1144-13-202511-I.pdf) | [2025-11](https://www.itu.int/rec/R-REC-P.1144-13-202511-I/en) | Guidelines for the application of numerical methods used in propagation methods of Radiocommunication Study Group 3
[P.1511-3](pdf/P.1511-3-202408-I.pdf) | [2024-08](https://www.itu.int/rec/R-REC-P.1511-3-202408-I/en) | Topography for Earth-space propagation modelling
[P.2145-0](pdf/P.2145-0-202208-I.pdf) | [2022-08](https://www.itu.int/rec/R-REC-P.2145-0-202208-I/en) | Digital maps related to the calculation of gaseous attenuation and related effects
