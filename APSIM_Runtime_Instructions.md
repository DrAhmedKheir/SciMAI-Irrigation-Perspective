# APSIM NG runtime for the POC: build 2026.7.8066.0

## Linux / server (recommended): official Docker image
The APSIM Initiative publishes this exact build on Docker Hub. ICARDA does not redistribute APSIM binaries.

| Item | Value |
|---|---|
| Image | `apsiminitiative/apsimng:8066` (tag 8066 = APSIM 2026.7.8066.0) |
| Digest (SHA-256) | `sha256:e3052b1cc4affb2b6bdd91ed21e0ff771b2504b67cb53d2761115d3785c9821d` |
| Platform | linux/amd64, about 150 MB |
| Pushed | 2026-07-01 by apsimbot (APSIM Initiative) |

```bash
docker pull apsiminitiative/apsimng:8066
docker image inspect apsiminitiative/apsimng:8066 --format '{{index .RepoDigests 0}}'   # must end in e3052b1c...9821d
docker run --rm apsiminitiative/apsimng:8066 --version                                   # expected: APSIM 2026.7.8066.0
# run (job folder contains APSIM_Wheat_SehorEx.apsimx + Sehore_Amlaha_NASAPOWER.met)
docker run --rm -v "$PWD:/job" -w /job apsiminitiative/apsimng:8066 /job/APSIM_Wheat_SehorEx.apsimx --csv
```
Pin the image by digest in production: `apsiminitiative/apsimng@sha256:e3052b1c...9821d`. Do not use `latest`.

## Windows (optional first local test)
ICARDA's reference machine uses the Windows installer of the same build, installed at
`C:\Program Files\APSIM2026.7.8066.0\bin\Models.exe`. Download it yourselves from the APSIM registration
site (https://registration.apsim.info, "APSIM Next Generation", version list → 2026.7.8066.0). The
download records your acceptance of the APSIM licence. Then check with `Models.exe --version`.

## Notes
* The registration site certificate was invalid when ICARDA checked on 13 Dec 2026. If it still fails, use the Docker image.
* Linux and Windows builds of the same version should give the same results. Any cross-platform difference
  above 1e-6 is handled by the joint-review step in the comparison rules; it is not an automatic integration failure.
